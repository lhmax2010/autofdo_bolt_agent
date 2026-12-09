"""Inspect the first K5b snapshot offline. No SDB, board access or builds."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import tarfile
import tempfile

def digest(data):
    return hashlib.sha256(data).hexdigest()

def inspect(root):
    attempt = root / "first/B/attempt-1"
    archive = attempt / "exception-archive/receipts.tar"
    receipt = json.loads((archive.parent / "verified.json").read_bytes())
    assert digest(archive.read_bytes()) == receipt["archive_sha256"]
    with tarfile.open(archive) as tar:
        members = {n: tar.extractfile("./" + n).read() for n in receipt["files"]}
    assert all(digest(members[n]) == h for n, h in receipt["files"].items())
    probe = members["direct/builtin-interfaces"]
    raw = (attempt / "builtin-interfaces.stdout").read_bytes()
    meta = json.loads((attempt / "builtin-interfaces.json").read_bytes())
    assert probe == b"bow              v1.2.0\n"
    assert raw.replace(b"\r\n", b"\n").endswith(probe)
    assert b"K5_BUILTINS_OK" not in raw and not members["direct/modules"]
    assert meta["returncode"] == 0
    command = shlex.split(meta["argv"][-1])
    assert command[:4] == ["bash", "-o", "pipefail", "-c"]
    body, dest = command[4].rsplit(" | tee ", 1)
    assert body.startswith("(set -eu\n") and dest.endswith("/direct/builtin-interfaces")
    steps = body[1:-1].splitlines()
    # Counterfactual local inputs for the suffix after bow, never board observations.
    # Preserve the two actual test expressions, the actual grep loop and pipefail.
    trials = {}
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        phy, bt = work / "phy", work / "bluetooth"
        phy.mkdir(); bt.mkdir()
        syms = work / "symbols"; syms.touch()
        bow = work / "bow"; bow.write_bytes(probe)
        lines = [steps[0], "cat " + shlex.quote(str(bow)), *steps[6:]]
        script = "\n".join(lines).replace("/sys/class/ieee80211", str(phy)).replace("/sys/class/bluetooth", str(bt)).replace("/proc/kallsyms", str(syms))
        assert len(steps) == 10 and steps[6].startswith('test -n "$(ls -A /sys/class/ieee80211)')
        for case in ("empty_phy", "empty_bluetooth", "missing_symbol"):
            if case == "empty_bluetooth": (phy / "phy0").touch()
            if case == "missing_symbol": (bt / "hci0").touch()
            p = subprocess.run(["bash", "-o", "pipefail", "-c", "(" + script + ") | tee " + str(work/"out")], capture_output=True)
            assert p.returncode == 1 and p.stdout == probe and (work/"out").read_bytes() == probe
            trials[case] = {"bash_rc": p.returncode, "stdout_sha256": digest(p.stdout)}
    return {"archive_sha256": receipt["archive_sha256"], "verified_files": len(members), "host_stdout_sha256":digest(raw), "board_stdout_sha256":digest(probe), "host_sdb_rc":meta["returncode"], "probe_steps":steps, "offline_suffix_controls":trials}
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("campaign", type=Path)
    print(json.dumps(inspect(parser.parse_args().campaign), indent=2))
