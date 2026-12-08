"""Plan 16/32 blocks from verified A/A pairs. Input contains log(B/A) for each endpoint."""
import argparse
import json
import math
import os
import statistics
import sys
from pathlib import Path

root=Path(os.environ['E3_WORK']).resolve()
sys.path.insert(0,str(root.parent/'efl-e2-20261204/model'))
from afdo_wf.layout_inference import critical, launch_power

def design(pairs):
    if len(pairs)<8 or len(pairs)%4:
        raise ValueError('A/A requires at least two complete four-block cycles')
    if [r['block'] for r in pairs]!=list(range(1,len(pairs)+1)):
        raise ValueError('A/A blocks must be complete, distinct and contiguous')
    endpoints=('train','hold','cycles','instructions')
    sd={}
    for key in endpoints:
        values=[r[key] for r in pairs]
        if not all(math.isfinite(v) for v in values):
            raise ValueError('nonfinite A/A log ratio '+key)
        sd[key]=statistics.stdev(values)
    grid={}
    chosen=None
    for n in (16,32):
        power={k:launch_power(n,4,sd[k],.05/4) for k in ('train','hold')}
        half={k:100*math.expm1(critical(n-1,.05/8)*sd[k]/math.sqrt(n)) for k in ('cycles','instructions')}
        ok=all(min(p['equivalence'],p['superiority'])>=.8 for p in power.values()) and max(half.values())<=1
        grid[n]=dict(startup_power=power,steady_half_percent=half,meets_target=ok)
        if ok and chosen is None:chosen=n
    return dict(N=chosen or 32,target_met=chosen is not None,paired_log_variance={k:v*v for k,v in sd.items()},grid=grid)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('verified_pairs',type=Path)
    p=parser.parse_args()
    print(json.dumps(design(json.loads(p.verified_pairs.read_text())),indent=2))
