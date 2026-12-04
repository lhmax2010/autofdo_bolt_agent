from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib,json,os,shutil
D=Path(__file__).resolve().parents[1]; W=D.parents[1]
E1=W/'temp/efl-e1-p27-20261204'; E0=W/'temp/efl-build-env-20261204'
WT=W/'temp/m6-p1-verification-report-20261202'
SRC=E0/'materialized-top/BUILD/efl-1.25.1'; B=SRC/'builddir'
EV=D/'publication/evidence/efl-e2-formal-20261204'
ZONE=ZoneInfo('America/Los_Angeles'); CUT=datetime(2026,12,5,6,tzinfo=ZONE).timestamp()
ARMS=['DEF','OF-1','OF-ALL','TLM-ALL']
CASES={'Button':'buttons','Entry':'entry','List':'list','Image':'image test','Table':'table','Progressbar':'progressbar','Calendar':'calendar','Slider':'slider'}
TRAIN=list(CASES)[:6]; HOLD=list(CASES)[6:]
def load(f):return json.loads(Path(f).read_text())
def write(f,obj):
 f=Path(f);f.parent.mkdir(exist_ok=True,parents=True);t=f.with_suffix(f.suffix+'.'+str(os.getpid())+'.tmp')
 t.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n');t.replace(f)
def sha(f):
 with open(f,'rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def now():return datetime.now(ZONE).isoformat()
def disk():
 if (D/'state/pipeline-stop.json').is_file():raise RuntimeError('E2 stop receipt already exists')
 free=shutil.disk_usage('/home').free
 if free<60*2**30:raise RuntimeError('host /home below 60 GiB: '+str(free))
 return free
def progress(name,**kw):write(D/'state/progress.json',dict(stage=name,**kw))
