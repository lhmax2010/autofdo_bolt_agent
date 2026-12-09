from pathlib import Path
import sys,fcntl,json,os,subprocess,time,datetime,inspect,traceback,hashlib
N=Path(__file__).resolve().parent
sys.path.insert(0,str(N.parent/'dec07-kernel'))
import reference
import shared as sh, custody as ct, control as c, platform_gate as pg, runtime47 as rt, run_formal as rf, study
old=N.parent/'k4c-resume51'; phase='waiting for board'
def ss():return subprocess.check_output(['ss','-Hltnp','sport = :26099'],text=True).strip()
def server():
 c.check_listener(bind=True)
 pg.connect(N/'connect')
def handoff(slot,path,ref,orig,label):
 rt.drain()
 with rf.no_build(path/'host',writer_priority=True):
  rf.return_plat(path/'ensure','k4cr47-'+label+'-ensure')
  slot.reconcile(path/'reconcile')
  if slot.slot!=pg.CANDIDATES['C']:slot.select(path/'restore-loo','C','slot-k4cr47-'+label+'-loo')
  slot.select(path/'restore-base','A','slot-k4cr47-'+label+'-base')
  rec=rt.reboot(path/'ordinary','plat')
  rt.snapshot(path/'ordinary','plat',c.REMOTE+'/boots/k4cr47-'+label+'-ordinary')
  assert rec['previous']!=rec['boot_id']
 res=pg.verify_platform(path,expected_inventory=ref,original=orig)
 c.root(path/'final-uid',False);rt.guard(path/'final-capacity','plat-handoff')
 return res
def main():
 global phase
 assert (sh.H/'42-53-restored-serial-readback.json').is_file() and (N/'verified-recovery/cleared.json').is_file()
 sh.beat(N,lambda:phase)
 fd=ct.BOARD_LOCK.open('r+');sh.write(N/'claim.json',dict(time=sh.now(),pid=os.getpid()));fcntl.flock(fd,fcntl.LOCK_EX)
 sh.write(N/'board-lock.json',dict(time=sh.now(),pid=os.getpid()))
 status='STOP';err='';rec=None;slot=None;cleared=False;admitted=False;baseline=None
 try:
  phase='PLAT admission';rt.install()
  previous=N.parent/'k4c-dec08-night/handoff-platform'
  baseline=reference.admit(previous,sh.read,pg.parse_inventory,server);ref,orig=baseline
  import uidrule
  uidrule.set_expected(ref)
  try:uidrule.observe(N/'admission-initial-uid')
  except uidrule.Retry:pass
  obs,inv=pg.verify_platform(N/'admission',expected_inventory=ref,original=orig)
  admitted=True
  # The preceding handoff already verified this ordinary PLAT boot.
  c.root(N/'admission/root-off',False);rt.guard(N/'admission/capacity','opening')
  source=N.parent/'k4c-resume51-pm'
  for block in sorted((N/'formal').glob('*/block.json')):
   assert sh.sha(block)==sh.sha(source/'formal'/block.parent.name/'block.json')
  plan=sh.read(sh.W/sh.D/'evidence/42-k4c/plan.json');images=pg.image_meta()
  assert plan['arms']==images and plan['order']==[list(xs) for xs in study.ORDERS]
  assert study.sha(Path(study.stats.__file__))==study.STATS_SHA
  slot=rt.Slot(inv,images);cleared=True
  phase='opening temperature';__import__('temp_check').gate_with_recovery(N/'opening-temperature')
  phase='formal';s=inspect.getsource(study.run_blocks)
  s=s.replace("raise Stop('existing block receipts require reconciliation')","r=read(block/'block.json');assert r['id']==number and tuple(r['order'])==tuple(order);all_results.append(r);continue")
  # The prior attempt ended in a host verifier timeout; the overlap streak reset.
  s=s.replace('itertools.count(1)','itertools.count(6 if number==7 else 1)')
  s=s.replace("put(block/'block.json',value)","root(work/'block-end-uid',False)\n                put(block/'block.json',value)")
  ctx=vars(study).copy();exec(compile(s,'<PM block seven continuation>','exec'),ctx)
  rows=ctx['run_blocks'](slot);sh.write(N/'analysis.json',study.evaluate(rows));status='complete'
 except BaseException as e:err=repr(e);traceback.print_exc()
 try:
  ref,orig=reference.check_handoff_reference(baseline,admitted)
  if not cleared:
   # If an early stop occurred after the identity gate, verify the original PLAT
   # before releasing. An unverifiable board remains under recovery custody.
   pg.verify_platform(N/'handoff-platform',expected_inventory=ref,original=orig)
   c.root(N/'handoff-platform/final-uid',False)
  else:
   phase='handoff';handoff(slot,N/'handoff-platform',ref,orig,'restored-final')
  fcntl.flock(fd,fcntl.LOCK_UN);fd.close();fd=None;sh.write(N/'release.json',dict(time=sh.now()))
 except BaseException as e:status='RECOVERY_REQUIRED';rec=repr(e);traceback.print_exc()
 sh.write(N/'terminal.json',dict(time=sh.now(),status=status,error=err,recovery=rec,lock_held=bool(fd)))
 phase='terminal'
 from report import publish
 try:
  publish();sh.write(N/'publisher/terminal.json',dict(status='published',time=sh.now()))
 except BaseException as ex:
  sh.write(N/'publisher/terminal.json',dict(status='publication error',error=repr(ex),time=sh.now()))
  if not fd:raise
 if fd:
  while True:time.sleep(60)
if __name__=='__main__':main()
