import json, math, random, re, statistics as stats, sys
from pathlib import Path
from afdo_wf.stats import ibeta, percentile, telemetry

root=Path(sys.argv[1])
plan=json.loads((root/"aa-plan.json").read_text())
alpha=.05/6
normal=stats.NormalDist()

def t_quantile(probability, degrees):
    lo,hi=0.,100.
    for _ in range(60):
        mid=(lo+hi)/2
        cdf=1-.5*ibeta(degrees/2,.5,degrees/(degrees+mid*mid))
        if cdf<probability: lo=mid
        else: hi=mid
    return (lo+hi)/2

def analyze_round(data, key, rules, expected):
    start,end,exit_code=map(float,(data/(key+".times")).read_text().split())
    assert exit_code==0
    row=(data/(key+".stderr")).read_text()
    timing=re.search(r"M6_TIMING pid=(\d+) elapsed_ns=(\d+) major_faults=(\d+) status=0",row)
    assert timing, key
    frames=[]
    keys=list(rules)
    for line in (data/(key+".telemetry")).read_text().splitlines():
        t,*values=line.split()
        assert len(values)==len(keys)
        sample=dict(time=float(t),temperature={},frequency={},voltage={})
        for path,value in zip(keys,values):
            kind=rules[path]
            if value!="unknown":
                sample[kind][path]=int(value)/1000 if kind=="temperature" else int(value)
        frames.append(sample)
    cap={kind:[path for path in keys if rules[path]==kind] for kind in ("temperature","frequency","voltage")}
    result=telemetry(frames,start,end,expected,cap)
    return dict(seconds=int(timing[2])/1e9, major_faults=int(timing[3]),telemetry=result)

strata={}
rounds=[]
for session,records in plan["sessions"].items():
    data=root/f"aa-{session}-files"
    paths=(data/"capabilities.txt").read_text().splitlines()
    rules={p:("temperature" if p.endswith("/temp") else "voltage" if "alarm" in p else "frequency") for p in paths}
    log=(root/f"aa-{session}-stdout.txt").read_text()
    expected=int(re.search(r"FREQUENCY_EXPECTED=(\d+)",log)[1])
    phases=re.split(r"(?m)^@@ round=(\S+) physical=([AB])\n",log)[1:]
    receipt=dict(zip(phases[0::3], phases[2::3]))
    for row in records:
        pos,i,physical=row["position"],row["block"],row["physical_order"]
        prefix=f"{pos}.{i:02d}"
        a=analyze_round(data,prefix+".first",rules,expected)
        b=analyze_round(data,prefix+".second",rules,expected)
        for suffix in (".first",".second"):
            assert receipt[prefix+suffix].count("PLATFORM fault_around_bytes=4096 read_ahead_kb=128")>=2
        forward=physical[0]==pos[0].upper()
        reference,candidate=(a,b) if forward else (b,a)
        rounds.append(dict(session=session,position=pos,block=i,reference=reference,candidate=candidate,order=physical))
        strata.setdefault((session,pos),[]).append((1. if forward else -1.,math.log(candidate["seconds"]/reference["seconds"])))
assert len(strata)==4
groups=list(strata.values())

def counts():
    controls=sum(row["reference"]["telemetry"]["classification"]!="clean" for row in rounds)
    candidates=sum(row["candidate"]["telemetry"]["classification"]!="clean" for row in rounds)
    bad=sum(any(row[v]["telemetry"]["classification"]!="clean" for v in ("reference","candidate")) for row in rounds)
    return dict(blocks=len(rounds), flagged_blocks=bad, reference=controls, candidate=candidates,
                cap_20_percent=bad/len(rounds)>.2, cap_imbalance=abs(controls-candidates)>=max(2,math.ceil(.1*len(rounds))))
flags=counts()
if flags["cap_20_percent"] or flags["cap_imbalance"]:
    (root/"aa-result.json").write_text(json.dumps(dict(blocks=rounds,flags=flags,accepted=False), indent=2)+"\n")
    raise SystemExit("A/A telemetry gate prevents locking parameters")

def regress(groups, uncertainty=False):
    k=len(groups)
    centered=[]
    within_xx=within_xy=average_x=average_r=intercept_var=0.
    for group in groups:
        n=len(group)
        x=sum(pair[0] for pair in group)/n
        r=sum(pair[1] for pair in group)/n
        average_x+=x/k
        average_r+=r/k
        intercept_var+=1/(k*k*n)
        for a,b in group:
            a-=x
            b-=r
            within_xx+=a*a
            within_xy+=a*b
            if uncertainty: centered.append((a,b))
    if not within_xx:
        return None
    slope=within_xy/within_xx
    mu=average_r-slope*average_x
    if not uncertainty: return mu
    df=len(centered)-k-1
    sigma=math.sqrt(sum((r-slope*x)**2 for x,r in centered)/df)
    se=sigma*math.sqrt(intercept_var+average_x*average_x/within_xx)
    return mu,sigma,se,df,slope

base=regress(groups,True)
assert base is not None
rng=random.Random(plan["bootstrap_seed"])

