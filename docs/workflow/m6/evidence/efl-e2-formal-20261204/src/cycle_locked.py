from pipeline import board_lock
from boardio import *
with board_lock() as lk:
 if int(sys.argv[2])>1:
  subprocess.run([sys.executable,'-Bu',D/'code/recover_cycle.py',f'c{sys.argv[1]}-a{int(sys.argv[2])-1}'],env=dict(os.environ,E2_BOARD_FD=str(lk.fileno())),pass_fds=(lk.fileno(),),check=True)
 cmd=[sys.executable,'-Bu',D/'code/run_board.py','cycle',*sys.argv[1:]]
 p=subprocess.run(cmd,env=dict(os.environ,E2_BOARD_FD=str(lk.fileno())),pass_fds=(lk.fileno(),))
 sys.exit(p.returncode if p.returncode>=0 else 128-p.returncode)
