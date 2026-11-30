import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from afdo_wf import build_retention as retention, kernel_stage, scheduler
from afdo_wf.common import save, sha256
from afdo_wf.receipts import Store


class BuildRetentionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = self.root / "gbs/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD"
        self.tree.mkdir(parents=True)
        self.source = self.tree / "ffmpeg/ffbuild/config.mak"
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(b"accepted config\n")
        (self.tree / "intermediate.o").write_bytes(b"discarded")
        self.archive = self.root / "artifacts"
        self.outcome = self.archive / "retention.json"
        self.cutoff = self.source.stat().st_mtime_ns + 10**9

    def close(self, expected=None, cutoff=None, selection=retention.workflow_files):
        return retention.close_build(
            self.root, self.tree, self.archive / "preserved", self.outcome, selection,
            accepted={"sha256": "fixture"}, expected=expected, cutoff_ns=cutoff,
        )

    def test_archive_verified_before_deletion(self):
        expected = sha256(self.source)
        result = self.close({"ffmpeg/ffbuild/config.mak": {"sha256": expected}}, self.cutoff)
        archived = self.root / result["files"][0]["retained"]
        self.assertEqual(result["status"], "deleted")
        self.assertFalse(self.tree.exists())
        self.assertEqual(sha256(archived), expected)
        self.assertGreater(result["deleted_bytes"], 0)
        self.assertEqual(json.loads(self.outcome.read_text()), result)

    def test_recent_write_blocks_manual_cleanup(self):
        with self.assertWarnsRegex(UserWarning, "recent write"):
            result = self.close()
        self.assertEqual(result["status"], "warning")
        self.assertTrue(self.tree.exists())

    def test_receipt_mismatch_leaves_tree(self):
        with self.assertWarnsRegex(UserWarning, "receipt SHA mismatch"):
            result = self.close({"ffmpeg/ffbuild/config.mak": {"sha256": "0" * 64}}, self.cutoff)
        self.assertEqual(result["deleted_bytes"], 0)
        self.assertTrue(self.source.exists())

    def test_file_open_in_another_process_blocks_cleanup(self):
        child = subprocess.Popen(
            [sys.executable, "-u", "-c", "import sys; f=open(sys.argv[1]); print('ready'); sys.stdin.read()",
             str(self.source)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        )
        try:
            self.assertEqual(child.stdout.readline().strip(), "ready")
            with self.assertWarnsRegex(UserWarning, "open file|process"):
                result = self.close(cutoff=self.cutoff)
            self.assertEqual(result["status"], "warning")
        finally:
            child.communicate(timeout=10)

    def test_tracked_file_blocks_cleanup(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "--", str(self.source)], check=True)
        with self.assertWarnsRegex(UserWarning, "Git tracks files"):
            self.assertEqual(self.close(cutoff=self.cutoff)["status"], "warning")
        self.assertTrue(self.source.exists())

    def test_thin_archive_members_are_relocated(self):
        relative = "ffmpeg/ffbuild/config.mak"
        archive = self.tree / "link.a"
        subprocess.run(["ar", "rcT", archive.name, relative], cwd=self.tree, check=True)
        selection = lambda tree, _: retention.thin_archive_files({archive}, tree, self.root)
        result = retention.close_build(self.root, self.tree, self.archive/"contents", self.outcome,
            selection, accepted={"sha256": "fixture"}, cutoff_ns=archive.stat().st_mtime_ns + 10**9,
            verify_archive=retention.verify_thin_layout)
        self.assertEqual(result["status"], "deleted")
        self.assertTrue((self.archive / "contents" / relative).is_file())

    def test_kernel_stages_require_both_variants(self):
        acceptance = self.root / "accepted.json"
        save(acceptance, dict(status="complete", build_tree=str(self.tree), variants={}))
        with self.assertWarnsRegex(UserWarning, "both kernel variants"):
            result = kernel_stage.finish(self.root, self.tree, self.archive, acceptance,
                                         self.archive / "preserved", self.outcome)
        self.assertTrue(self.tree.exists())
        self.assertEqual(result["status"], "warning")

    def test_kernel_stage_retains_two_accepted_outputs(self):
        variants = {}
        for name in kernel_stage.VARIANTS:
            output = self.tree / "kernel" / name
            for relative in retention.KERNEL_REQUIRED:
                path = output / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(f"{name}/{relative}\n".encode())
            variants[name] = dict(output=str(output.relative_to(self.tree)), files={
                "vmlinux": {"sha256": sha256(output/"vmlinux"), "build_id": "7ed"},
            })
        rpm = self.root / "kernel.rpm"
        rpm.write_bytes(b"retained rpm")
        acceptance = self.root / "accepted.json"
        save(acceptance, dict(status="complete", build_tree=str(self.tree), variants=variants,
                              retained_products={rpm.name: sha256(rpm)}))
        with patch.object(kernel_stage, "git_referenced_files", return_value=set()),                 patch.object(retention, "elf_identity", return_value="7ed"),                 patch.object(retention.subprocess, "check_output", return_value=" .debug_info "):
            result = kernel_stage.finish(self.root, self.tree, self.archive, acceptance,
                                         self.archive / "preserved", self.outcome)
        self.assertEqual(result["status"], "deleted")
        self.assertEqual(len([file for file in result["files"] if file["build_id"] == "7ed"]), 2)
        self.assertEqual(sha256(acceptance), result["accepted"]["sha256"])

    def test_failed_post_acceptance_does_not_invalidate_stage(self):
        receipts = self.root / "receipts"
        def fail(*args):
            raise ValueError("retention diagnostic")
        with self.assertWarnsRegex(UserWarning, "retention diagnostic"):
            result = scheduler.execute(["preflight"], {"preflight": lambda out, store: {}},
                self.root / "stages", receipts, [], post_accept=fail)
        self.assertEqual(result, [{"stage": "preflight", "action": "completed"}])
        self.assertEqual(Store(receipts).verify("preflight")["status"], "complete")

    def test_pgo_retention_requires_attribution_index(self):
        store = Store(self.root / "receipts")
        variants = {name: {"variant": name} for name in ("BASE", "PGOGEN", "BASE-r", "PGO", "AFDO")}
        detail = {**variants["BASE"], "generation": variants["PGOGEN"]}
        rebuilt = {"variants": {name: variants[name] for name in ("BASE-r", "PGO", "AFDO")}}
        save(store.path("build"), {"details": detail})
        save(store.path("rebuild"), {"details": rebuilt})
        with patch.object(retention, "workflow_tree", return_value=self.root/"absent") as tree:
            retention.workflow_retention(self.root, "build", self.root/"stage-build", store, detail)
            self.assertEqual([call.args[0]["variant"] for call in tree.call_args_list], ["BASE"])
            tree.reset_mock()
            detail["generation"]["object_index"] = {"path": "index"}
            retention.workflow_retention(self.root, "build", self.root/"stage-build", store, detail)
            self.assertEqual([call.args[0]["variant"] for call in tree.call_args_list], ["BASE", "PGOGEN"])
            tree.reset_mock()
            retention.workflow_retention(self.root, "rebuild", self.root/"stage-rebuild", store, rebuilt)
            self.assertEqual([call.args[0]["variant"] for call in tree.call_args_list],
                             ["BASE-r", "PGO", "AFDO"])


if __name__ == "__main__":
    unittest.main()
