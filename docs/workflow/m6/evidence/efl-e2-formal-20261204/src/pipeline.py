from results import *
import fcntl,traceback
CTRL=W/'temp/m6-p-reference-20261203/evidence/controller.py'
class StageFailure(Exception):pass
def cutoff():
 if time.time()>=CUT:raise StageFailure('达到 06:00 PST 计时截止。')
def watch(path,term):
 while not path.exists():
  cutoff();disk()
  if term.exists():
   status=load(term);log=(term.parent/'output.log').read_text(errors='replace').splitlines();detail=' / '.join(x.strip() for x in log if x.startswith(('Stop:', 'ValueError:', 'AssertionError:', 'RuntimeError:', 'FileNotFoundError:', 'boardio.Stop:', 'Traceback ')))[-650:];raise StageFailure('准备阶段停止。'+str(term.relative_to(D))+' '+detail+' '+str(status))
  time.sleep(5)
def board_lock():
 lock=(W/'temp/board-rpi4.lock').open('r')
 while True:
  cutoff()
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);return lock
  except BlockingIOError:time.sleep(3)
def frozen_sources():
 src=EV/'src';src.mkdir(exist_ok=True)
 for f in sorted((D/'code').glob('*')):
  if f.is_file() and f.suffix in ('.py','.c'):shutil.copyfile(f,src/f.name)
def copy_health():
 dest=EV/'controllers';dest.mkdir(exist_ok=True)
 for sub in [*sorted((D/'host').glob('*unit*')),*sorted((D/'board').glob('*unit*')),*sorted((D/'state').glob('cycle-unit*'))]:
  for name in ('launch.json','terminal.json'):
   f=sub/name
   out=dest/(sub.name+'-'+name)
   if f.exists() and not out.exists():shutil.copyfile(f,out)
 for basename in ('board-stop','pipeline-stop'):
  f=D/'state'/(basename+'.json')
  if f.exists() and not (EV/f.name).exists():shutil.copyfile(f,EV/f.name)
def verify_prefix():
 for number,path in enumerate(sorted((D/'state/blocks').glob('*.json')),1):
  row=load(path)
  if row['block']!=number or path.stem!=f'{number:02}' or sha(row['raw'])!=row['sha256']:raise StageFailure('已完成区块的编号或摘要复核失败。')
  for r in load(row['raw']):
   f=Path(row['raw']).parent/'rounds'/r['tag']/'receipts.tar.gz'
   if sha(f)!=r['archive']['archive_sha256']:raise StageFailure('已完成轮次的收据归档摘要复核失败。')
def cycle_job(cycle,attempt):
 unit=D/'state'/f'cycle-unit-{cycle}-{attempt}'
 if not unit.exists():
  subprocess.run([sys.executable,CTRL,'start',unit,D/'state/progress.json',f'efl-e2-cycle-{cycle}-{attempt}','/usr/bin/nice','-n','19','/usr/bin/ionice','-c3',sys.executable,'-Bu',D/'code/cycle_locked.py',str(cycle),str(attempt)],check=True)
 assert load(unit/'launch.json')['method']=='systemd-user'
 while not (unit/'terminal.json').exists():time.sleep(3)
 t=load(unit/'terminal.json')
 return t.get('exit_code',-1)
def run():
 watch(D/'state/prep-passed.json',D/'board/prep-unit2/terminal.json')
 watch(D/'state/host-reference-pass.json',D/'host/reference-unit2/terminal.json')
 if not (D/'state/host-arms-pass.json').exists():
  subprocess.run([sys.executable,'-Bu',D/'code/arms.py'],check=True)
 cutoff()
 if not (EV/'board-gates.json').exists():
  with board_lock() as lk:
   subprocess.run([sys.executable,'-Bu',D/'code/run_board.py','gate'],env=dict(os.environ,E2_BOARD_FD=str(lk.fileno())),pass_fds=(lk.fileno(),),check=True)
 if not (D/'state/registered.json').exists():
  cutoff();register();frozen_sources()
  publish('Register EFL E2 after eight-scene four-arm admission')
  rec=next(load(x) for x in D.glob('readback-*.json') if 'docs/workflow/m6/35_efl_e2_registration.md' in load(x)['files'])
  write(D/'state/registered.json',rec)
 sched=load(EV/'schedule.json');ncycles=sched['N']//4;consecutive=0
 for cycle in range(1,ncycles+1):
  attempt=1
  while True:
   cutoff()
   verify_prefix()
   if (D/'state/blocks'/f'{cycle*4:02}.json').exists():break
   result=cycle_job(cycle,attempt)
   if result==0:
    assert (D/'state/blocks'/f'{cycle*4:02}.json').exists()
    consecutive=0;break
   if result==42:raise StageFailure('达到 06:00 PST 计时截止。')
   if (D/'state/board-stop.json').exists():raise StageFailure('板上核验停止。'+load(D/'state/board-stop.json')['detail'])
   consecutive+=1
   if consecutive>=2:raise StageFailure('连续两次控制器异常退出，终态回执已保留。')
   attempt+=1
 return '预登记的完整区块已全部完成。'
def publish_outcome(reason):
 with (D/'state/final-publication.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  if (D/'state/reported.json').exists():return
  copy_health();report(reason)
  key='docs/workflow/m6/36_efl_e2_results.md'
  records=[load(f) for f in D.glob('readback-*.json') if load(f)['files'].get(key)==sha(D/'publication/36_efl_e2_results.md')]
  if not records:
   publish('Report EFL E2 outcome and verified completion receipts')
   records=[load(f) for f in D.glob('readback-*.json') if load(f)['files'].get(key)==sha(D/'publication/36_efl_e2_results.md')]
  if len(records)!=1:raise RuntimeError('result readback missing or ambiguous')
  write(D/'state/reported.json',dict(at=now(),reason=reason,commit=records[0]['commit']))
if __name__=='__main__':
 try:reason=run()
 except Exception as e:
  if isinstance(e,subprocess.CalledProcessError) and not (D/'state/host-gate-stop.json').exists() and not (D/'state/board-stop.json').exists():
   write(D/'state/technical-exit.json',dict(time=now(),reason=str(e),stage=load(D/'state/progress.json'),traceback=traceback.format_exc()))
   raise
  tb=traceback.format_exc();write(D/'state/pipeline-stop.json',dict(time=now(),stage=load(D/'state/progress.json'),reason=str(e),traceback=tb))
  reason='实验停止。'+str(e)
  if (D/'state/host-gate-stop.json').exists():reason+=' '+load(D/'state/host-gate-stop.json')['reason']
  if (D/'state/board-stop.json').exists():reason+=' '+load(D/'state/board-stop.json')['detail']
 publish_outcome(reason)
