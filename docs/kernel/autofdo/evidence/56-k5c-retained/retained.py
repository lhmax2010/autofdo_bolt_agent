"""Run board operations under the already parked K5c lease custodian."""
from pathlib import Path
import os,subprocess,json
from lease_check import verify
from custody import lock_users
ROOT=Path(__file__).resolve().parent
ORIGINAL=ROOT.parent/'k5c-dec10'
UNIT='kernel-k5c-training.service'
PID=613551
def attest():
    verify(ORIGINAL,PID,lock_users())
    proc=Path('/proc')/str(PID)
    assert (proc/'cmdline').read_bytes().rstrip(b'\0').split(b'\0')[-2:]==[os.fsencode(ORIGINAL/'board_phase.py'),b'training']
    assert (proc/'cgroup').read_text().rstrip().endswith('/'+UNIT)
    return dict(holder=PID,unit=UNIT,start_ticks=(proc/'stat').read_text().rsplit(')',1)[1].split()[19],lease_file=str(ORIGINAL/'training-control/lease.json'))
def release():
    attest()
    assert int(subprocess.check_output(['systemctl','--user','show',UNIT,'-p','MainPID','--value']))==PID
    subprocess.run(['systemctl','--user','stop',UNIT],check=True,timeout=120)
    assert all(f'WRITE {PID} ' not in line for line in lock_users())
