from config import *
import fcntl,subprocess,sys,time
progress('waiting for K4c and board lock')
with (W/'temp/board-rpi4.lock').open('r') as lock:
 while True:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
  except BlockingIOError:
   if time.time()>=CUT:raise TimeoutError('board lock unavailable through formal cutoff')
   time.sleep(2)
 progress('exclusive board lock acquired')
 while not (D/'state/prep-ready.json').exists():
  if time.time()>=CUT:raise TimeoutError('preparation incomplete at cutoff')
  time.sleep(2)
 path=D/'code/prepare_board.py'
 assert sha(path)==load(D/'state/prep-ready.json')['sha256']
 env=dict(os.environ,E2_BOARD_FD=str(lock.fileno()))
 subprocess.run([sys.executable,'-Bu',str(path)],pass_fds=(lock.fileno(),),env=env,check=True)
