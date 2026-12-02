"""Stratified adjustment and t-only decisions for the sealed U-family comparisons."""
from collections import Counter, defaultdict
from math import expm1, log, sqrt, ceil
from pathlib import Path
import json, statistics, sys
from afdo_wf.common import require, save, json_load
from afdo_wf.stats import ibeta, verdict

work=Path(sys.argv[1])
measure=work/'measure'
blocks=[json_load(p) for p in sorted(measure.glob('block-*/result.json'))]
require([row['block'] for row in blocks]==list(range(1,57)), 'sealed 56-block plan incomplete')
scenes=('tos1','tos60','sintel')
arms=set(blocks[0]['order'])
require(len(arms)==7,'sealed seven-arm family incomplete')
alpha=0.05/6

def critical(df):
    lo,hi=0.,100.
    for _ in range(64):
        mid=(lo+hi)/2
        p=1-.5*ibeta(df/2,.5,df/(df+mid*mid))
        if p<1-alpha/2: lo=mid
        else: hi=mid
    return (lo+hi)/2

def fit(data):
    grouped=defaultdict(list)
    keys=[]
    for key,x,y in data:
        grouped[key].append((x,y))
        keys.append(key)
    model={}
    xx=xy=0.
    for key,rows in grouped.items():
        xbar=statistics.mean(x for x,y in rows)
        ybar=statistics.mean(y for x,y in rows)
        model[key]=xbar,ybar
        xx+=sum((x-xbar)**2 for x,y in rows)
        xy+=sum((x-xbar)*(y-ybar) for x,y in rows)
    require(len(grouped)==4 and xx>0,'position-adjusted strata incomplete')
    slope=xy/xx
    df=len(data)-len(grouped)-1
    scale=1/len(grouped)
    average_x=statistics.mean(row[0] for row in model.values())
    intercept=statistics.mean(y-slope*x for x,y in model.values())
    deviations={}
    weights={}
    for index,(key,x,y) in enumerate(data):
        xbar,ybar=model[key]
        deviations[index]=y-ybar-slope*(x-xbar)
        weights[index]=scale/len(grouped[key])-average_x*(x-xbar)/xx
    sigma2=sum(value**2 for value in deviations.values())/df
    se=sqrt(sigma2*sum(weight**2 for weight in weights.values()))
    half=critical(df)*se
    return dict(estimate=intercept,se=se,df=df,t_ci=[intercept-half,intercept+half],slope=slope,
                weighted_residuals=[weights[i]*deviations[i] for i in range(len(data))])

def entry(row,scene):
    values={x['arm']:x for x in row['rounds'] if x['scenario']==scene}
    require(set(values)==arms,'block transposition differs from the sealed arm set')
    require(len(row['rounds'])==3*len(arms),'duplicated or missing saved round')
    return values

def compare(scene,candidate,reference):
    data=[]
    flags={candidate:0,reference:0}
    marked_blocks=0
    raw_freq=defaultdict(list)
    for row in blocks:
        observed=entry(row,scene)
        a,b=observed[candidate],observed[reference]
        n=[]
        for v in (a,b):
            flagged=v['telemetry']['classification']!='clean'
            flags[v['arm']]+=flagged
            n.append(flagged)
            counters=v['counters']
            raw_freq[v['arm']].append(counters['cycles']/counters['task-clock']/1000)
        marked_blocks+=any(n)
        data.append(((row['session'],row['stratum']),a['order_index']-b['order_index'],
                     log(a['elapsed_ns']/b['elapsed_ns'])))
    result=fit(data)
    ci=[expm1(x) for x in result['t_ci']]
    flagged=marked_blocks/56>.2
    imbalance=abs(flags[candidate]-flags[reference])>=max(2,ceil(0.1*56))
    frequency={k:statistics.median(v) for k,v in raw_freq.items()}
    return dict(candidate=candidate,reference=reference,n=len(data),relative=expm1(result['estimate']),
                t_ci=ci,verdict='inconclusive' if flagged or imbalance else verdict(ci,epsilon=.03),
                noninferior=not (flagged or imbalance) and ci[1]<.03,
                flag_counts=flags,flagged_blocks=marked_blocks,imbalance=imbalance,flag_cap=flagged,
                effective_frequency_mhz=frequency,
                frequency_confounding=abs(frequency[candidate]/frequency[reference]-1)>.005,
                position_slope=result['slope'])

def fieller(numerator,denominator):
    a,b=numerator['estimate'],denominator['estimate']
    va,vb=numerator['se']**2,denominator['se']**2
    correction=len(blocks)/numerator['df']
    cov=correction*sum(x*y for x,y in zip(numerator['weighted_residuals'],denominator['weighted_residuals']))
    cov=max(-sqrt(va*vb),min(sqrt(va*vb),cov))
    q=critical(numerator['df'])**2
    A=b*b-q*vb;B=-2*(a*b-q*cov);C=a*a-q*va
    delta=B*B-4*A*C
    if A==0:
        interval={'type':'entire' if B==0 and C<=0 else 'halfline','endpoint':-C/B if B else None}
    elif delta<0:
        interval={'type':'entire' if A<0 else 'empty'}
    else:
        limits=sorted(((-B-sqrt(delta))/(2*A),(-B+sqrt(delta))/(2*A)))
        interval={'type':'bounded' if A>0 else 'disjoint_unbounded','limits':limits}
    return dict(ratio=a/b if b else None,fieller=interval,estimated_covariance=cov)

def c1():
    of=[]
    so=[]
    linear=[]
    for block in blocks:
        arms=entry(block,'tos1')
        base,a,s=(arms[name] for name in ('U-DEF','U-OF','U-SO'))
        key=(block['session'],block['stratum'])
        x_a=base['order_index']-a['order_index']
        x_s=base['order_index']-s['order_index']
        y_a=log(base['elapsed_ns']/a['elapsed_ns'])
        y_s=log(base['elapsed_ns']/s['elapsed_ns'])
        of.append((key,x_a,y_a)); so.append((key,x_s,y_s))
        linear.append((key,x_s-.8*x_a,y_s-.8*y_a))
    confidence=fit(linear)
    lo,hi=confidence['t_ci']
    condition=compare('tos1','U-OF','U-DEF')
    sampling=compare('tos1','U-SO','U-DEF')
    if condition['verdict']!='faster':
        result='not-assessable'
    elif sampling['flag_cap'] or sampling['imbalance']:
        result='inconclusive'
    else:
        result='substitutable' if lo>=0 else 'not-substitutable' if hi<0 else 'inconclusive'
    return dict(verdict=result,prerequisite=condition,log_retained_gain=confidence['estimate'],
                t_ci=[lo,hi],ratio_description=fieller(fit(so),fit(of)))

primary=dict(C1=c1(),C2=compare('tos1','U-OF','U-TL'),C3=compare('tos1','U-TL','U-BP'))
descr=[('U-OF','U-TF'),('U-TF','U-TL'),('U-FT','U-DEF'),('U-OF','U-BP')]
secondary={scene:[compare(scene,variant,'U-DEF') for variant in sorted(arms-{'U-DEF'})]
           for scene in scenes}
retries=sum(block['try_index']>1 for block in blocks)
out=dict(primary=primary,
         descriptive=[compare('tos1',candidate,reference) for candidate,reference in descr],
         all_arms_against_def=secondary,completed_blocks=len(blocks),technical_retries=retries,
         primary_interval="t",confidence=1-alpha,epsilon_launch=.03,
         bca="A/A coverage check failed (59/1000); never used for decisions")
save(work/'timing-analysis.json',out)
print(json.dumps(out,indent=2))
