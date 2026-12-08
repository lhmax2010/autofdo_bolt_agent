from config import *
import fcntl,time,subprocess,traceback
k=T/'kernel-afdo-k0/k4c-dec08-pending'
def terminal(stage,err=None):
    write(D/'state/outcome.json',dict(stage=stage,detail=err,at=now()))
def run():
    progress('waiting for K4c handoff')
    while not ((k/'release.json').is_file() and (k/'handoff-platform/passed.json').is_file()):
        if __import__('time').time()>=CUT:raise TimeoutError('no K4c handoff by cutoff')
        time.sleep(10)
    with (T/'board-rpi4.lock').open('rb') as fd:
        while True:
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);break
            except BlockingIOError:
                if time.time()>=CUT:raise TimeoutError('board lock cutoff')
                time.sleep(6)
        os.environ['E2_BOARD_FD']=str(fd.fileno())
        from boardio import Board,check_listener,SDB
        b=Board.__new__(Board);check_listener(bind=True)
        boot=b.identity();space=b.space(False)
        if (D/'state/open.json').exists():
            if load(D/'state/open.json')['boot']!=boot:raise RuntimeError('boot changed before resume')
        else:write(D/'state/open.json',dict(boot=boot,capacity=space,at=now()))
        b.space()
        progress('PLAT verified; awaiting host decision',boot=boot)
        while not (D/'state/board-ready.json').exists():
            if time.time()>=CUT:raise TimeoutError('cutoff during host preparation')
            time.sleep(5)
        for mode in ('qual','aa','register','formal'):
            failures=0
            while True:
                r=subprocess.run([sys.executable,'-B',D/'boardcode/stage.py',mode],pass_fds=(fd.fileno(),))
                if not r.returncode:break
                if (D/'state/check-stop.json').exists():raise RuntimeError(load(D/'state/check-stop.json')['error'])
                failures+=1
                if failures>=2:raise RuntimeError('two consecutive controller exceptions: '+mode)
        terminal('complete')
try:
    run()
except Exception as ex:
    terminal('stopped',str(ex));traceback.print_exc()
finally:
    write(D/'state/lease-ended.json',dict(at=now(),pid=os.getpid()))
