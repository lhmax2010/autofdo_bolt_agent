"""Append the authorized report paragraph and verify the remote main blobs."""
from pathlib import Path
import datetime,fcntl,hashlib,json,shutil,subprocess,sys
D=Path(__file__).resolve().parents[1]
T=D.parent; WT=T/'m6-p1-verification-report-20261202'; ROOT=Path('docs/workflow/m6')
def git(*args):return subprocess.check_output(['git','-C',str(WT),*map(str,args)])
phase=sys.argv[1]
name={'retry-registration':'42_efl_e4_registration.md','registration':'42_efl_e4_registration.md','results':'43_efl_e4_results.md'}[phase]
files={ROOT/name:(D/(phase+'.md')).read_bytes()}
if phase=='results':
 for src in (D/'publication/evidence/efl-e4-board').iterdir():
  assert src.is_file() and src.suffix in ('.json','.tsv','.py') and '\0' not in src.read_text()
  files[ROOT/'evidence/efl-e4-board'/src.name]=src.read_bytes()
with (T/'local-reports-20261202.lock').open('r') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 assert not git('status','--porcelain').strip()
 git('fetch','--no-tags','origin','refs/heads/main');git('merge','--ff-only','FETCH_HEAD')
 base='d0ae82eed6a1c9f12e36286141d16866f72e409f' if phase=='retry-registration' else 'c020162a'
 old=git('show',base+':'+str(ROOT/name));target=WT/ROOT/name
 files[ROOT/name]=old+b'\n'+files[ROOT/name]
 assert target.read_bytes() in (old,files[ROOT/name])
 changed=[]
 for rel,blob in files.items():
  dst=WT/rel
  if dst.exists() and dst.read_bytes()==blob:continue
  assert not dst.exists() or rel==ROOT/name
  dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(blob);changed.append(str(rel))
 if changed:
  git('add','-f','--',*changed);git('commit','-m',{'retry-registration':'Register E4 directed reconnect and whole-block retry policy','registration':'Register E4 kernel handoff and serial-first RPi4 admission','results':'Report E4 board outcome and verified observations'}[phase],'--',*changed)
 for i in range(4):
  if subprocess.run(['git','-C',WT,'push','origin','HEAD:refs/heads/main']).returncode==0:break
  git('fetch','--no-tags','origin','refs/heads/main');git('rebase','FETCH_HEAD')
 else:raise RuntimeError('main push failed')
 rev=git('rev-parse','HEAD').decode().strip()
 git('fetch','--no-tags','origin','refs/heads/main');git('merge-base','--is-ancestor',rev,'FETCH_HEAD')
 for rel,blob in files.items():
  assert git('show','FETCH_HEAD:'+str(rel))==blob
  local=T.parent/rel
  if not local.exists() or (rel==ROOT/name and local.read_bytes()==old):
   local.parent.mkdir(parents=True,exist_ok=True);local.write_bytes(blob)
 receipt=dict(at=datetime.datetime.now().astimezone().isoformat(),commit=rev,readback=git('rev-parse','FETCH_HEAD').decode().strip(),files={str(r):hashlib.sha256(b).hexdigest() for r,b in files.items()})
 output=D/'state'/(phase+'-readback.json');tmp=output.with_suffix('.tmp');tmp.write_text(json.dumps(receipt,indent=2)+'\n');tmp.replace(output)
 print(rev)
