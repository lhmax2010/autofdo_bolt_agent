from boardio import *
from prepare_board import cache_sync
from design import register,publish
import traceback
class Deadline(Exception):pass
def platform(b):
 values=b.rpc('cat /sys/block/mmcblk0/queue/read_ahead_kb; cat /sys/devices/system/cpu/cpu3/cpufreq/scaling_governor; if test -r /sys/kernel/debug/fault_around_bytes; then cat /sys/kernel/debug/fault_around_bytes; fi').splitlines()
 if values[:2]!=['128','schedutil'] or (len(values)>2 and values[2]!='4096'):raise Stop('EFL PLAT platform gate '+str(values))
 if (EV/'scenes.json').exists():
  required=load(EV/'scenes.json')['system_sha256']
  current=b.rpc('sha256sum -- '+' '.join(q(s[66:]) for s in required)).splitlines() if required else []
  if current!=required:raise Stop('system module SHA changed at block boundary')
 return values
def full_setup(b,idx):
 order=ARMS if idx==1 else list(reversed(ARMS))
 for a in order:b.deploy(a,a)
 b.helper('sync-private',E1/'efl/frame/sync-private')
 for a in order:cache_sync(b,a)
 b.helper('steady',D/'host/steady')
 return {a:b.rpc('cd '+q(b.path+'/'+a)+' && stat -c "%d:%i" lib/libevas.so.1.25.1').strip() for a in order}
def check(b,r,sc):
 if not r['ok']:return False
 if r['mode']=='steady':return r['oracle']==load(EV/'aa.json')['steady_pixel_oracle']
 return r['system_efl']==sc['system_efl'][r['scene']]
def gate():
 b=Board('gate');sc=load(EV/'scenes.json');info={}
 try:
  plat=platform(b);ident=full_setup(b,1)
  for a in ARMS:
   values={}
   for i,(case,window) in enumerate(sc['selected'].items()):
    progress('four-arm window and module gate',round=a+' '+case)
    r=b.round(f'gate-{a}-{i}',a,case,window,cold=True,settings=sc['settings'])
    if not check(b,r,sc):raise Stop('four-arm cold frame/module gate '+r['tag'])
    values[case]=dict(archive=r['archive']['archive_sha256'],system=r['system_efl'],private=r['private_efl'])
   r=b.round('gate-steady-'+a,a,'steady','',mode='steady',cold=True,settings=sc['settings'])
   if not check(b,r,sc):raise Stop('steady pixel gate '+a)
   info[a]=values
  hashes=b.rpc('sha256sum -- '+' '.join(q(line[66:]) for line in sc['system_sha256'])).splitlines() if sc['system_sha256'] else []
  if hashes!=sc['system_sha256']:raise Stop('fallback system module SHA changed')
  for case in sc['selected']:
   if len({tuple(info[a][case]['private']) for a in ARMS})!=1:raise Stop('different private providers '+case)
  write(EV/'board-gates.json',dict(time=now(),platform=plat,arms=info,install_id=ident,boot=b.boot))
 finally:b.close()
def run_cycle(cycle,attempt):
 sc=load(EV/'scenes.json');sched=load(EV/'schedule.json');cycle_rows=[r for r in sched['blocks'] if r['cycle']==cycle]
 b=Board(f'c{cycle}-a{attempt}')
 try:
  ids=full_setup(b,cycle_rows[0]['placement']);plat=platform(b)
  write(b.local/'session.json',dict(boot=b.boot,placement=cycle_rows[0]['placement'],install_ids=ids,session=cycle_rows[0]['session'],platform=plat))
  for spec in cycle_rows:
   block=spec['block'];receipt=D/'state/blocks'/f'{block:02}.json'
   if receipt.exists():
    verified=load(receipt);assert sha(verified['raw'])==verified['sha256'];continue
   if time.time()>=CUT:raise Deadline()
   if b.identity()!=b.boot:raise Stop('boot changed at block boundary')
   platform(b);rows=[]
   for pos,a in enumerate(spec['arms']):
    for j,case in enumerate([*spec['scenes'],'steady']):
     for retry in range(2):
      if time.time()>=CUT:raise Deadline()
      tag=f'f-{block}-{pos}-{j}-{retry}'
      progress('formal collection',block=block,round=tag)
      steady=case=='steady'
      r=b.round(tag,a,case,sc['selected'].get(case,''),mode='steady' if steady else 'frame',cold=True,settings=sc['settings'])
      passed=check(b,r,sc)
      if passed and not steady:passed=r['private_efl']==load(EV/'board-gates.json')['arms'][a][case]['private']
      if passed:break
      b.event(technical_failure=tag,status=r['app_status'])
     else:raise Stop('two failed technical checks '+tag)
     r.update(position=pos,retry=retry);rows.append(r)
   for r in rows:
    dest=b.local/'rounds'/r['tag']/'receipts.tar.gz'
    if sha(dest)!=r['archive']['archive_sha256']:raise Stop('round archive digest '+r['tag'])
   sealed=time.time()
   raw=b.local/f'block-{block:02}.json';write(raw,rows)
   if sealed>CUT:raise Deadline()
   write(receipt,dict(block=block,cycle=cycle,completed=sealed,raw=str(raw),sha256=sha(raw)))
 finally:b.close()
if __name__=='__main__':
 try:
  if sys.argv[1]=='gate':gate()
  else:run_cycle(int(sys.argv[2]),int(sys.argv[3]))
 except Deadline:sys.exit(42)
 except Stop as e:
  write(D/'state/board-stop.json',dict(time=now(),detail=str(e)));raise
