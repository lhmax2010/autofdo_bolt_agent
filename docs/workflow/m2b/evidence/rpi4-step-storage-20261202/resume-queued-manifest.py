"""Resolve an identical stage-local manifest to its original ownership binding."""
from datetime import datetime, timezone
import fcntl
import os
import signal
import json
from pathlib import Path
import runpy
import sys

from afdo_wf.common import json_load, require, sha256
from afdo_wf.live import Experiment

local=Path(sys.argv[1])
original=Experiment.push_owned

def push_original_manifest(self, source, remote):
    source=Path(source).resolve()
    registry=self.d / "host-artifacts.json"
    if registry.is_file() and remote.startswith(self.scripts+"/") and remote.endswith("-manifest.json"):
        name=remote[len(self.scripts)+1:]
        action=json_load(registry).get(self.scripts, {})
        previous=action.get("members", {}).get(name)
        if previous and previous.get("source")!=str(source):
            owned=Path(previous["source"])
            expected=previous["sha256"]
            require(previous["kind"]=="file" and owned.is_file() and not owned.is_symlink()
                and owned.is_relative_to(self.d) and sha256(source)==sha256(owned)==expected,
                "stage manifest differs from its registered original", "identity", 3)
            with (local/"manifest-alias-receipts.jsonl").open("a") as log:
                log.write(json.dumps(dict(time=datetime.now(timezone.utc).isoformat(),
                    remote=remote, alias=str(source), original=str(owned), sha256=expected,
                    adapter_sha256=sha256(Path(__file__))))+"\n")
            source=owned
    return original(self, source, remote)


board_lock=Path(json_load(local/"job.json")["workdir"])/"temp/board-rpi4.lock"
flock=fcntl.flock

def queue_board(fd, operation):
    if operation != fcntl.LOCK_EX|fcntl.LOCK_NB or Path(os.readlink(f"/proc/self/fd/{fd.fileno()}")) != board_lock:
        return flock(fd, operation)
    def timed_out(signum, frame):
        raise TimeoutError("RPi4 board lock wait exceeded 8 hours")
    old=signal.signal(signal.SIGALRM,timed_out)
    signal.setitimer(signal.ITIMER_REAL,8*3600)
    try:
        with (local/"board-queue-receipts.jsonl").open("a") as out:
            out.write(json.dumps(dict(status="queued",pid=os.getpid(),time=datetime.now(timezone.utc).isoformat()))+"\n")
        flock(fd, fcntl.LOCK_EX)
        with (local/"board-queue-receipts.jsonl").open("a") as out:
            out.write(json.dumps(dict(status="acquired",pid=os.getpid(),time=datetime.now(timezone.utc).isoformat()))+"\n")
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,old)

fcntl.flock=queue_board

Experiment.push_owned=push_original_manifest
script=local/"board-stages.py"
sys.argv[0]=str(script)
runpy.run_path(str(script), run_name="__main__")
