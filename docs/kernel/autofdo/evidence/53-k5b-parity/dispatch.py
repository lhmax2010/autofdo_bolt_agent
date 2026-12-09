from pathlib import Path
import fcntl,json,os,subprocess,sys,time,traceback
n=Path(__file__).resolve().parent;k=n.parent
sys.path.insert(0,str(k/'dec07-kernel'))
import shared as sh
control=n/'supervisor';phase='离线校验'
sh.beat(control,lambda: phase)
def publish_registration():
 global phase
 expected=sh.read(k/'k5b-dec09-overlap/plan.json')
 inputs={key:expected[key] for key in ('arms','order','seed','stats_sha')}
 inputs['execution']={p.name:sh.sha(p) for p in n.iterdir() if p.suffix in ('.py','.sh')}
 inputs['archive_sha256']=sh.read(k/'k5b-dec09-overlap/first/B/attempt-1/exception-archive/verified.json')['archive_sha256']
 test=subprocess.check_output([sys.executable,'-B',str(n/'test_parity.py')])
 files={'evidence/53-k5b-parity/'+s:(n/s).read_bytes() for s in ('builtin-parity.sh','parity.py','test_parity.py','archive-replay.txt','dispatch.py','campaign_after_notice.py','runtime47.py')}
 files['evidence/53-k5b-parity/tests.txt']=test
 files['evidence/53-k5b-parity/inputs.json']=(json.dumps(inputs,indent=2)+'\n').encode()
 f='53_k5b_registration.md'
 files[f]=(sh.W/sh.D/f).read_bytes().rstrip()+b'\n'+(n/'registration.md').read_bytes()
 phase='登记推送读回'
 sh.publish('53-k5b-parity',files,'Register and replay K5b platform-equivalence criteria')
 (n/'previous54.md').write_bytes((sh.W/sh.D/'54_k5b_results.md').read_bytes())
def run():
 global phase
 publish_registration()
 phase='等候板锁'
 with (sh.R/'temp/board-rpi4.lock').open('rb') as fd:
  fcntl.flock(fd,fcntl.LOCK_EX)
  phase='首启与计时'
  sh.write(control/'lease.json',dict(acquired=sh.now(),pid=os.getpid()))
  try:
   subprocess.run([sys.executable,'-Bu',str(n/'campaign_after_notice.py')],env={**os.environ,'BOARD_LEASE_FD':str(fd.fileno())},pass_fds=(fd.fileno(),),check=True)
   assert (n/'handoff/passed.json').is_file() and (n/'phase-handoff.json').exists() and not sh.read(n/'terminal.json')['lock_held']
  except BaseException as err:
   if not (n/'phase-handoff.json').exists():
    phase='RECOVERY_REQUIRED';sh.write(control/'terminal.json',dict(time=sh.now(),status=phase,error=repr(err)))
    while True:time.sleep(30)
   raise
  fcntl.flock(fd,fcntl.LOCK_UN)
 release=dict(time=sh.now(),platform=sh.read(n/'handoff/passed.json'),status=sh.read(n/'terminal.json')['status'])
 sh.write(n/'release.json',release)
 f='54_k5b_results.md'
 msg='\n\nPLAT 终态复核通过后，板锁于 '+release['time']+' 释放。\n'
 sh.publish('54-k5b-parity-release',{f:(sh.W/sh.D/f).read_bytes().rstrip()+msg.encode(),'evidence/54-k5b-parity/release.json':(n/'release.json').read_bytes()},'Record K5b platform verification and lease release')
 phase='已交还';sh.write(control/'terminal.json',dict(time=sh.now(),status=release['status'],release=release['time']))
try:run()
except BaseException as err:
 sh.write(control/'terminal.json',dict(time=sh.now(),status='controller error',error=repr(err)));raise
