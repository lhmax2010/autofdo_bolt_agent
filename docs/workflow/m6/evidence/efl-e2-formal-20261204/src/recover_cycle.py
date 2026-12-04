"""Reconcile an interrupted private install under the same board lock."""
from boardio import *
def cleanup(label):
 local=D/'board'/label;own=local/'ownership.json'
 if not own.is_file():return
 previous=local/'terminal-board.json'
 if previous.exists() and load(previous)['removed']:return
 b=Board(label,resume=True)
 if load(own)['boot']!=b.boot:raise Stop('unexpected boot during interrupted cycle cleanup')
 # A board-side watchdog closes the process after 25+2 s. Wait for any such
 # preexisting process before reading or pruning its private receipts.
 wait=time.monotonic()+45
 probe='for a in /proc/[0-9]*/cwd; do x=$(readlink "$a" 2>/dev/null) || continue; case "$x" in '+q(b.path)+'/*) echo "$a";; esac; done; true'
 while b.rpc(probe).strip():
  if time.monotonic()>wait:raise Stop('interrupted private process still active')
  time.sleep(2)
 found=b.rpc('cd '+q(b.path)+" && find . -mindepth 1 -maxdepth 1 -type d -name 'r-*' -print").splitlines()
 for name in found:
  if not re.fullmatch(r'\./r-[A-Za-z0-9-]+',name):raise Stop('unknown interrupted round name')
  folder=b.path+'/'+name[2:];logs=folder+'/logs'
  files=b.rpc('test ! -d '+q(logs)+' || find '+q(logs)+' -mindepth 1 -maxdepth 1 -type f -print').splitlines()
  if files:
   out=local/'interrupted'/name[2:];out.mkdir(parents=True,exist_ok=True)
   verified=b.archive(logs,out)
   write(out/'receipt.json',verified)
  b.rpc('test ! -L '+q(folder)+' && test "$(stat -c %u '+q(folder)+')" = 5001 && find '+q(folder)+' -xdev -depth -delete')
 b.close()
if __name__=='__main__':cleanup(sys.argv[1])
