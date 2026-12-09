"""Recover a terminated user unit without acquiring a host or board lock here."""
from pathlib import Path
import json,subprocess,sys,time
from datetime import datetime
D=Path(__file__).resolve().parents[1];S=D/'state';C=D.parent/'m6-p-reference-20261203/evidence/controller.py'
unit='board-unit-v2';last=None;streak=0
while not (S/'results-readback.json').exists():
 if not (D/unit/'terminal.json').exists():time.sleep(20);continue
 if (S/'results-readback.json').exists():break
 blocks=len(list((S/'formal').glob('*.json')))
 streak=streak+1 if last==blocks else 1;last=blocks
 if streak>=2 and not (S/'outcome.json').exists():
  (S/'supervisor-stop.json').write_text(json.dumps(dict(reason='two consecutive detached-controller exits',at=datetime.now().astimezone().isoformat()))+'\n')
 if streak>=3:raise RuntimeError('unresolved controller cleanup/publication error')
 unit='recover-'+str(time.time_ns())
 subprocess.run([sys.executable,'-B',str(C),'start',str(D/unit),str(D/'progress.json'),'efl-e4-'+unit,'nice','-n','19','ionice','-c3',sys.executable,'-B',str(D/'code/queue.py')],check=True)
