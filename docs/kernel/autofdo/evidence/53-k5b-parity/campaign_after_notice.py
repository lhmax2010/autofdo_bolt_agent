from pathlib import Path
import sys,os,json,random,time,fcntl,traceback,hashlib,inspect
N=Path(__file__).resolve().parent;sys.path.insert(0,str(N.parent/'dec07-kernel'))
import shared as sh
import control as c,platform_gate as pg,runtime47 as rt,run_formal as rf,study,custody as ct,board
H=sh.H;prior=N.parent/'k4c-dec09-overlap'; E=N.parent/'dec08-k5-night/evidence'; audit=N.parent/'k5a-dec08-evening'
phase='等待 K4c 与构建验收'
def store(p,v):sh.write(N/p,v)
def report(status,reason,release=False):
 lines=['# K5b 补丁级别配对结果','',f'状态 **{status}**。{reason}']
 a=N/'analysis.json'
 if a.exists():
  v=sh.read(a);lines+=['','| 基准 | 耗时变化 | bootstrap 95% CI | t 95% CI | 判定 |','|---|---:|---|---|---|']
  for w,r in v.items():
   z=r['primary']
   if 'estimate' not in z:
    lines.append(f"| {w} | — | — | — | {z['verdict']} |");continue
   ci=lambda k:' 至 '.join(f'{i:+.3%}' for i in z[k])
   lines.append(f"| {w} | {z['estimate']:+.3%} | {ci('bootstrap_CI95')} | {ci('t_CI95')} | {z['verdict']} |")
  retention=v['pipe']['primary'].get('estimate',float('nan'))/-.07107
  lines+=['',f'相对旧内核 pipe −7.107%（约 −7.11%） 的收益保留点估计为 {retention:.2%}。两个时期的模块配置与测量时间不同，不能把差值全部归因于补丁或 profile 老化。']
 if release:lines+=['','PLAT 验收通过于 '+sh.read(N/'phase-handoff.json')['time']+'。板锁由共同持锁的上层控制器在完成交接后释放。']

 lines+=['','采用 53 号功能对等标准。K4c 旧臂加载模块，K′ 两臂使用内建驱动，测量时间亦不同。Wi-Fi PHY 与 PLAT 同样不可用时准入；蓝牙要求 hci0 枚举，允许早期未加载 BCM4345C0.hcd。']
 for arm in ('B','C'):
  accepted=N/'first'/arm/'accepted.json'
  if accepted.exists():lines+=['',f"首启 {arm} 验收通过，boot-id {sh.read(accepted)['boot']['boot_id']}。"]
 lines+=['',f"有效区块 {len(list(N.glob('formal/block-*/block.json')))}/10。"]
 paths=[*N.glob('formal/block-*/block.json'),*N.glob('formal/*/*/attempt.json'),*N.rglob('measurement-result.json')]
 paths.extend([N/p for p in ('analysis.json','terminal.json','admission/passed.json','handoff/passed.json','release.json','events.jsonl') if (N/p).exists()])
 paths+=list(N.rglob('transport-observation.json'))+list(N.rglob('target-access.jsonl'))
 paths+=list(N.rglob('*.serial.stdout'))+list(N.rglob('capacity.json'))+list(N.rglob('verified.json'))
 paths+=list(N.rglob('builtin-interfaces.raw'))+list(N.rglob('parity-status.json'))+list(N.glob('first/*/accepted.json'))+list(N.rglob('remove-verified.stdout'))
 files={str(Path('evidence/54-k5b-parity')/p.relative_to(N)):p.read_bytes() for p in paths}
 if a.exists():
  import strata
  strata.add_files(N,'K5b',study.stats,lines,files,'evidence/54-k5b-parity')
 files['54_k5b_results.md']=('\n'.join(lines)+'\n\n## 前次首启诊断与交还\n\n').encode()+(N/'previous54.md').read_bytes()
 sh.publish('54-k5b-parity',files,'Record K5b admission gates and paired measurements')
