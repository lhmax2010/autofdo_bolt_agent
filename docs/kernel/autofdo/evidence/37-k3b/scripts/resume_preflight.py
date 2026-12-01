"""Verify the recovered RPi4 before any candidate deployment."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
BOARD = ROOT / "hyb-v2/board"
sys.path.insert(0, str(BOARD))

import board
from control import DEV, Stop, checked, root, run


def manifest(text):
    return dict((name, sha) for sha, name in (line.split("  ", 1) for line in text.splitlines()))


def main():
    out = BOARD / "resume-preflight"
    board.assert_shared(out)
    code, message = run(out, "connect", ["sdb", "connect", DEV], 12)
    if code or "error:" in message.lower():
        raise Stop(f"RPi4 connect returned {code}: {message.strip()}")
    plat = board.plat(out / "before-root")
    identity = checked(out, "model-and-arch", r"tr -d '\000' </proc/device-tree/model; echo; uname -m; echo MODEL_OK", "MODEL_OK", 15)
    model, arch, _ = identity.splitlines()
    if not model.startswith("Raspberry Pi 4 Model B") or arch != "armv7l":
        raise Stop(f"unexpected device identity {model!r} {arch!r}")
    try:
        root(out, True)
        contents = checked(out, "boot-readonly", r'''set -eu
export LC_ALL=C
boot=/dev/mmcblk0p1
p=/opt/afdo_agent/k1f-1/boot-ro
test "$(id -u)" = 0
test "$(blkid -s UUID -o value "$boot")" = 404C-7537
! findmnt -rn -S "$boot"
! mountpoint -q "$p"
mount -t vfat -o ro,nosuid,nodev,noexec "$boot" "$p"
trap 'cd /; umount "$p"' EXIT
findmnt -nr -o OPTIONS "$p" | grep -Eq '(^|,)ro(,|$)'
grep -qx 'kernel=zImage-kbase' "$p/tryboot.txt"
test "$(grep -c '^kernel=' "$p/tryboot.txt")" = 1
(cd "$p"; find . -type f -exec sha256sum {} + | sort -k2)
umount "$p"
trap - EXIT
echo BOOT_INVENTORY_OK''', "BOOT_INVENTORY_OK", 90)
    finally:
        root(out, False)
    final = board.plat(out / "after-root")
    if final["boot_id"] != plat["boot_id"]:
        raise Stop("PLAT boot ID changed during read-only preflight")
    inventory = "\n".join(contents.splitlines()[:-1]) + "\n"
    (out / "boot-a.sha256").write_text(inventory)
    expected = (BOARD / "expected-before-deploy.sha256").read_text()
    old = ROOT.parent / "k2c/gcov/board/expected-before-deploy.sha256"
    additions = {"./zImage-kgcov", "./zImage-kbase", "./tryboot.txt", "./cmdline-afdo.txt", "./initramfs-afdo.gz"}
    originals = {name: value for name, value in manifest(old.read_text()).items() if name not in additions}
    current = manifest(inventory)
    diff = sorted(name for name, value in originals.items() if current.get(name) != value)
    if len(originals) != 413 or diff or inventory != expected:
        changed = sorted(name for name in set(current) | set(manifest(expected)) if current.get(name) != manifest(expected).get(name))
        raise Stop(f"boot_a inventory mismatch: original mismatches {diff}; expected manifest mismatches {changed}")
    board.atomic_json(out / "passed.json", dict(plat=final, model=model, architecture=arch, original_files=413,
                                                manifest_files=len(current), tryboot_kernel="zImage-kbase",
                                                manifest_sha256=board.sha(out / "boot-a.sha256")))
    print(f"PLAT checked on {model}, {arch}, 413 original SHA-256 values matched", flush=True)


if __name__ == "__main__":
    main()
