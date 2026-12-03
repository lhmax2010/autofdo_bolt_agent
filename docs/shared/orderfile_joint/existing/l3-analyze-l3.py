"""Analyze accepted L3 trials with the registered joint and paired t models."""
from collections import Counter, defaultdict
from math import ceil, expm1, log
from pathlib import Path
from statistics import median
import sys

from afdo_wf.common import json_load, require, save, sha256
from afdo_wf.layout_inference import JointFit, position_diagnostics
from afdo_wf.stats import verdict

DESCRIPTIVE = {
    'A': [('NOCG','DEF'),('TL','TL-NOCG'),('TL-NOCG','BP'),('OF-X','TL'),('OF','OF-X'),
          ('OF','TL'),('OF','BP'),('FT','DEF')],
    'P1': [('TL','DEF'),('BP','DEF')],
}


def inference(run, family):
    job=json_load(run/'job.json')
    seal=job['parameters']
    require(sha256(seal['path'])==seal['sha256'],'L3 parameter file SHA changed')
    plan=json_load(seal['path'])['williams']['families'][family]
    blocks=[]
    for layer in plan['strata']:
        for sequence in layer['sequences']:
            index=len(blocks)+1
            path=run/'board-measure'/f'measure-{family}/block-{index:03}/result.json'
            block=json_load(path)
            require((block['order'],block['block'],block['session'],block['stratum']) ==
                    (sequence,index,layer['session'],layer['installation_assignment']),
                    'L3 completed order differs from seal')
            blocks.append(block)
    require(len(blocks)==plan['n'],'L3 incomplete block count')
    details={}
    for scene in ('tos1','tos60','sintel'):
        by_block=[]
        for block in blocks:
            rows=[row for row in block['rounds'] if row['scenario']==scene]
            require(len(rows)==len(block['order']) and [row['arm'] for row in rows]==block['order'],
                    'L3 within-block response differs from order')
            require(all(row['fault_around_bytes']==4096 and row['read_ahead_kb']==128 for row in rows),
                    'L3 platform differs during timing')
            by_block.append({row['arm']:row for row in rows})
        joint=JointFit([[(arm,row['order_index'],row['elapsed_ns']/1e9) for arm,row in rows.items()]
                       for rows in by_block])
        comparisons=list(DESCRIPTIVE[family])
        comparisons.extend((arm.split('-',1)[1],'DEF') for arm in plan['arm_by_number']
                           if arm!=family+'-DEF' and (arm.split('-',1)[1],'DEF') not in comparisons)
        contrasts={}
        for a,b in comparisons:
            a,b=family+'-'+a,family+'-'+b
            flags=Counter()
            freq=defaultdict(list)
            marked_blocks=0
            paired=[]
            for block,rows in zip(blocks,by_block,strict=True):
                candidate,reference=rows[a],rows[b]
                flagged=[]
                for item in (candidate,reference):
                    marked=item['telemetry']['classification']!='clean'
                    flags[item['arm']]+=marked
                    flagged.append(marked)
                    freq[item['arm']].append(item['counters']['cycles']/item['counters']['task-clock']/1000)
                marked_blocks+=any(flagged)
                paired.append(((block['session'],block['stratum']),candidate['order_index']-reference['order_index'],
                                log(candidate['elapsed_ns']/reference['elapsed_ns'])))
            adjusted=joint.contrast({a:1,b:-1})
            adjusted['relative_ci']=list(map(expm1,adjusted['log_ci']))
            adjusted['relative']=expm1(adjusted['estimate'])
            old=position_diagnostics(paired)['adjusted']
            old['relative_ci']=list(map(expm1,old['log_ci']))
            old['relative']=expm1(old['estimate'])
            imbalance=abs(flags[a]-flags[b])>=max(2,ceil(len(blocks)/10))
            masked=imbalance or marked_blocks>len(blocks)*0.2
            freqs={arm:median(vals) for arm,vals in freq.items()}
            contrasts[a+' / '+b]=dict(candidate=a,reference=b,joint=adjusted,paired=old,
                verdict='inconclusive' if masked else verdict(adjusted['relative_ci'],.03),
                heldout_noninferior=not masked and adjusted['relative_ci'][1]<.03,
                flag_counts=flags,flagged_blocks=marked_blocks,imbalance=imbalance,
                effective_frequency_mhz=freqs,frequency_confounding=abs(freqs[a]/freqs[b]-1)>.005)
        details[scene]=dict(positions=joint.positions,contrasts=contrasts)
    return dict(n=len(blocks),technical_retries=sum(row['try_index']>1 for row in blocks),scenarios=details)


def execute(run):
    job=json_load(run/'job.json')
    families={name:inference(run,name) for name in job['families']}
    c4='A-OF / A-DEF'
    a=families['A']['scenarios']
    startup=a['tos1']['contrasts'][c4]
    heldout=a['sintel']['contrasts'][c4]
    steady_path=run/'steady/result.json'
    steady=json_load(steady_path) if steady_path.is_file() else None
    c4_result=dict(startup=startup,heldout=heldout,steady=steady,
                   verdict='pending steady-state noninferiority' if steady is None else
                   'passed' if startup['verdict']=='faster' and heldout['heldout_noninferior'] and steady['noninferior'] else
                   'not established')
    selected={'A': ['A-OF'] if c4_result['verdict']=='passed' else []}
    p1=families['P1']['scenarios']
    possible=[name for name,row in p1['tos1']['contrasts'].items()
              if row['verdict']=='faster' and p1['sintel']['contrasts'][name]['heldout_noninferior']]
    selected['P1']=[min(possible,key=lambda name:p1['tos1']['contrasts'][name]['joint']['relative']).split(' / ')[0]] if possible else []
    result=dict(families=families,c4=c4_result,c5='not run',c6='not run',F_diagnostic_arms=selected,
                bca='failed calibration (59/1000); never used to decide',confidence=1-.05/6,
                page_model='failed as predictor; excluded')
    save(run/'formal-analysis.json',result)


if __name__=='__main__':
    execute(Path(sys.argv[1]))
