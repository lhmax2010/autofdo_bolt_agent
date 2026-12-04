"""Fit A3 only after timing has stopped, using complete pre-cutoff cycles."""
from collections import Counter,defaultdict
from datetime import datetime
from itertools import combinations
from math import ceil,exp,expm1,log
from pathlib import Path
from statistics import mean,median
import json
import re

from afdo_wf.layout_inference import JointFit
from afdo_wf.common import require,save,sha256

run=Path.cwd()/'temp/m6-a3-20261204'
ev=run/'evidence'
load=lambda p:json.loads(p.read_text())
param_path=ev/'parameters.json'
parameters=load(param_path) if param_path.exists() else None
contrasts={
    'C1':('steady','A-OF','A-DEF'),
    'C2':('steady','A-OFH','A-DEF'),
    'C3':('tos1','A-OFH','A-OF'),
    'C4':('tos1','A-TLM','A-OF'),
    'C5':('tos1','A-TLM','A-TL'),
    'C6':('steady','A-BPM','A-DEF'),
}

def conclusion(key,lo,hi):
    if key in ('C1','C2'):
        losses=lo>0
        ni=hi<.01
        return '；'.join(x for yes,x in ((losses,'损失存在'),(ni,'1% 非劣成立')) if yes) or '不确定'
    if key=='C6':
        return '1% 非劣成立' if hi<.01 else '不确定'
    if key in ('C4','C5') and hi<-.03:
        return '更快'
    if key in ('C3','C4') and -.03<lo<=hi<.03:
        return '±3% 等价'
    return '不确定'

def verify_blocks():
    result=[]
    paths=sorted((run/'blocks').glob('block-*.json'),key=lambda p:int(p.stem.split('-')[-1]))
    for n,path in enumerate(paths,1):
        b=load(path)
        require(b['block']==n and b['plan']==parameters['blocks'][n-1],'block order/identity differs')
        d=Path(b['receipt_directory']);name=b['receipt_name']
        vp=d/(name+'-verified-pull.json')
        require(sha256(vp)==b['verified_pull_sha256'],'verified-pull receipt differs')
        proof=load(vp)
        require(sha256(d/(name+'.tar'))==proof['archive_sha256'],'A3 tar SHA differs')
        require(all(sha256(d/name/f)==sha for f,sha in proof['members'].items()),'A3 member differs')
        result.append(b)
    return result

def compare(rows,fit,a,b,key):
    candidate=[block[a] for block in rows]
    control=[block[b] for block in rows]
    raw=expm1(mean(log(x['elapsed_ns']/y['elapsed_ns']) for x,y in zip(candidate,control)))
    result=dict(candidate=a,reference=b,descriptive_relative=raw)
    if not fit:
        return dict(**result,verdict='描述性，未做推断')
    item=fit.contrast({a:1,b:-1})
    lo,hi=map(expm1,item['log_ci'])
    fa,fb=(sum(x['telemetry']['classification']!='clean' for x in group) for group in (candidate,control))
    flagged=sum(x['telemetry']['classification']!='clean' or y['telemetry']['classification']!='clean'
                for x,y in zip(candidate,control))
    masked=abs(fa-fb)>=max(2,ceil(len(rows)/10)) or flagged>len(rows)*.2
    return dict(**result,relative=expm1(item['estimate']),ci=[lo,hi],df=item['df'],flags={a:fa,b:fb},
                flagged_blocks=flagged,verdict='不确定，遥测门禁' if masked else conclusion(key,lo,hi) if key else '描述性对比')

def analyze():
    if not parameters:
        return dict(registered=False,complete_blocks=0,complete_cycles=0,used_blocks=0,contrasts={k:{'verdict':'未执行'} for k in contrasts})
    blocks=verify_blocks()
    cutoff=datetime.fromisoformat(parameters['cutoff']).timestamp()
    cycles=defaultdict(list)
    for block in blocks:
        if block['finished']<=cutoff:
            cycles[block['plan']['cycle']].append(block)
    paired=[group for group in cycles.values() if len(group)==parameters['cycle_width']]
    use=[row for group in paired for row in group]
    final_files=sorted(run.glob('board-timing-attempt-*/final-state.json'))
    final=load(final_files[-1]) if final_files else {}
    clean=bool(final) and final['before']==final['after'] and not final['pending'] and not final['errors']
    post_ok=clean and (ev/'post-oracle.json').exists() and load(ev/'post-oracle.json').get('passed',False)
    infer=post_ok and len(paired)>=parameters['min_complete_cycles'] and len(use)>=parameters['min_complete_blocks']
    arts=parameters['arms']
    models={}
    descriptive={}
    residents={}
    for scene in ('tos1','sintel','steady'):
        section=[]
        for block in use:
            data={r['arm']:r for r in block['rounds'] if r['scenario']==scene}
            require(list(data)==block['plan']['order'],'timing scenario differs from sealed order')
            section.append(data)
        fit=JointFit([[(n,x['index'],x['elapsed_ns']/1e9) for n,x in row.items()] for row in section]) if infer else None
        models[scene]=(section,fit)
        descriptive[scene]={a+' / '+b:compare(section,fit,a,b,None) for a,b in combinations(arts,2)} if section else {}
        if scene=='steady':
            pages=defaultdict(lambda:defaultdict(list))
            for block in section:
                for arm,residence in block.items():
                    for match in re.finditer(r'(?m)^(\S+) .*?pages=(\d+) resident=(\d+)', residence['resident'] or ''):
                        pages[arm][match[1]].append(int(match[3]))
            residents={arm:{dso:dict(median=median(vals),min=min(vals),max=max(vals),n=len(vals))
                       for dso,vals in libraries.items()} for arm,libraries in pages.items()}
    main={}
    for key,(scene,a,b) in contrasts.items():
        rows,fit=models[scene]
        main[key]=compare(rows,fit,a,b,key) if a in arts and b in arts and rows else {'verdict':'未执行'}
    return dict(registered=True,complete_blocks=len(blocks),complete_cycles=len(paired),used_blocks=len(use),
                excluded_blocks=len(blocks)-len(use),post_oracle=post_ok,inferential=infer,contrasts=main,descriptive=descriptive,
                parameter_sha256=sha256(param_path),resident_pages=residents,
                blocks=[dict(block=row['block'],cycle=row['plan']['cycle'],finish=row['finished'],
                        verified_pull_sha256=row['verified_pull_sha256']) for row in blocks],
                first_cycle_rate=load(ev/'first-cycle-rate.json') if (ev/'first-cycle-rate.json').exists() else None)

if __name__=='__main__':
    save(ev/'final-analysis.json',analyze())
