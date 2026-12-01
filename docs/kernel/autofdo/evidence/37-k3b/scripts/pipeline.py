"""Run K3b after the archived K3a acceptance, once per stage."""

import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[2]
REPO = Path(sys.argv[1]).resolve(strict=True)
PYTHON = sys.executable
STAGE = ROOT / "hyb-v2"
PREVIOUS = ROOT.parent / "k2c/hyb/board/finish-verify/receipts/after.sha256"
ACCEPTANCE = STAGE / "artifacts/accepted-k3b.json"
BUILD = STAGE / "gbs-root/local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD"


def read(path):
    return json.loads(path.read_text())


def state(stage, **values):
    data = dict(stage=stage, utc=time.time(), **values)
    temporary = ROOT / "pipeline-state.tmp"
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(ROOT / "pipeline-state.json")
    print(data, flush=True)


def unit(name, argv, *, heavy=True):
    command = ["systemd-run", "--user", "--wait", f"--unit=kernel-k3b-{name}",
               f"--working-directory={ROOT}", "-p", "MemoryAccounting=yes", "-p", "CPUAccounting=yes",
               "-p", "MemorySwapMax=0"]
    if heavy:
        command.extend(["-p", "MemoryMax=6G", "-p", "MemoryHigh=5G", "-p", "CPUQuota=200%"])
    else:
        command.extend(["-p", "MemoryMax=1G", "-p", "CPUQuota=100%"])
    return subprocess.run([*command, "nice", "-n", "19", "ionice", "-c3", *argv], check=False).returncode


def guarded(name, filename, argv):
    return unit(name, [PYTHON, "-u", ROOT / "offline/guard.py", STAGE / "logs" / filename, *argv])


def run():
    assert (REPO / ".git").is_file()
    assert read(ROOT / "offline/hyb-v2-gate.json")["gate_passed"]
    assert len(read(ROOT / "offline/pipe-gap-summary.json")["selected"]) == 50
    published = (ROOT / "k3a-published.txt").read_text().strip()
    subprocess.run(["git", "-C", REPO, "merge-base", "--is-ancestor", published, "origin/main"], check=True)
    if not STAGE.exists():
        state("build", k3a_commit=published)
        status = unit("build", [PYTHON, "-u", ROOT / "build.py", "hyb-v2", REPO])
        if status:
            state("STOP", phase="build", unit_exit=status)
            return status
    if read(STAGE / "logs/result.json")["status"] != "passed":
        state("STOP", phase="build", error="failed or incomplete build receipt")
        return 2
    proof = STAGE / "logs/proof-result.json"
    if not proof.is_file():
        state("proof")
        status = guarded("proof", "proof-resources.jsonl", [PYTHON, "-u", ROOT / "prove.py", "hyb-v2"])
        proof.write_text(json.dumps(dict(status="passed" if status == 0 else "stopped", exit=status), indent=2) + "\n")
    if read(proof)["status"] != "passed":
        state("STOP", phase="proof", unit_exit=read(proof)["exit"])
        return 2
    board = STAGE / "board"
    if not board.exists():
        subprocess.run([PYTHON, ROOT / "prepare-board.py", "hyb-v2", PREVIOUS, "zImage-kafdo-hyb"], check=True)
    terminal = board / "terminal.json"
    if not terminal.is_file():
        state("board")
        status = unit("board", [PYTHON, "-u", ROOT / "board_owner.py"], heavy=False)
        if status or not terminal.is_file():
            state("STOP", phase="board", unit_exit=status)
            return status or 2
    outcome = read(terminal)
    if outcome["status"] != "complete":
        state("STOP", phase="board", terminal=outcome)
        return 2
    assert outcome["formal_blocks"] == 10 and outcome["mechanism_blocks"] == 3
    state("retention")
    result = STAGE / "artifacts/build-retention.json"
    cleanup_exit = 0
    if not result.is_file():
        cleanup_exit = guarded("retention", "retention-host.jsonl",
                               [PYTHON, "-u", Path(__file__).resolve(), REPO, "--retention-command"])
    cleanup = read(result) if result.is_file() else {"status": "warning", "deleted_bytes": 0}
    state("ready_to_publish", board=outcome, retention=cleanup["status"], retention_exit=cleanup_exit,
          build_tree_exists=BUILD.exists(), deleted_bytes=cleanup["deleted_bytes"])
    return 0


def retention_command():
    # Keep the BUILD path out of systemd-run --wait, which runs outside the
    # worker's process ancestry and would be caught by the retention guard.
    argv = [PYTHON, "-u", "-m", "afdo_wf.kernel_stage", "--workspace", WORKSPACE,
            "--build-tree", BUILD, "--artifacts", STAGE / "artifacts", "--acceptance", ACCEPTANCE,
            "--", PYTHON, "-u", ROOT / "retention_accept.py", ACCEPTANCE]
    os.execvpe(PYTHON, argv, {**os.environ, "PYTHONPATH": str(REPO / "workflow")})


if __name__ == "__main__":
    if sys.argv[2:] == ["--retention-command"]:
        retention_command()
    with (ROOT / "pipeline.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            sys.exit(run())
        except Exception as error:
            state("STOP", phase="infrastructure", error=repr(error))
            raise
