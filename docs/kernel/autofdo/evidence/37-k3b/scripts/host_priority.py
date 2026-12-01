"""Identify queued exclusive owners of the host build lock."""

import json
import os
from pathlib import Path


def lock_rows(path, table=Path("/proc/locks")):
    identity = path.stat()
    key = (os.major(identity.st_dev), os.minor(identity.st_dev), identity.st_ino)
    rows = []
    for text in table.read_text().splitlines():
        parts = text.split()
        waiting = parts[1] == "->"
        row = parts[2:] if waiting else parts[1:]
        if len(row) < 5 or row[0] != "FLOCK":
            continue
        major, minor, inode = row[4].split(":")
        if (int(major, 16), int(minor, 16), int(inode)) == key:
            rows.append(dict(pid=int(row[3]), mode=row[2], waiting=waiting))
    return rows


def option(argv, key):
    for index, value in enumerate(argv):
        if value.startswith(key + "="):
            return value.split("=", 1)[1]
        if value == key and index + 1 < len(argv):
            return argv[index + 1]
    return None


def local_path(value, cwd, workspace):
    path = (cwd / value).resolve() if value else None
    return path if path is not None and path.is_relative_to(workspace) else None


def workflow_receipts(output):
    for pattern in ("gbs-wait.json", "execution/gbs-wait.json", "*/execution/gbs-wait.json",
                    "*/*/execution/gbs-wait.json", "stages/*/gbs-wait.json",
                    "stages/*/*/gbs-wait.json", "stages/*/*/execution/gbs-wait.json"):
        yield from output.glob(pattern)


def same_open_file(proc, identity):
    for fd in (proc / "fd").iterdir():
        try:
            st = fd.stat()
        except OSError:
            continue
        if (st.st_dev, st.st_ino) == (identity.st_dev, identity.st_ino):
            return True
    return False


def polling_writers(path, owners, proc_root=Path("/proc")):
    """Workflow's nonblocking flock is visible only through its live wait receipt."""
    workspace = path.parents[1]
    identity = path.stat()
    for proc in proc_root.iterdir():
        if not proc.name.isdecimal() or int(proc.name) in owners:
            continue
        try:
            comm = (proc / "comm").read_text().strip()
            if not comm.startswith(("python", "afdo", "flock")):
                continue
            argv = os.fsdecode((proc / "cmdline").read_bytes()).rstrip("\0").split("\0")
            scope = " ".join(argv).lower() + (proc / "cgroup").read_text().lower()
            if not any(name in scope for name in ("m6", "m2b", "afdo_wf")):
                continue
            if not same_open_file(proc, identity):
                continue
            cwd = (proc / "cwd").resolve()
            output = option(argv, "--output")
            if not output:
                job = local_path(option(argv, "--job"), cwd, workspace)
                if job is not None and job.is_file():
                    output = json.loads(job.read_text()).get("output")
            directory = local_path(output, cwd, workspace)
            if directory is None:
                continue
            for receipt in workflow_receipts(directory):
                try:
                    record = json.loads(receipt.read_text())
                except (ValueError, OSError):
                    continue
                checks = record.get("checks", [])
                if (record.get("path") == str(path) and record.get("mode") == "exclusive"
                        and not record.get("ended_utc") and checks
                        and checks[-1].get("phase") == "shared-lock" and checks[-1].get("ready") is False):
                    yield dict(pid=int(proc.name), source="workflow-wait-receipt", stage=record.get("stage"),
                               invocation=record.get("invocation"), receipt=str(receipt.relative_to(workspace)))
                    break
        except (OSError, ValueError, RuntimeError):
            continue


def writers(path):
    rows = lock_rows(path)
    owners = {row["pid"] for row in rows if not row["waiting"]}
    states = [dict(row, source="kernel-flock") for row in rows if row["mode"] == "WRITE"]
    states.extend(polling_writers(path, owners | {row["pid"] for row in states}))
    return sorted(states, key=lambda row: row["pid"])
