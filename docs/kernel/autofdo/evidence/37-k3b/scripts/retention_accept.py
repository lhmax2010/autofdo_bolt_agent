"""Bind the newly accepted board stage and the exact BUILD products for kernel_stage."""

import hashlib
import json
import os
from pathlib import Path
import sys

from afdo_wf.build_retention import KERNEL_REQUIRED

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[2]
STAGE = ROOT / "hyb-v2"
GBS = STAGE / "gbs-root"
BUILD = GBS / "local/BUILD-ROOTS/scratch.armv7l.0/home/abuild/rpmbuild/BUILD"
RELATIVE_OUT = Path("rpi4-linux-kernel-6.12.80/build")
ARTIFACTS = STAGE / "artifacts"
BOARD = STAGE / "board"


def read_json(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def final_link_inputs(output, link_receipt):
    files = {output / "vmlinux.a"}
    for link in read_json(link_receipt).values():
        for argument in link:
            if argument.startswith("-") or not argument.endswith((".o", ".a", ".lds")):
                continue
            path = output / argument
            if path.is_file() and path.is_relative_to(output) and ".." not in path.parts:
                files.add(path)
    # Keep the exact saved compile commands used by the acceptance proof.
    files.update(output.rglob("*.o.cmd"))
    return files


def main():
    acceptance = Path(sys.argv[1])
    assert not acceptance.exists()
    terminal = read_json(BOARD / "terminal.json")
    assert terminal["status"] == "complete" and terminal["formal_blocks"] == 10 and terminal["mechanism_blocks"] == 3
    assert read_json(BOARD / "final-owner/plat.json")["uid"] == 5001
    build = read_json(STAGE / "logs/result.json")
    proof = read_json(ARTIFACTS / "variant-verification.json")
    assert build["status"] == "passed" and read_json(STAGE / "logs/proof-result.json")["status"] == "passed"
    assert set(proof) == {"arm-rpi4", "arm-rpi4-rt"}

    def inaccessible(error):
        raise error

    # Detect permission failures while BUILD is intact, before the retention entry can delete it.
    for directory, _, _ in os.walk(BUILD, onerror=inaccessible):
        if not os.access(directory, os.W_OK | os.X_OK):
            raise PermissionError(f"cannot safely remove BUILD directory: {directory}")
    if not os.access(BUILD.parent, os.W_OK | os.X_OK):
        raise PermissionError(f"cannot safely remove BUILD from: {BUILD.parent}")

    variants = {}
    inputs = {}
    for variant, proven in sorted(proof.items()):
        output = BUILD / RELATIVE_OUT / variant
        sources = {path: {"sha256": sha(output / path)} for path in KERNEL_REQUIRED}
        sources["vmlinux"]["build_id"] = proven["build_id"]
        assert sources["vmlinux"]["sha256"] == proven["vmlinux_sha256"]
        assert sources["arch/arm/boot/zImage"]["sha256"] == proven["zImage_sha256"]
        for path, receipt in sources.items():
            archived = ARTIFACTS / variant / path
            if archived.is_file():
                assert receipt["sha256"] == sha(archived)
        variants[variant] = dict(output=str(output.relative_to(BUILD)), files=sources)
        for path in sorted(final_link_inputs(output, ARTIFACTS / variant / "link-argv.json")):
            inputs[str(path.relative_to(BUILD))] = sha(path)

    retained_products = {}
    rpm_dir = ARTIFACTS / "rpms"
    rpm_dir.mkdir(exist_ok=True)
    repo = GBS / "local/repos/tizen_unified_standard/armv7l"
    rpms = sorted({path.resolve() for top in ("RPMS", "SRPMS") for path in (repo / top).rglob("*.rpm")})
    assert rpms and any(path.name.endswith(".src.rpm") for path in rpms)
    for source in rpms:
        assert source.is_relative_to(GBS) and not source.is_relative_to(BUILD)
        target = rpm_dir / source.name
        if not target.exists():
            os.link(source, target)
        assert target.stat().st_ino == source.stat().st_ino
        retained_products[str(target.relative_to(WORKSPACE))] = sha(target)
    profile = STAGE / "export-src/packaging/K-AFDO-HYB-v2.prof"
    assert sha(profile) == build["profile_sha256"]
    retained_products[str(profile.relative_to(WORKSPACE))] = build["profile_sha256"]
    result = dict(status="complete", build_tree=str(BUILD), variants=variants, link_inputs=inputs,
                  retained_products=retained_products,
                  board_acceptance=dict(path=str((BOARD / "terminal.json").relative_to(WORKSPACE)),
                                        sha256=sha(BOARD / "terminal.json")))
    temporary = acceptance.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    temporary.replace(acceptance)
    print(f"Accepted {len(variants)} variants, {len(inputs)} link/command inputs, {len(rpms)} verified RPMs", flush=True)


if __name__ == "__main__":
    main()
