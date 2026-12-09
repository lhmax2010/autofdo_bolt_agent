"""Wake on local SDB executable opens during timing, supplementing the periodic transport checks."""
import ctypes,os,select,threading,shutil,time
from pathlib import Path
from contextlib import contextmanager
@contextmanager
def watch(inspect):
    # Linux IN_OPEN wakes before the short-lived client has completed its request.
    lib=ctypes.CDLL(None,use_errno=True)
    fd=lib.inotify_init1(os.O_CLOEXEC|os.O_NONBLOCK)
    if fd<0:raise OSError(ctypes.get_errno(),'inotify_init1')
    try:
        path=os.fsencode(str(Path(shutil.which('sdb')).resolve()))
        if lib.inotify_add_watch(fd,path,0x20)<0:raise OSError(ctypes.get_errno(),'watch SDB executable')
        done=threading.Event();errors=[]
        def worker():
            try:
                while not done.is_set():
                    if select.select([fd],[],[],0.2)[0]:
                        os.read(fd,65536)
                        for delay in (0,.008,.025):
                            if done.wait(delay):break
                            inspect()
            except Exception as exc:errors.append(exc)
        th=threading.Thread(target=worker,daemon=True);th.start()
        try:yield
        finally:
            done.set();th.join()
            if errors:raise RuntimeError('SDB observation failed') from errors[0]
    finally:os.close(fd)
