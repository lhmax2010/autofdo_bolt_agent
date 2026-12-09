"""Publish a host-side observation without opening either experiment lock."""
from datetime import datetime
from pathlib import Path
import fcntl
import hashlib
import json
import subprocess
from handoff import owners
d=Path(__file__).resolve().parents[1]
repo=d.parent/'m6-p1-verification-report-20261202'
k=d.parent/'kernel-afdo-k0'
rel=Path('docs/workflow/m6/evidence/efl-e4-board/20261208-kernel-handoff-wait.json')

def git(*args):
    return subprocess.check_output(['git','-C',str(repo),*args])

def read(p):
    return json.loads(p.read_text())

with (d.parent/'local-reports-20261202.lock').open() as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    assert not git('status','--porcelain').strip()
    git('fetch','--no-tags','origin','refs/heads/main')
    git('merge','--ff-only','FETCH_HEAD')
    path=repo/rel
    if not path.is_file():
        pids=owners()
        assert pids and not (d/'state/handoff.json').exists()
        services=['efl-e4-board-k5b-release-1208','efl-e4-recovery-k5b-release-1208']
        for service in services:
            subprocess.run(['systemctl','--user','is-active','--quiet',service],check=True)
        evidence=dict(observed_at=datetime.now().astimezone().isoformat(),status='waiting for kernel board release',
                      k4c=read(k/'k4c-dec08-restored/terminal.json'),k5b=read(k/'k5b-dec08-restored/terminal.json'),
                      board_lock_pids=pids,registration=read(d/'state/registration-readback.json')['commit'],
                      e4_formal_start=None,verified_blocks=0,complete_williams_cycles=0,
                      user_services=services)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(evidence,indent=2)+'\n')
        git('add','-f','--',str(rel))
        git('commit','-m','Record E4 waiting for K4c recovery to release board custody','--',str(rel))
    blob=path.read_bytes()
    git('push','origin','HEAD:refs/heads/main')
    git('fetch','--no-tags','origin','refs/heads/main')
    assert git('show','FETCH_HEAD:'+str(rel))==blob
    rev=git('rev-parse','HEAD').decode().strip()
    local=d.parents[1]/rel
    if not local.exists():
        local.parent.mkdir(parents=True,exist_ok=True)
        local.write_bytes(blob)
    receipt=dict(at=datetime.now().astimezone().isoformat(),commit=rev,path=str(rel),sha256=hashlib.sha256(blob).hexdigest())
    (d/'state/wait-readback.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(rev)
