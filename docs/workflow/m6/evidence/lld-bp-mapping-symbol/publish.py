from pathlib import Path
import fcntl,hashlib,json,shutil,subprocess,datetime
d=Path(__file__).resolve().parents[1];t=d.parent;wt=t/'m6-p1-verification-report-20261202'
def g(*a):return subprocess.check_output(['git','-C',wt,*a])
with (t/'local-reports-20261202.lock').open() as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 assert not g('status','--porcelain').strip()
 g('fetch','--no-tags','origin','refs/heads/main');g('merge','--ff-only','FETCH_HEAD');paths=[]
 for p in sorted((d/'publication').rglob('*')):
  if not p.is_file():continue
  assert p.suffix in ('.txt','.md','.py','.sh','.json','.patch') and '\0' not in p.read_text()
  rel=Path('docs/workflow/m6')/p.relative_to(d/'publication');dst=wt/rel
  if dst.exists():assert p.read_bytes()==dst.read_bytes();continue
  dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst);paths.append(str(rel))
 if paths:
  g('add','-f','--',*paths);g('commit','-m','Record E4 ARM mapping-symbol fix, linker regression and admission', '--',*paths)
 for attempt in range(4):
  if subprocess.run(['git','-C',wt,'push','origin','HEAD:refs/heads/main']).returncode==0:break
  g('fetch','--no-tags','origin','refs/heads/main');g('rebase','FETCH_HEAD')
 else:raise RuntimeError('remote main push failed')
 rev=g('rev-parse','HEAD').decode().strip();g('fetch','--no-tags','origin','refs/heads/main');g('merge-base','--is-ancestor',rev,'FETCH_HEAD')
 files={}
 for src in (d/'publication').rglob('*'):
  if not src.is_file():continue
  rel=Path('docs/workflow/m6')/src.relative_to(d/'publication');data=src.read_bytes();assert g('show','FETCH_HEAD:'+str(rel))==data;files[str(rel)]=hashlib.sha256(data).hexdigest()
  local=t.parent/rel
  if not local.exists():local.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,local)
 (d/'readback.json').write_text(json.dumps(dict(commit=rev,remote=g('rev-parse','FETCH_HEAD').decode().strip(),files=files,time=datetime.datetime.now().astimezone().isoformat()),indent=2)+'\n')
