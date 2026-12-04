"""Seal A3 arms, complete balanced cycles and timing gates before any measurement."""
from collections import Counter
from hashlib import file_digest
from pathlib import Path
from random import Random
import json
import sys

root=Path.cwd()
a=root/'temp/m6-a3-20261204'
ev=a/'evidence'
load=lambda p:json.loads(p.read_text())
read_dir=a/'board-preflight'
gates=load(ev/'board-gates.json')
assert load(read_dir/'final-state.json')['errors']==[]
assert load(read_dir/'final-state.json')['pending']==[]
source_commit=sys.argv[1]
arms=gates['arms']
rng=Random(20261204)
labels=arms.copy()
rng.shuffle(labels)
width=len(labels)
first=[0]+[(i+1)//2 if i%2 else width-i//2 for i in range(1,width)]
rows=[[labels[(value+i)%width] for value in first] for i in range(width)]
if width%2:
    rows += [list(reversed(row)) for row in rows.copy()]
cycle_width=len(rows)
assert all(Counter(row[position] for row in rows)==Counter({a:cycle_width//width for a in labels})
           for position in range(width))
assert Counter((a,b) for row in rows for a,b in zip(row,row[1:])) == Counter({(a,b):cycle_width//width for a in labels for b in labels if a!=b})
strata=[('one','ab'),('one','ba'),('two','ab'),('two','ba')]
plans=[]
for cycle in range(1,201):
    session,assignment=strata[(cycle-1)%4]
    order=rows.copy()
    rng.shuffle(order)
    plans+= [dict(cycle=cycle,session=session,assignment=assignment,order=row) for row in order]

def sha(path):
    with path.open('rb') as fp:return file_digest(fp,'sha256').hexdigest()
host=load(ev/'host-gates.json')
map_gates=load(ev/'startup-prefix-map-audit.json')
for tag in ('TLM','BPM'):
    if 'A-'+tag in arms:
        assert all(item[tag]['pass'] for item in map_gates.values())
result=dict(schema='m6-a3-v1',arms=arms,arm_numbering=labels,rejected=gates['rejected'],cycle_width=cycle_width,
            strata=strata,seed=20261204,blocks=plans,confidence=1-.05/6,
            min_complete_cycles=2,min_complete_blocks=12,cutoff='2026-12-04T03:00:00-08:00',
            report_due='2026-12-04T04:00:00-08:00',
            outcomes=dict(tos1='primary cold ToS 720p first decoded frame',
              sintel='secondary cold held-out Sintel stream copy 60 packets',steady='primary M1 ToS full decode'),
            pmu='not enabled; only previously available opens were verified, no inherited counter wrapper qualified',
            governor='schedutil',fault_around_bytes=4096,read_ahead_kb=128,
            code_sha256={p.name:sha(p) for p in sorted((a/'code').iterdir()) if p.suffix in ('.py','.sh')},
            source_commit=source_commit,conversion_source_sha256=sha(a/'code/a3_temporal.py'),
            host_gates_sha256=sha(ev/'host-gates.json'),board_gates_sha256=sha(ev/'board-gates.json'),
            board_preflight_final_state_sha256=sha(read_dir/'final-state.json'),
            source_trace_sha256=sha(root/'temp/m6-p1-verification-report-20261202/docs/shared/orderfile_joint/entry/C_A.jsonl'),
            profile_and_arms=host)
(ev/'parameters.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
