from pathlib import Path
import os,sys,json,hashlib,shutil
from datetime import datetime
from zoneinfo import ZoneInfo
D=Path(os.environ['NIGHT_WORK']);W=D.parents[1];T=W/'temp';E2=T/'efl-e2-20261204';E1=T/'efl-e1-p27-20261204';ZONE=ZoneInfo('America/Los_Angeles');CUT=datetime(2026,12,9,3,tzinfo=ZONE).timestamp()
EV=D/'evidence'
CASES={'Button':'buttons','Entry':'entry','List':'list','Image':'image test','Table':'table','Progressbar':'progressbar','Calendar':'calendar','Slider':'slider'}
def load(p):return json.loads(Path(p).read_text())
def write(p,v):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix('.'+str(os.getpid())+'.pending');t.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n');t.replace(p)
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def now():return datetime.now(ZONE).isoformat()
def disk():
 free=shutil.disk_usage('/home').free
 if free<60*2**30:raise RuntimeError('/home below 60 GiB')
 return free
def progress(stage,**kw):write(D/'board-progress.json',dict(stage=stage,at=now(),**kw))
