from stage import *
from afdo_wf.layout_inference import JointFit
from collections import defaultdict,Counter
def collect():
    outcome=load(STATE/'outcome.json')
    if not (STATE/'lease-ended.json').is_file():raise RuntimeError('lease still in use')
    reg=load(STATE/'registered.json') if (STATE/'registered.json').exists() else None
    recs=sorted((STATE/'formal').glob('*.json'))
    samples=[getrows(p) for p in recs]
    complete=len(samples)//6
    used=samples[:complete*6];table={};primary={};resident={}
    if used:
        endpoints={'train':(reg['train'],'elapsed_ns'),'hold':(reg['hold'],'elapsed_ns'),**{c:([c],'elapsed_ns') for c in reg['hold']},**{k:(['steady'],k) for k in ('cycles','instructions','elapsed_ns')}}
        for key,(cases,metric) in endpoints.items():
            blocks=[]
            for items in used:
                obs=[]
                for a in ARMS:
                    s=[r for r in items if r['arm']==a and r['scene'] in cases];assert sorted(r['scene'] for r in s)==sorted(cases)
                    obs.append((a,s[0]['position'],math.exp(mean(math.log(r[metric]) for r in s))/(960 if cases==['steady'] else 1)))
                blocks.append(obs)
            model=JointFit(blocks) if complete>=2 else None
            for a,b in [('OF-ALL','DEF'),('TLM-ALL','DEF'),('TLM-ALL','OF-ALL')]:
                k=f'{key} {a}/{b}';p=mean(math.log(dict((a,v) for a,_,v in block)[a]/dict((a,v) for a,_,v in block)[b]) for block in blocks)
                v=dict(estimate=100*math.expm1(p),ci=None,judgment='仅描述')
                if model:
                    fit=model.contrast({a:1,b:-1},.05/6 if key in ('cycles','instructions') else .05/3)
                    lo,hi=[100*math.expm1(x) for x in fit['log_ci']]
                    decision='非劣' if hi<1 else '超过 +1%' if lo>1 else '未证实非劣'
                    if cases!=['steady']:decision='等价' if lo> -3 and hi<3 else '实用加快' if hi< -3 else '实用变慢' if lo>3 else '不确定'
                    v=dict(estimate=100*math.expm1(fit['estimate']),ci=[lo,hi],judgment=decision,df=fit['df'])
                table[k]=v
        primary={'留出 TLM-ALL/OF-ALL':table['hold TLM-ALL/OF-ALL']}
        for a in ('OF-ALL','TLM-ALL'):
            c=table[f'cycles {a}/DEF'];i=table[f'instructions {a}/DEF']
            primary[f'稳态 {a}/DEF']=dict(cycles=c,instructions=i,judgment='仅描述' if not c['ci'] else '非劣' if max(c['ci'][1],i['ci'][1])<1 else '未证实非劣')
        for a in ARMS:
            by=defaultdict(list)
            for block in used:
                r=next(r for r in block if r['arm']==a and r['scene']=='steady')
                for l in (Path(r['source'])/'state').read_text().splitlines():
                    m=re.match(r'(\S+) page_size=\d+ pages=\d+ resident=(\d+)',l)
                    if not m:raise ValueError('residency format')
                    by[m[1]].append(int(m[2]))
            resident[a]={k:median(v) for k,v in by.items()}
    old=load(E2/'publication/evidence/efl-e2-formal-20261204/arm-gates-host.json')
    size={}
    for a in ARMS:
        rr=load(D/'evidence/arm-check.json')['members'] if a=='TLM-ALL' else old[a]['providers']
        size[a]={k:sum(m[k] for m in rr.values()) for k in ('file_bytes','text_bytes')}
    terms={p.parent.name:load(p) for p in (D/'board').glob('*/terminal-board.json')}
    closing=next((v['final'] for v in sorted(terms.values(),key=lambda v:v['time'],reverse=True)),None)
    if closing is None and (STATE/'open.json').exists():closing=load(STATE/'open.json')['capacity']
    retry=0
    for p in (D/'board').glob('c*/events.jsonl'):
        retry+=sum('technical_failure' in json.loads(l) for l in p.open())
    res=dict(at=now(),outcome=outcome,reg=reg,completed_blocks=len(recs),cycles=complete,analyzed_blocks=6*complete,retries=retry,primary=primary,comparisons=table,sizes=size,resident=resident,terminal=terms,board_space=closing,host_bytes=shutil.disk_usage('/home').free)
    write(PUB/'results.json',res);write(PUB/'formal-blocks.json',[load(p) for p in recs])
    for fname in ['open.json','qualification-attempts.json','frame-gates.json','check-stop.json','failed-check.json','lease-ended.json','outcome.json']:
        if (STATE/fname).is_file():shutil.copyfile(STATE/fname,PUB/fname)
    for f in Path(__file__).parent.glob('*.py'):shutil.copyfile(f,PUB/('controller-'+f.name))
    prefix='docs/workflow/m6/38_efl_e3_results.md'
    prior=subprocess.check_output(['git','-C',T/'m6-p1-verification-report-20261202','show','86b9ba3e:'+prefix])
    assert hashlib.sha256(prior).hexdigest()=='a75da62d3089f262cf9b09259f6fa03ec8635369d6b5e0bfbc9fa0a6924126d7'
    qf=load(STATE/'qualification-attempts.json') if (STATE/'qualification-attempts.json').exists() else []
    wc=load(STATE/'frame-gates.json')['windows'] if (STATE/'frame-gates.json').exists() else {}
    txt=['## 2026-12-08 夜间三臂实验最终结果（接续 38b）','',f"{res['at']}。终态 {outcome['stage']}。{outcome.get('detail') or '全部预登记区块已封口。'}",'',
        '修正内部链接名后，BPM-ALL 仍覆盖 833,814 B，未达 1,019,817 B。1,070 个遗漏函数的 ELF 输入节以 $t 为首个候选符号。采用 DEF、OF-ALL、修正 TLM-ALL（1,030,120 B）；ET_REL 差异为 0。[诊断与修正](37c_efl_e3_bpm_fix.md)','',
        f'逐场景完成资格门禁的集合为 {list(wc)}。Flip、Panes 的通过轮次分别为 '+', '.join(f"{c} {sum(r['ok'] for r in qf if r['scene']==c)}/6" for c in ('Flip','Panes'))+'。']
    if reg:txt+=['',f"A/A {AA} 区块。稳态 cycles / instructions 同时半宽为 {reg['aa_half_percent']}%，正式 N={reg['N']}，预计半宽 {reg['projected_half_percent']}%。[定稿](37_efl_e3_registration.md)"]
    else:txt+=['',f"A/A 核验 {len(list((STATE/'aa').glob('*.json')))} 区块，稳态推断半宽与 N 未确定。"]
    txt+=['',f'正式完成 {len(recs)} 区块，{complete} 个完整周期，分析纳入 {6*complete} 区块，正式技术重试 {retry} 次。','']
    if not used:txt+=['留出场景 TLM-ALL / OF-ALL、稳态 OF-ALL / DEF 与 TLM-ALL / DEF 均无可分析的完整周期，各臂对 DEF 的描述值和稳态驻留页也未测得。']
    else:
        txt+=['| 终点与对比 | 估计 % | 区间 % | 判定 |','|---|---:|---|---|']
        for k,v in table.items():
            ci=v['ci'];rng=f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else '—';txt.append(f"| {k} | {v['estimate']:+.3f} | {rng} | {v['judgment']} |")
        txt+=['',f"主要对比联合判定：{ {k:v['judgment'] for k,v in primary.items()} }。稳态两项计数共同判定；墙钟单列。"]
    txt+=['','| 臂 | ELF 字节 | .text 字节 | 稳态逐库中位驻留页之和 |','|---|---:|---:|---:|']
    for a in ARMS:txt.append(f"| {a} | {size[a]['file_bytes']:,} | {size[a]['text_bytes']:,} | {sum(resident[a].values()) if a in resident else '未测'} |")
    txt+=['',f"主机 /home 可用 {res['host_bytes']/2**30:.2f} GiB。板上 /opt 最后读数为 "+(f"{closing['free_bytes']/2**20:.2f} MiB，{closing['free_inodes']:,} 个可用 inode。" if closing else '未获取。'),'','[机读结果、逐库驻留页及清理回执](evidence/efl-e3-night-board/results.json)']
    (DOC/'38_efl_e3_results.md').write_bytes(prior+b'\n'+('\n'.join(txt)+'\n').encode())
    subprocess.run([sys.executable,'-B',D/'publish.py','Report sealed EFL E3 night experiment and board handoff'],check=True)
    readback=next(load(p) for p in D.glob('readback-*.json') if prefix in load(p)['files'])
    reason='全部完成预登记区块' if outcome['stage']=='complete' else '停止计时：'+str(outcome.get('detail'))
    write(STATE/'reported.json',dict(status=outcome['stage'],reason=reason,commit=readback['commit'],at=now(),cleaned=all(r['removed'] for r in terms.values())))
if __name__=='__main__':
    while not (STATE/'lease-ended.json').exists():time.sleep(5)
    collect()
