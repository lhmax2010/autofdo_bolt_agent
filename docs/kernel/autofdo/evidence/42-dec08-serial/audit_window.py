from contextlib import contextmanager
import json,subprocess,time
from pathlib import Path
unit='k5a52-dec08-restored-audit.service'
audit=Path(__file__).resolve().parent.parent/'k5a-dec08-evening'
def stamp():
 from datetime import datetime
 return datetime.now().astimezone().isoformat(timespec='milliseconds')
def alive():
 return subprocess.run(['systemctl','--user','is-active','--quiet',unit]).returncode==0
@contextmanager
def paused(directory):
 p=directory/'audit-window.jsonl'
 def note(what):
  with p.open('a') as out:print(json.dumps(dict(time=stamp(),event=what,unit=unit)),file=out,flush=True)
 if not alive():
  if not (audit/'terminal.json').is_file():raise RuntimeError('audit unit inactive without terminal receipt')
  note('audit already ended')
  yield
  return
 try:
  cp=subprocess.run(['systemctl','--user','freeze',unit],capture_output=True)
  group=subprocess.check_output(['systemctl','--user','show',unit,'--value','-p','ControlGroup'],text=True).strip()
  file=Path('/sys/fs/cgroup')/group.lstrip('/')/'cgroup.events'
  if cp.returncode or not file.is_file() or 'frozen 1' not in file.read_text().splitlines():
   if not (audit/'terminal.json').exists():raise RuntimeError('audit freeze not verified')
  note('frozen or finished before block');yield
 finally:
  if alive():subprocess.run(['systemctl','--user','thaw',unit],check=True)
  note('block ended; audit runnable')
