"""Wait on run-specific host receipts before opening the shared board lock."""
import fcntl,json,os,subprocess,sys,time
from pathlib import Path
from datetime import datetime
D=Path(__file__).resolve().parents[1];S=D/'state';T=D.parent
K=T/'kernel-afdo-k0';K4=K/'k4c-dec08-restored';K5=K/'k5b-dec08-restored'
def now():return datetime.now().astimezone().isoformat()
def load(p):return json.loads(p.read_text()) if p.is_file() else {}
def put(p,v):
 tmp=p.with_suffix('.'+str(os.getpid())+'.tmp');tmp.write_text(json.dumps(v,indent=2)+'\n');tmp.replace(p)
from handoff import handoff
def main():
 while not (handoff() and (S/'registration-readback.json').exists() and (S/'ready.json').exists()):
  put(D/'progress.json',dict(stage='waiting for K5b handoff',at=now(),k4=load(K4/'heartbeat-controller.json').get('stage'),k5=load(K5/'heartbeat-controller.json').get('stage')))
  time.sleep(30)
 with (T/'board-rpi4.lock').open('rb') as fd:
  while True:
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:time.sleep(30);continue
   h=handoff(our_pid=os.getpid())
   if h:break
   fcntl.flock(fd,fcntl.LOCK_UN);time.sleep(30)
  put(S/'handoff.json',h)
  # Keep the lease across restarts of the experiment worker.
  env={**os.environ,'E2_BOARD_FD':str(fd.fileno()),'NIGHT_WORK':str(D)}
  while not (S/'outcome.json').exists():
   r=subprocess.run([sys.executable,'-B',D/'code/experiment.py'],env=env,pass_fds=(fd.fileno(),))
   if (S/'outcome.json').exists():break
   count=len(list((S/'formal').glob('*.json')));history=load(S/'interruptions.json').get('events',[])
   history.append(dict(at=now(),exit=r.returncode,verified_blocks=count));put(S/'interruptions.json',dict(events=history))
   if len(history)>1 and history[-2]['verified_blocks']==count:
    subprocess.run([sys.executable,'-B',D/'code/experiment.py','cleanup-only'],env=env,pass_fds=(fd.fileno(),))
    if not (S/'outcome.json').exists():put(S/'outcome.json',dict(status='stopped',at=now(),reason='two consecutive worker exits'))
    break
   time.sleep(65)
 put(S/'released.json',dict(at=now()))
if __name__=='__main__':
 if not (S/'released.json').exists():main()
 subprocess.run([sys.executable,'-B',D/'code/finish.py'],check=True)
 subprocess.run([sys.executable,'-B',D/'code/publish.py','results'],check=True)
