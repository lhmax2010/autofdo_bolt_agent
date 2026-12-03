"""Detached PoC controllers with independently recorded duty and terminal status."""
from argparse import ArgumentParser, REMAINDER
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time


def save(path, data):
    pending = path.with_suffix(".pending")
    with pending.open("w") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    pending.replace(path)


def stamp():
    return datetime.now(timezone.utc).isoformat()


def progress(path):
    if not path.is_file():
        return {"stage": "starting", "block": None, "round": None}
    data = json.loads(path.read_text())
    return {"block": None, "round": None, **data}


def terminal(directory, path, **status):
    save(directory / "terminal.json", {**status, "ended_at": stamp(), "progress": progress(path)})


def supervise(directory, path, command):
    child = None
    requested = None

    def stop(sig, frame):
        nonlocal requested
        requested = sig
        if child is not None and child.poll() is None:
            child.send_signal(sig)

    for sig in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, stop)
    try:
        child = subprocess.Popen(command)
        if requested is not None:
            stop(requested, None)
        while True:
            save(directory / "heartbeat.json", {"time": stamp(), "pid": child.pid, **progress(path)})
            try:
                code = child.wait(timeout=60)
                break
            except subprocess.TimeoutExpired:
                continue
        terminal(directory, path, exit_code=code if code >= 0 else None,
                 signal=-code if code < 0 else requested)
        return code if code >= 0 else 128 - code
    except BaseException as error:
        terminal(directory, path, exit_code=1, signal=requested, error=repr(error))
        raise


def start(directory, path, command, unit):
    directory, path = directory.resolve(), path.resolve()
    directory.mkdir(exist_ok=False, parents=True)
    output = directory / "output.log"
    script = Path(__file__).resolve()
    args = [sys.executable, "-B", str(script), "supervise", str(directory), str(path), *command]
    if shutil.which("systemd-run") and subprocess.run(
        ["systemctl", "--user", "show", "--property=Version"], capture_output=True, timeout=15
    ).returncode == 0:
        stop_post = f"{sys.executable} -B {script} stop-post {directory} {path}"
        systemd = ["systemd-run", "--user", "--no-block", "--service-type=exec", "--unit", unit,
                   "--working-directory", str(Path.cwd()), "--property", "KillMode=mixed",
                   "--property", "TimeoutStopSec=300s", "--property", f"ExecStopPost={stop_post}",
                   "--property", f"StandardOutput=append:{output}", "--property", f"StandardError=append:{output}"]
        for key in ("PATH", "TMPDIR", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE"):
            if key in os.environ:
                systemd.append(f"--setenv={key}={os.environ[key]}")
        receipt = {"method": "systemd-user", "unit": unit + ".service", "time": stamp(), "command": command}
        save(directory / "launch.json", receipt)
        subprocess.run([*systemd, "--", *args], check=True)
        return
    with output.open("ab") as stream:
        child = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=stream, stderr=stream,
                                 start_new_session=True, close_fds=True)
    save(directory / "launch.json", {"method": "setsid", "pid": child.pid, "time": stamp(), "command": command})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("start", "supervise", "stop-post"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("progress", type=Path)
    parser.add_argument("rest", nargs=REMAINDER)
    opts = parser.parse_args()
    if opts.mode == "start":
        start(opts.directory, opts.progress, opts.rest[1:], opts.rest[0])
    elif opts.mode == "supervise":
        sys.exit(supervise(opts.directory, opts.progress, opts.rest))
    else:
        output = opts.directory / "terminal.json"
        metadata = {key.lower(): os.environ.get(key) for key in ("SERVICE_RESULT", "EXIT_CODE", "EXIT_STATUS")}
        # systemd records the signal even when the supervising interpreter is killed.
        if not output.is_file():
            terminal(opts.directory, opts.progress, systemd=metadata)
        else:
            data = json.loads(output.read_text())
            save(output, {**data, "systemd": metadata})
