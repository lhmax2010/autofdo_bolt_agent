"""Hold the shared host's exclusive lock for one bounded offline analysis."""

import fcntl
import json
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT.parents[1] / "host-gbs.lock"
GIB = 1024**3


def sample():
    memory = Path("/proc/meminfo").read_text()
    io = Path("/proc/pressure/io").read_text()
    return dict(utc=time.time(), mem_available=int(re.search(r"MemAvailable:\s+(\d+)", memory)[1]) * 1024,
                io_full_avg60=float(re.search(r"^full .*avg60=([\d.]+)", io, re.M)[1]),
                disk_available=shutil.disk_usage(ROOT).free)


def interrupted(signum, _frame):
    raise RuntimeError(f"offline guard received signal {signum}")


def run(out, command):
    cg = Path("/sys/fs/cgroup" + Path("/proc/self/cgroup").read_text().strip().split("::", 1)[1])
    limits = {name: (cg / name).read_text().strip() for name in
              ("memory.max", "memory.high", "memory.swap.max", "cpu.max")}
    assert limits == {"memory.max": str(6 * GIB), "memory.high": str(5 * GIB),
                      "memory.swap.max": "0", "cpu.max": "200000 100000"}
    started = time.monotonic()
    disk_deadline = resource_deadline = None

    def receipt(phase, **data):
        with out.open("a") as stream:
            print(json.dumps(dict(phase=phase, **data)), file=stream)

    rc = None
    with LOCK.open("r") as lock:
        try:
            while time.monotonic() - started < 8 * 3600:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    receipt("wait_lock", **sample())
                    time.sleep(60)
                    continue
                values = sample()
                now = time.monotonic()
                disk_ok = values["disk_available"] >= 50 * GIB
                resources_ok = values["mem_available"] >= 16 * GIB and values["io_full_avg60"] < 20
                receipt("admission", disk_ok=disk_ok, resources_ok=resources_ok, limits=limits, **values)
                if disk_ok and resources_ok:
                    break
                if not disk_ok and disk_deadline is None:
                    disk_deadline = now + 2 * 3600
                if not resources_ok and resource_deadline is None:
                    resource_deadline = now + 3 * 3600
                if not disk_ok and now >= disk_deadline:
                    raise TimeoutError("disk admission exceeded two hours")
                if not resources_ok and now >= resource_deadline:
                    raise TimeoutError("host resource admission exceeded three hours")
                time.sleep(600)
            else:
                raise TimeoutError("exclusive host-lock wait exceeded eight hours")
            process = subprocess.Popen(command, start_new_session=True)
            try:
                consecutive = 0
                while process.poll() is None:
                    values = sample()
                    consecutive = consecutive + 1 if values["mem_available"] < 6 * GIB else 0
                    receipt("running", low_memory_consecutive=consecutive, **values)
                    if consecutive >= 2:
                        raise RuntimeError("runtime host low-memory guard fired")
                    try:
                        process.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        pass
                rc = process.returncode
            finally:
                if process.poll() is None:
                    import os
                    os.killpg(process.pid, signal.SIGTERM)
                    try:
                        process.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait()
        finally:
            receipt("finished", exit=rc, peak_bytes=int((cg / "memory.peak").read_text()),
                    elapsed_seconds=time.monotonic() - started, **sample())
    return rc


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    sys.exit(run(Path(sys.argv[1]), sys.argv[2:]))
