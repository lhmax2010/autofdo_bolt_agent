"""Validate a K5c controller's actual board flock against its stage receipt."""
from pathlib import Path
import json,os

def verify(root, pid, lock_rows):
    stages = ('training-control','formal-control')
    stages = [s for s in stages if (root/s/'lease.json').is_file()
              and not (root/s/'release.json').exists()]
    grants = [line.split() for line in lock_rows if '->' not in line]
    actual = [r for r in grants if len(r)>=8 and r[1:4]==['FLOCK','ADVISORY','WRITE']
              and r[4]==str(pid)]
    if len(stages)!=1 or len(actual)!=1 or len(grants)!=1:
        raise RuntimeError('K5c exclusive board lease and open stage do not agree')
    if json.loads((root/stages[0]/'lease.json').read_bytes())['pid']!=pid:
        raise RuntimeError('K5c stage receipt PID differs from board lock owner')