def main():
 global phase
 assert (H/'42-53-restored-serial-readback.json').exists()
 sh.beat(N,lambda:phase)
 while True:
  k4=sh.read(prior/'terminal.json') if (prior/'terminal.json').exists() else {}
  k5=sh.read(audit/'terminal.json') if (audit/'terminal.json').exists() else {}
  if (k4 and (k4['status']=='RECOVERY_REQUIRED' or not (prior/'phase-handoff.json').exists())) or (k5 and k5['status']!='complete'):
   msg='K4c 未取得十个有效区块或 K5a 审计未通过。K5b 未取板锁。'
   store('terminal.json',dict(status='deferred',time=sh.now(),k4=k4,k5=k5));report('未入场',msg);return
  if k4 and k5 and (prior/'phase-handoff.json').exists() and (H/'51-dec09-overlap-readback.json').exists() and (H/'52-evening-complete-readback.json').exists():break
  time.sleep(20)
 assert (prior/'handoff-platform/passed.json').is_file() and not k4['lock_held']
 previous=N.parent/'k5b-dec09-overlap'/'handoff'
 current=sh.read(previous/'passed.json');images={}
 for arm,lab,file in [('B','base','zImage-kprime-base'),('C','afdo','zImage-kprime-old')]:
  meta=sh.read(E/(lab+'-first-products.json'));p=sh.R/sh.read(audit/'evidence/completion.json')['builds']/(lab+'-first')/'home/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4/arch/arm/boot/zImage'
  assert meta['arch/arm/boot/zImage']['sha256']==sh.sha(p) and p.stat().st_size<=15880192
  images[arm]=dict(build_id=meta['build_id'],sha256=sh.sha(p),path=str(p.relative_to(sh.R)),file=file)
 seed=20261207;order=[['B','C']]*5+[['C','B']]*5;random.Random(seed).shuffle(order)
 old_meta=pg.image_meta()['C']
 plan=dict(seed=seed,order=order,arms=images,restore=old_meta,primary='pipe',epsilon=.01,n=10,stats_sha=study.sha(Path(study.stats.__file__)),scripts={p.name:sh.sha(p) for p in N.iterdir() if p.suffix in ('.py','.sh')})
 assert plan['stats_sha']==study.STATS_SHA
 store('plan.json',plan);phase='登记与远端读回'
 evidence=sh.W/sh.D/'evidence/53-k5b-parity'
 registered=sh.read(evidence/'inputs.json')
 assert plan['arms']==registered['arms'] and plan['order']==registered['order'] and plan['stats_sha']==registered['stats_sha']
 assert all(sh.sha(N/name)==digest for name,digest in registered['execution'].items())
 assert (H/'53-k5b-parity-readback.json').is_file()
 pg.CANDIDATES=dict(B='zImage-kprime-base',C='zImage-kprime-old',prior='zImage-kafdo-loo')
 c.IDS.update(primebase=images['B']['build_id'],primeold=images['C']['build_id']);pg.KERNEL_KEYS.update(B='primebase',C='primeold')
 rf.remote=board.remote;rt.install()
 study.reboot=rt.reboot;study.snapshot=rt.snapshot;study.pull_clean=rt.pull_clean
 class Slot(rt.Slot):
  def planned(self,image,target):
   names=self.inventory.copy()
   if image!=self.slot:
    del names['./'+self.slot];names['./'+image]=next(v['sha256'] for k,v in pool.items() if pg.CANDIDATES[k]==image)
   names['./tryboot.txt']=hashlib.sha256(pg.tryboot_for(target)).hexdigest();return names
 pool=images|{'prior':old_meta}
 ref=pg.parse_inventory((previous/'boot-a.sha256').read_text())
 phase='等待板锁';fd=os.fdopen(int(os.environ['BOARD_LEASE_FD']),'rb',closefd=False);store('board-lock.json',dict(time=sh.now(),pid=os.getppid(),worker_pid=os.getpid(),inherited=True))
 transport_lost=False;admitted=False;slot=None;status='complete';error=''
 try:
  c.check_listener(bind=True);pg.connect(N/'connect')
  import uidrule
  uidrule.bind_block(1);uidrule.set_expected(ref)
  try:uidrule.observe(N/'admission-initial-uid')
  except uidrule.Retry:pass
  initial,inv=pg.verify_platform(N/'admission',expected_inventory=ref,original=current['platform'])
  if initial['boot_id']!=current['platform']['boot_id']:raise c.RecoveryRequired('no registered reboot between K4c and K5b')
  admitted=True;slot=Slot(inv,pool)
  __import__('temp_check').gate_with_recovery(N/'temperature')
  phase='deployment'
  with rf.no_build(N/'stage-host',writer_priority=True):
   rt.guard(N/'capacity-stage','stage')
   slot.stage(N/'stage')
   # Keep the exact prior candidate available for restoration alongside both new images.
   with pg.readonly_root(N/'stage-restore'):
    p=sh.R/old_meta['path'];assert sh.sha(p)==old_meta['sha256']
    dest=board.remote+'/zImage-kafdo-loo'
    rc,_=c.run(N/'stage-restore','push',c.SDB+['push',p,dest],150);assert rc==0
    c.checked(N/'stage-restore','sha',f'test "$(sha256sum {dest} | cut -d" " -f1)" = {old_meta["sha256"]} && echo SHA_OK','SHA_OK',60)
  for arm in ('B','C'):
   phase='first-'+arm
   d=N/'first'/arm
   for attempt in range(1,3):
    z=d/f'attempt-{attempt}'
    try:
     with rf.no_build(z/'host',writer_priority=True) as live:study.boot(slot,z,arm,f'k4cr47-k5b-first-{arm.lower()}-{attempt}',live,first=True)
     store(f'first/{arm}/accepted.json',dict(arm=arm,at=sh.now(),boot=sh.read(z/'reboot-result.json'),pmu_smoke=sh.read(z/'smoke/result.json'),parity=sh.read(z/'parity-status.json'),summary=sh.read(z/'direct-summary.json')['problems']))
     break
    except __import__('device_gate').Reconnected:
     if attempt==2:raise c.Stop('two pre-timing technical failures at first boot')
     continue
    except uidrule.Retry:continue
    except study.PreTimingHostError as host_error:
     store(str((z/'pre-timing-failure.json').relative_to(N)),dict(time=sh.now(),error=str(host_error)))
     rt.drain();rf.return_plat(z/'technical-return',f'k4cr47-k5b-first-{arm.lower()}-retry-{attempt}')
     if attempt==2:raise
     __import__('temp_check').gate_with_recovery(z/'retry-temperature')
   else:raise c.Stop('repeated PLAT deviation before first boot')
  phase='formal'
  s=inspect.getsource(study.run_blocks).replace("tag = f'k4cr47-b","tag = f'k4cr47-k5b-b").replace("put(block/'block.json',value)","root(work/'block-end-uid',False)\n                put(block/'block.json',value)")
  ctx=vars(study).copy()|dict(ORDERS=order);exec(compile(s,'<K5b paired blocks>','exec'),ctx)
  rows=ctx['run_blocks'](slot);stats={}
  for w in study.KINDS:
   pairs=[]
   for row in rows:
    a,b=(row['by_arm'][j]['benchmarks'][w] for j in ('B','C'));pairs.append(dict(id=row['id'],complete=True,control=a['geomean'],candidate=b['geomean'],control_flag=a['flag'],candidate_flag=b['flag']))
   stats[w]=study.stats.analyze(pairs,10,seed,.01,20000)
  store('analysis.json',stats)
 except BaseException as e:
  import device_gate,serial_guard
  transport_lost=isinstance(e,(device_gate.Lost,serial_guard.SerialMismatch))
  status='STOP';error=repr(e);traceback.print_exc()
 try:
  phase='PLAT verification'
  if transport_lost:raise c.RecoveryRequired(error)
  if not admitted:raise c.RecoveryRequired('PLAT admission was not completed; retain custody')
  if slot and slot.started:
   rt.drain();rf.return_plat(N/'final/returned','k4cr47-k5b-return');slot.reconcile(N/'final/reconcile')
   with rf.no_build(N/'final/host',writer_priority=True):
    slot.select(N/'final/slot','prior','slot-k4cr47-k5b-restore');slot.select(N/'final/base','A','slot-k4cr47-k5b-target')
   rr=N/'final/ordinary';rt.reboot(rr,'plat');rt.snapshot(rr,'plat',c.REMOTE+'/boots/k4cr47-k5b-final')
  pg.verify_platform(N/'handoff',expected_inventory=ref,original=current['platform']);rt.guard(N/'handoff/capacity','handoff');c.root(N/'handoff/uid',False);fd=None;store('phase-handoff.json',dict(time=sh.now(),held_by_supervisor=True))
 except BaseException as ex:status='RECOVERY_REQUIRED';error+='；'+repr(ex);traceback.print_exc()
 store('terminal.json',dict(time=sh.now(),status=status,error=error,lock_held=bool(fd)));report(status,error,not fd);phase='terminal'
 if fd:
  while True:time.sleep(60)
if __name__=='__main__':
 try:main()
 except BaseException as ex:
  if not (N/'terminal.json').exists():
   store('terminal.json',dict(time=sh.now(),status='STOP',error=repr(ex)))
   report('STOP',repr(ex))
  raise
