"""Plan exact-path cleanup of already accepted RPi5 FFmpeg BUILD residue."""
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import time

from afdo_wf.common import require, save, sha256
from afdo_wf import build_retention as keep

ROOT=Path.cwd()
D=Path(__file__).resolve().parent
OLD=ROOT/"temp/disk-cleanup-20261202"
spec=importlib.util.spec_from_file_location("previous_retention", OLD/"accepted-build-batches.py")
prior=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
policy=prior.policy

def wait(tree=None):
    while True:
        observed=policy.gate(tree)
        if observed["allowed"]:
            return
        policy.record("pm-manifest-pauses.jsonl", observed)
        time.sleep(60)

def attest(row):
    new=keep.checked_path(ROOT/row["retained"], ROOT)
    require(new.is_file() and sha256(new)==row["sha256"], "migration copy differs: "+str(new))
    return dict(old=str(ROOT/row["source"]),new=str(new),sha256=row["sha256"])

def run():
    wait()
    candidates=prior.eligible()
    known=prior.INDEX
    archived=json.loads(known.read_text()) if known.exists() else {}
    migrations={}
    for entry in archived.values():
        for item in entry["files"]:
            bound=attest(item)
            migrations[bound["old"]]=bound
    refs=policy.References([dict(path=str(path.relative_to(ROOT)),kind="compile") for path in candidates])
    plan=[]
    skipped=[]
    for tree, (run, receipt, chain, variant) in candidates.items():
        label=f"{run.parent.name}/{run.name}/{variant['variant']}"
        try:
            wait(tree)
            tree,buildroot=keep.gbs_tree(tree,ROOT)
            keep.check_mounts(tree)
            keep.check_git(tree,ROOT)
            keep.check_processes(tree,buildroot)
            snapshot=prior.snapshot(tree,prior.CUTOFF)
            preserved=prior.preserve(tree,run,receipt,chain,variant,snapshot,refs)
            for item in preserved["files"]:
                bound=attest(item)
                migrations[bound["old"]]=bound
            require(snapshot==prior.snapshot(tree,prior.CUTOFF), "BUILD changed during planning")
            entries=[]
            leaves=set()
            for rel, row in snapshot.items():
                path=tree/rel
                dev,ino,mode,size,blocks,links,mtime,ctime,uid=row
                if stat.S_ISREG(mode):
                    if blocks*512>policy.BYTE_CAP:
                        skipped.append(dict(path=str(path),stage=label,reason="file exceeds 2 GiB per batch"))
                        leaves.add(path)
                        continue
                    entries.append(dict(path=str(path),kind="file",bytes=blocks*512 if links==1 else 0,
                                        dev=dev,ino=ino,size=size,mode=mode,mtime=mtime,ctime=ctime,uid=uid))
                elif not stat.S_ISDIR(mode):
                    skipped.append(dict(path=str(path),stage=label,reason="symlink preserved"))
                    leaves.add(path)
            parents={parent for path in leaves for parent in path.parents}
            for rel,row in snapshot.items():
                path=tree/rel
                if stat.S_ISDIR(row[2]) and path not in parents:
                    entries.append(dict(path=str(path),kind="dir",bytes=0,dev=row[0],ino=row[1],
                                        mode=row[2],uid=row[-1]))
            entries.sort(key=lambda item:(item["kind"]=="dir", -len(Path(item["path"]).parts), item["path"]))
            plan.append(dict(path=str(tree),stage=label,buildroot=str(buildroot),
                reasoning="accepted receipt; runtime ELF/RPM hashes verified; referenced files separately migrated",
                receipt=str(receipt),receipt_sha256=sha256(receipt),
                cutoff_ns=prior.CUTOFF,bytes=sum(item["bytes"] for item in entries),
                file_count=sum(item["kind"]=="file" for item in entries),entries=entries))
        except PermissionError:
            raise
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as error:
            skipped.append(dict(path=str(tree),stage=label,reason=str(error)))
    plan.sort(key=lambda item:item["bytes"],reverse=True)
    header=[{key:value for key,value in row.items() if key!="entries"} for row in plan]
    with (D/"exact-paths.jsonl").open("w") as stream:
        for row in plan:
            for item in row["entries"]:
                stream.write(json.dumps(dict(root=row["path"], **item), separators=(",", ":"))+"\n")
    save(D/"delete-plan.json",dict(stage_roots=header,
         skipped=skipped,exact_paths_sha256=sha256(D/"exact-paths.jsonl")))
    save(D/"migration.json", sorted(migrations.values(),key=lambda item:item["old"]))
    print(json.dumps(dict(roots=len(plan),files=sum(row["file_count"] for row in plan),
                          planned_bytes=sum(row["bytes"] for row in plan),migrations=len(migrations),
                          skipped=len(skipped))))
if __name__=="__main__":
    run()
