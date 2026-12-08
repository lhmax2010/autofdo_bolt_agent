"""Recover an interrupted outer systemd worker. All device I/O stays under its exclusive lock."""
from config import *
import fcntl,time,subprocess
def tidy_orphans():
    from boardio import Board,check_listener,q
    check_listener(bind=True)
    b=Board.__new__(Board);boot=b.identity()
    opening=load(D/'state/open.json') if (D/'state/open.json').exists() else {}
    if opening and boot!=opening['boot']:raise RuntimeError('boot changed during controller recovery')
    for own in sorted((D/'board').glob('*/ownership.json')):
        term=own.parent/'terminal-board.json'
        if term.exists() and load(term)['removed']:continue
        rec=load(own);b.path=rec['path'];b.ino=rec['owner_dev_inode'];b.opening=rec['opening'];b.boot=boot;b.local=own.parent
        b.check_directory();b.close()
def main():
    # The normal reporter handles all declared gate failures and completion.
    unit='board-unit';counter=0;last=None
    while not (D/'state/lease-ended.json').exists():
        receipt=D/unit/'terminal.json'
        if not receipt.exists():time.sleep(15);continue
        completed=len(list((D/'state/formal').glob('*.json')))
        counter=1 if completed!=last else counter+1;last=completed
        progress('recovering detached board controller',consecutive=counter)
        with (T/'board-rpi4.lock').open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if (D/'state/open.json').exists():
                time.sleep(65);tidy_orphans()
            if counter>=2 or time.time()+180>=CUT:
                write(D/'state/outcome.json',dict(stage='stopped',detail='controller recovery limit or time cutoff',at=now()))
        if (D/'state/outcome.json').exists():
            write(D/'state/lease-ended.json',dict(at=now(),pid=os.getpid()));break
        unit='board-recover-'+str(time.time_ns())
        subprocess.run([sys.executable,'-B',T/'m6-p-reference-20261203/evidence/controller.py','start',D/unit,D/'board-progress.json','efl-e3-night-'+unit,'nice','-n','19','env','NIGHT_WORK='+str(D),sys.executable,'-B',D/'boardcode/outer.py'],check=True)
if __name__=='__main__':main()
