"""Execute only the exact manifest bytes already read back from main."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

from afdo_wf import build_retention as keep
from afdo_wf.common import require, sha256

ROOT=Path.cwd()
D=Path(__file__).resolve().parent
OLD=ROOT/"temp/disk-cleanup-20261202"
spec=importlib.util.spec_from_file_location("cleanup_gate", OLD/"cleanup.py")
policy=importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)
git=[*policy.GIT,"-C",sys.argv[1]]
commit=sys.argv[2]
prefix="docs/maintenance/evidence/2026-12-02-manifest/"
log=D/"apply-results.jsonl"
pauses=D/"pauses.jsonl"
valid_prefixes=(ROOT/"temp/m2a-rpi5-prep-20261119/continuation/formal-attempt-01/roots",
                ROOT/"temp/m2b-runtime-source-20261125/run-3/roots")

def record(journal, **data):
    with journal.open("a") as out:
        out.write(json.dumps(dict(time=policy.stamp(),**data))+"\n")
        out.flush()
        if data['status']!='deleted':
            os.fsync(out.fileno())

def wait(tree):
    while True:
        observed=policy.gate(tree)
        if observed["allowed"]:
            return
        record(pauses,status="paused",gate=observed)
        time.sleep(60)

def verify_entry(row, tree, cutoff):
    p=Path(row["path"])
    require(str(p)==row["path"] and p.is_absolute() and p.is_relative_to(tree),
            "unlisted or non-canonical deletion path")
    keep.checked_path(p,ROOT)
    d=p.lstat()
    require(not stat.S_ISLNK(d.st_mode) and (d.st_dev,d.st_ino,d.st_mode,d.st_uid)==
            (row["dev"],row["ino"],row["mode"],row["uid"]) and d.st_uid==os.geteuid(),
            "path identity changed: "+str(p))
    if row["kind"]=="file":
        require(stat.S_ISREG(d.st_mode) and (d.st_size,d.st_mtime_ns,d.st_ctime_ns)==
            (row["size"],row["mtime"],row["ctime"]) and max(d.st_mtime_ns,d.st_ctime_ns)<=cutoff,
            "regular file changed: "+str(p))
        require(d.st_blocks*512<=policy.BYTE_CAP,"file now exceeds byte cap")
    else:
        require(row["kind"]=="dir" and stat.S_ISDIR(d.st_mode), "plan entry is not a directory")
    return p,d

def restore_migrations(items):
    for item in items:
        source=Path(item["old"])
        dest=keep.checked_path(item["new"], ROOT)
        require(source.is_relative_to(ROOT) and dest.is_relative_to(ROOT/"temp/preserved") and
                dest.is_file() and sha256(dest)==item["sha256"],"migration copy mismatch")

def execute():
    global git
    subprocess.run([*git,"merge-base","--is-ancestor",commit,"origin/main"],check=True)
    for f in ("delete-plan.json","exact-paths.jsonl","migration.json"):
        blob=subprocess.check_output([*git,"show",commit+":"+prefix+f])
        require(blob==(D/f).read_bytes(),"published plan differs: "+f)
    manifest=json.loads((D/"delete-plan.json").read_text())
    require(manifest["exact_paths_sha256"]==sha256(D/"exact-paths.jsonl"),"literal path manifest SHA differs")
    restore_migrations(json.loads((D/"migration.json").read_text()))
    by_root={}
    for row in map(json.loads,(D/"exact-paths.jsonl").read_text().splitlines()):
        by_root.setdefault(row["root"],[]).append(row)
    for entry in manifest["stage_roots"]:
        tree=Path(entry["path"])
        try:
            require(any(tree.is_relative_to(scope) for scope in valid_prefixes),"outside exact accepted RPi5 roots")
            tree,buildroot=keep.gbs_tree(tree,ROOT)
            require(str(buildroot)==entry["buildroot"] and sha256(entry["receipt"])==entry["receipt_sha256"],
                    "retention source or accepted receipt differs")
            rows=by_root[entry["path"]]
            reconciliation=json.loads((D/"first-unlink-reconciliation.json").read_text())
            if reconciliation["path"]==rows[0]["path"]:
                first=rows.pop(0)
                require(first==reconciliation["plan_first_entry"] and not Path(first["path"]).exists()
                    and sha256(D/"apply-initial.log")==reconciliation["failed_executor_log_sha256"],
                    "reconciled first operation differs")
                record(log,status="deleted",path=first["path"],kind=first["kind"],stage=entry["stage"],
                       bytes=first["bytes"],reconciled="initial unlink completed before its log call")
            cutoff=entry["cutoff_ns"]
            require(len({row["path"] for row in rows})==len(rows),"duplicate path")
            wait(tree)
            keep.check_mounts(tree)
            keep.check_processes(tree,buildroot)
            keep.check_git(tree,ROOT)
            for row in rows:
                verify_entry(row,tree,cutoff)
            offset=total_bytes=deleted=0
            while offset<len(rows):
                wait(tree)
                keep.check_mounts(tree)
                keep.check_processes(tree,buildroot)
                keep.check_git(tree,ROOT)
                batch=[]
                maximum=0
                for row in rows[offset:]:
                    path, data=verify_entry(row,tree,cutoff)
                    size=data.st_blocks*512 if row["kind"]=="file" else 0
                    if len(batch)>=policy.FILE_CAP or maximum+size>policy.BYTE_CAP:
                        break
                    batch.append((row,path))
                    maximum+=size
                require(batch,"empty batch")
                wait(tree)
                record(log,status="batch-verified",root=str(tree),entries=len(batch),max_bytes=maximum,
                       first=batch[0][0]["path"],last=batch[-1][0]["path"])
                for number,(row,path) in enumerate(batch):
                    if number%64==0:
                        wait(tree)
                    _,now=verify_entry(row,tree,cutoff)
                    try:
                        if row["kind"]=="file":
                            path.unlink()
                        else:
                            path.rmdir()
                    except PermissionError as error:
                        record(log,status="denied",path=str(path),operation="unlink" if row["kind"]=="file" else "rmdir",reason=str(error))
                        raise
                    freed=now.st_blocks*512 if row["kind"]=="file" and now.st_nlink==1 else 0
                    record(log,status="deleted",path=str(path),kind=row["kind"],stage=entry["stage"],bytes=freed)
                    total_bytes+=freed
                    deleted+=1
                offset+=len(batch)
                record(log,status="batch",root=str(tree),entries=len(batch),max_bytes=maximum)
                if offset<len(rows) or entry!=manifest["stage_roots"][-1]:
                    time.sleep(20)
            record(log,status="complete",stage=entry["stage"],path=str(tree),bytes=total_bytes,entries=deleted)
        except PermissionError:
            raise
        except (ValueError, OSError, RuntimeError) as error:
            record(log,status="skipped",stage=entry["stage"],path=str(tree),reason=str(error))

if __name__=="__main__":
    execute()
