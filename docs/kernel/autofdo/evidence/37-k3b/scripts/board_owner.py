"""Serialize the entire RPi4 lifecycle while keeping host admission independent."""

import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
BOARD = ROOT / "hyb-v2/board"
LOCK = ROOT.parents[1] / "board-rpi4.lock"
PLAT = "395733b9c917cb98309b39cc3ec379c03ac36b3f"
ORIGINAL_CMDLINE = "1a132093c6e7220e981bd54c1a6a7bf780a19927c9787d3c9dcb7149eff106b4"


def record(event, **fields):
    with (BOARD / "board-owner.jsonl").open("a") as log:
        print(json.dumps(dict(utc=time.time(), event=event, **fields)), file=log)
    print(event, flush=True)


def is_plat(path):
    if not path.is_file():
        return False
    receipt = json.loads(path.read_text())
    return (receipt.get("build_id"), receipt.get("cmdline"), receipt.get("uid")) == (PLAT, ORIGINAL_CMDLINE, 5001)


def main():
    with LOCK.open("r") as lock:
        started = time.monotonic()
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                record("waiting_for_board_lock", waited_s=time.monotonic() - started)
                time.sleep(60)
        record("board_lock_acquired", waited_s=time.monotonic() - started)
        verify = subprocess.run([sys.executable, "-u", ROOT / "resume_preflight.py"], check=False)
        if verify.returncode:
            outcome = {"status": "STOP", "reason": "RPi4 read-only resume preflight failed",
                       "preflight_exit": verify.returncode}
            (BOARD / "terminal.json").write_text(json.dumps(outcome, indent=2) + "\n")
            record("board_lock_released_at_initial_preflight_stop", terminal=outcome)
            return verify.returncode
        rc = subprocess.run([sys.executable, "-u", BOARD / "run_formal.py"], check=False).returncode
        terminal = BOARD / "terminal.json"
        outcome = json.loads(terminal.read_text()) if terminal.is_file() else {"status": "missing_receipt"}
        if outcome["status"] == "complete":
            assert rc == 0 and is_plat(BOARD / "final-owner/plat.json")
            assert (BOARD / "finish-verify/receipts/tryboot.txt").read_bytes() == (BOARD / "formal-kbase.txt").read_bytes()
            record("board_lock_released_after_plat", terminal=outcome)
            return 0
        if is_plat(BOARD / "emergency-final-plat/plat.json"):
            record("board_lock_released_at_stop_on_plat", terminal=outcome)
            return rc or 1

        # A stop before any reboot can be closed only after a fresh PLAT assertion.
        if not (BOARD / "afdo-first").exists() and outcome["status"] == "STOP":
            sys.path.insert(0, str(BOARD))
            import board
            try:
                board.plat(BOARD / "stop-plat-verify")
            except Exception as error:
                record("stop_plat_probe_failed", error=repr(error))
            if is_plat(BOARD / "stop-plat-verify/plat.json"):
                record("board_lock_released_at_stop_on_plat", terminal=outcome)
                return rc or 1

        record("board_lock_retained_for_recovery", terminal=outcome)
        while not is_plat(BOARD / "recovered-plat/plat.json"):
            time.sleep(60)
        record("board_lock_released_after_recovery", terminal=outcome)
        return rc or 1


if __name__ == "__main__":
    sys.exit(main())