def draw(source,rng):
    return [rng.choices(group,k=len(group)) for group in source]

def bca(source,rng):
    estimate=regress(source)
    if estimate is None: raise ValueError("nonidentifiable position model")
    trials=[]
    invalid=0
    while len(trials)<plan["bootstrap_trials"]:
        value=regress(draw(source,rng))
        if value is None: invalid+=1; continue
        trials.append(value)
    trials.sort()
    under=sum(x<estimate for x in trials)
    ties=sum(x==estimate for x in trials)
    p=(under+ties*.5+.5)/(len(trials)+1)
    z0=normal.inv_cdf(p)
    jack=[]
    for k,group in enumerate(source):
        for i in range(len(group)):
            reduced=[*source]
            reduced[k]=group[:i]+group[i+1:]
            v=regress(reduced)
            if v is None: raise ValueError("nonidentifiable jackknife fit")
            jack.append(v)
    avg=sum(jack)/len(jack)
    numerator=sum((avg-value)**3 for value in jack)
    denominator=sum((avg-value)**2 for value in jack)
    a=numerator/(6*denominator**1.5) if denominator else 0.
    def adjusted(probability):
        term=z0+normal.inv_cdf(probability)
        weight=1-a*term
        if weight<=0: raise ValueError("nonmonotonic BCa adjustment")
        return normal.cdf(z0+term/weight)
    return [percentile(trials,adjusted(p)) for p in (alpha/2,1-alpha/2)],invalid

critical=t_quantile(1-alpha/2,base[3])
lo,hi=base[0]-critical*base[2],base[0]+critical*base[2]
bca_interval,degen=bca(groups,rng)
coverage_rng=random.Random(plan["coverage_seed"])
coverage_cases=[]
for i in range(plan["coverage_resamples"]):
    values=draw(groups,coverage_rng)
    fit=regress(values,True)
    while fit is None:
        values=draw(groups,coverage_rng)
        fit=regress(values,True)
    coverage_cases.append(values)
t_excluded=0
for values in coverage_cases:
    estimate,_,se,_,_=regress(values,True)
    t_excluded+=abs(estimate)>critical*se

def probability(n,sigma):
    df=n-len(groups)-1
    if df<1: return (0.,0.)
    if not sigma: return (1.,1.)
    tc=t_quantile(1-alpha/2,df)
    se=sigma/math.sqrt(n)
    upper=math.log1p(.03); lower=math.log1p(-.03); truth=math.log1p(-.05)
    # Midpoint quadrature of the chi-square distribution of residual variance.
    top=df+15*math.sqrt(2*df)+60
    step=top/2400
    super_prob=equiv_prob=0.
    gamma=df/2*math.log(2)+math.lgamma(df/2)
    for i in range(2400):
        x=(i+.5)*step
        d=math.exp((df/2-1)*math.log(x)-x/2-gamma)*step
        half=tc*se*math.sqrt(x/df)
        super_prob+=d*normal.cdf((lower-truth-half)/se)
        equiv_prob+=d*max(0.,normal.cdf((upper-half)/se)-normal.cdf((lower+half)/se))
    return super_prob,equiv_prob

powers={}
for fam,arms in (("U",7),("A",7),("P",6),("P1",3)):
    cycle=arms*(2 if arms%2 else 1)
    step=cycle*len(groups)
    opts=[dict(n=n,power_superiority=s,power_equivalence=e) for n in range(step,71,step)
          for s,e in [probability(n,base[1])]]
    passing=[opt for opt in opts if opt["power_superiority"]>=.8 and opt["power_equivalence"]>=.8]
    powers[fam]=dict(arms=arms,cycle=cycle,options=opts,
                     selection=passing[0]["n"] if passing else opts[-1]["n"],power_insufficient=not passing)

result=dict(accepted=False, groups={str(k):v for k,v in strata.items()},blocks=rounds,flags=flags,
            relative=math.expm1(base[0]), residual_log_sd=base[1], order_effect=base[4], df=base[3],
            relative_t_CI=[math.expm1(lo),math.expm1(hi)], relative_bca_CI=[math.expm1(x) for x in bca_interval],
            t_coverage_excluded=t_excluded, t_coverage_count=len(coverage_cases), bca_degenerate_draws=degen, power=powers)
(root/"aa-result.json").write_text(json.dumps(result,indent=2)+"\n")
if t_excluded/len(coverage_cases)>alpha:
    rng=random.Random(plan["bootstrap_seed"]+1)
    excluded=0
    for i,values in enumerate(coverage_cases,1):
        (lower,upper),_=bca(values,rng)
        excluded+=not lower<=0<=upper
        if i%20==0: print("BCa coverage",i,excluded,flush=True)
    result.update(interval_primary="BCa", bca_coverage_excluded=excluded,
                  bca_coverage_count=len(coverage_cases),accepted=excluded/len(coverage_cases)<=alpha)
else:
    result.update(interval_primary="t",accepted=True)
(root/"aa-result.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k not in ("groups","blocks")}))
