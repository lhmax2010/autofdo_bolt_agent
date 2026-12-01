"""Adopt the active K3b board lease at a block boundary without a gap."""

import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
BOARD = ROOT / "hyb-v2/board"
HOST = ROOT.parents[1] / "host-gbs.lock"
BOARD_LOCK = ROOT.parents[1] / "board-rpi4.lock"
sys.path.insert(0, str(BOARD))
from host_priority import lock_rows, writers

OWNER = "kernel-k3b-board.service"
PIPELINE = "kernel-k3b-pipeline.service"


def unit_pid(unit):
    return int(subprocess.check_output(["systemctl", "--user", "show", unit, "-p", "MainPID", "--value"]))


def log(event, **fields):
    row = dict(event=event, utc=datetime.now(timezone.utc).isoformat(), **fields)
    with (BOARD / "priority-handoff.jsonl").open("a") as stream:
        print(json.dumps(row), file=stream)
    print(row, flush=True)


def hashes():
    return {str(path.relative_to(BOARD)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((BOARD / "formal").glob("block-*/block.json"))}


def plant_terminal(outcome):
    temp = ROOT / "pipeline-state.tmp"
    temp.write_text(json.dumps(dict(stage="STOP", utc=time.time(), phase="board", terminal=outcome), indent=2) + "\n")
    temp.replace(ROOT / "pipeline-state.json")


def main(repo, owner, driver, boundary, discarded=0):
    def board_still_owned():
        return {"pid": owner, "mode": "WRITE", "waiting": False} in lock_rows(BOARD_LOCK)

    assert unit_pid(OWNER) == owner and board_still_owned() and unit_pid(PIPELINE)
    log("boundary_handoff_queued", requested_after=boundary, finished_discarded_block=discarded or None,
        current_host=lock_rows(HOST), external_writers=writers(HOST), original_driver=driver, board_owner=owner)
    with HOST.open("r") as barrier:
        fcntl.flock(barrier, fcntl.LOCK_EX)
        deadline = time.monotonic() + 20
        while len(hashes()) < boundary and time.monotonic() < deadline:
            time.sleep(.1)
        accepted = hashes()
        assert len(accepted) == boundary and board_still_owned()
        last = json.loads((BOARD / f"formal/block-{boundary:02d}/block.json").read_text())
        assert last["status"] == "complete"
        next_block = BOARD / f"formal/block-{boundary+1:02d}"
        if discarded:
            assert discarded == boundary + 1
            attempt = next_block / "attempt-01"
            receipt = json.loads((attempt / "attempt.json").read_text())
            assert receipt["status"] == "technical_failure" and receipt["reason"] == "host_build_overlap"
            assert not (next_block / "attempt-02").exists()
            latest = json.loads((attempt / "technical-return/plat/plat.json").read_text())
            assert latest["build_id"].startswith("395733b9") and latest["uid"] == 5001
        else:
            assert not any(next_block.glob("attempt-*/leg-*/driver.jsonl"))
        for leg in last["paired"]:
            plat = json.loads((BOARD / leg["path"] / "returned/plat/plat.json").read_text())
            assert plat["build_id"].startswith("395733b9") and plat["uid"] == 5001
        assert not any(row["pid"] == driver and not row["waiting"] for row in lock_rows(HOST))
        log("boundary_verified_shared_released", accepted=accepted, finished_discarded_block=discarded or None, external_writers=writers(HOST))
        subprocess.run(["systemctl", "--user", "stop", PIPELINE], check=True)
        assert board_still_owned()
        state = Path(f"/proc/{driver}/stat").read_text().rsplit(")", 1)[1].split()
        assert int(state[1]) == owner
        os.kill(driver, signal.SIGTERM)
        deadline = time.monotonic() + 8
        while Path(f"/proc/{driver}/stat").exists() and time.monotonic() < deadline:
            time.sleep(.1)
        assert not Path(f"/proc/{driver}/stat").exists() and board_still_owned()
        assert accepted == hashes() and not (BOARD / "terminal.json").exists()
        fcntl.flock(barrier, fcntl.LOCK_UN)
    log("handoff_barrier_released", board_owner=owner, external_writers=writers(HOST))
    assert board_still_owned()
    rc = subprocess.run([sys.executable, "-u", BOARD / "run_formal.py"], check=False).returncode
    terminal = BOARD / "terminal.json"
    outcome = json.loads(terminal.read_text()) if terminal.is_file() else {"status": "missing_receipt"}
    if outcome["status"] == "complete":
        assert rc == 0
        final = (BOARD / "final-owner/plat.json").read_bytes()
        assert (BOARD / "finish-verify/receipts/tryboot.txt").read_bytes() == (BOARD / "formal-kbase.txt").read_bytes()
    else:
        plant_terminal(outcome)
        emergency = BOARD / "emergency-final-plat/plat.json"
        if not emergency.is_file():
            log("board_lease_held_for_device_recovery", terminal=outcome)
            return rc or 1
        final = emergency.read_bytes()
    assert json.loads(final)["build_id"].startswith("395733b9") and json.loads(final)["uid"] == 5001
    recovered = BOARD / "recovered-plat"
    recovered.mkdir()
    (recovered / "plat.tmp").write_bytes(final)
    (recovered / "plat.tmp").replace(recovered / "plat.json")
    deadline = time.monotonic() + 75
    while board_still_owned() and time.monotonic() < deadline:
        time.sleep(.5)
    assert not board_still_owned()
    log("board_lease_released_after_final_plat", board_owner=owner, terminal=outcome)
    if outcome["status"] != "complete":
        return rc or 1
    return subprocess.run([sys.executable, "-u", ROOT / "pipeline.py", repo], check=False).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], *map(int, sys.argv[2:])))
