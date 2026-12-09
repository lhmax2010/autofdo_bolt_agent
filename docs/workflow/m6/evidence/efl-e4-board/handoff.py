"""Host-only observation of the shared lock and the kernel campaign receipts."""
from pathlib import Path
import json,os,re
from datetime import datetime
T=Path(__file__).resolve().parents[2];K=T/'kernel-afdo-k0'
def load(p):
    return json.loads(p.read_text()) if p.is_file() else {}
def owners():
    s=(T/'board-rpi4.lock').stat()
    key=(os.major(s.st_dev),os.minor(s.st_dev),s.st_ino)
    matched=[]
    for line in Path('/proc/locks').read_text().splitlines():
        fields=line.split()
        if '->' in fields:fields.remove('->')
        if len(fields)<8 or fields[1]!='FLOCK':continue
        major,minor,inode=fields[5].split(':')
        if (int(major,16),int(minor,16),int(inode))==key:matched.append(int(fields[4]))
    return matched
def latest(prefix,baseline):
    # Atomic heartbeat/receipt updates change the directory mtime. Use the
    # actual first claim or the start of the controller script instead.
    def start(path):
        times=[(path/n).stat().st_mtime for n in ('claim.json','board-lock.json') if (path/n).exists()]
        times+= [p.stat().st_ctime for p in path.glob('campaign_after_notice.py')]+[p.stat().st_ctime for p in path.glob('run_after_notice.py')]
        return min(times,default=0.)
    base=K/baseline
    candidates=[base]
    for p in K.glob(prefix+'*'):
        if p!=base and p.is_dir() and start(p)>start(base):candidates.append(p)
    return max(candidates,key=start)
def handoff(our_pid=None):
    k4=latest('k4c-', 'k4c-dec08-restored');k5=latest('k5b-', 'k5b-dec08-restored')
    term=load(k5/'terminal.json');kt=load(k4/'terminal.json')
    if term.get('status','').lower() not in ('complete','stop','stopped','deferred','recovery_required'):return
    if not kt:return
    holders=owners()
    if our_pid is None and holders:return
    if our_pid is not None and any(v!=our_pid for v in holders):return
    release4=load(k4/'release.json');release5=load(k5/'release.json')
    if any(p.is_dir() and (p/'terminal.json').exists()==False and (p/'heartbeat-controller.json').exists() for p in (k4,k5)):return
    return dict(k4_run=k4.name,k5_run=k5.name,k4_terminal=kt,k4_release=release4,
                k5_terminal=term,k5_release=release5,lock_pids=holders,at=datetime.now().astimezone().isoformat())
