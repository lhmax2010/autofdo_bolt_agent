"""Fit the registered model only after the experiment and the board lease end."""
from stage import *
from round_export import export_verified_rounds
from afdo_wf.layout_inference import JointFit
from collections import defaultdict
def analyze():
    assert (STATE/'outcome.json').is_file() and (STATE/'released.json').is_file()
    out=load(STATE/'outcome.json');files=sorted((STATE/'formal').glob('*.json'))
    reg=load(T/'efl-e4-20261208/publication/evidence/lld-bp-mapping-symbol/schedule.json')
    for n,f in enumerate(files,1):assert load(f)['block']==n
    cycles=len(files)//4;used=[getrows(f) for f in files[:cycles*4]]
    pairs=[('BPM-ALL','OF-ALL'),('BPM-ALL','TLM-ALL'),('TLM-ALL','OF-ALL')]+[(a,'DEF') for a in ARMS[1:]]
    endpoints={'train':(reg['train'],'elapsed_ns'),'hold':(reg['hold'],'elapsed_ns'),**{s:([s],'elapsed_ns') for s in reg['train']+reg['hold']},**{m:(['steady'],m) for m in ('instructions','cycles','elapsed_ns')}}
    vals={};pages={}
    for k,(scenes,metric) in endpoints.items():
        if not used:break
        blocks=[]
        for rows in used:
            observations=[]
            for a in ARMS:
                v=[r for r in rows if r['arm']==a and r['scene'] in scenes]
                assert len(v)==len(scenes) and {r['scene'] for r in v}==set(scenes)
                observations.append((a,v[0]['position'],math.exp(mean(math.log(r[metric]) for r in v))))
            blocks.append(observations)
        model=JointFit(blocks) if cycles>=2 else None
        for a,b in pairs:
            if model:
                fit=model.contrast({a:1,b:-1},.05/3)
                point=100*math.expm1(fit['estimate']);ci=[100*math.expm1(v) for v in fit['log_ci']]
            else:
                ratios=[math.log(dict((a,v) for a,_,v in block)[a]/dict((a,v) for a,_,v in block)[b]) for block in blocks]
                point=100*math.expm1(mean(ratios));ci=None
            label='仅描述' if ci is None else '等价' if ci[0]>-3 and ci[1]<3 else '实用加快' if ci[1]<-3 else '实用变慢' if ci[0]>3 else '不确定'
            vals[k+' '+a+'/'+b]=dict(estimate=point,ci=ci,verdict=label if k in ('train','hold') else '描述性')
    for a in ARMS:
        per=defaultdict(list)
        for rows in used:
            row=next(r for r in rows if r['arm']==a and r['scene']=='steady')
            for line in (Path(row['source'])/'state').read_text().splitlines():
                obj=re.match(r'(\S+) page_size=\d+ pages=\d+ resident=(\d+)',line);assert obj
                per[obj[1]].append(int(obj[2]))
        pages[a]={k:median(v) for k,v in per.items()}
    old=load(E2/'publication/evidence/efl-e2-formal-20261204/arm-gates-host.json')
    tlm=load(T/'efl-e3-night-20261208/evidence/arm-check.json')['members']
    bpm=load(T/'efl-e4-20261208/evidence/efl.json')
    sizes={}
    for a in ARMS:
        rs=tlm.values() if a=='TLM-ALL' else [v[a] for v in bpm.values()] if a=='BPM-ALL' else old[a]['providers'].values()
        sizes[a]={k:sum(r[k] for r in rs) for k in ('text_bytes','file_bytes')}
    first=load(STATE/'formal-start.json')['at'] if (STATE/'formal-start.json').exists() else None
    terminals=[load(p) for p in sorted((D/'board').glob('*/terminal-board.json'))]
    unfinished=[p.parent.name for p in (D/'board').glob('*/ownership.json') if not (p.parent/'terminal-board.json').exists() or not load(p.parent/'terminal-board.json')['removed']]
    primary=['train BPM-ALL/OF-ALL','hold BPM-ALL/OF-ALL','hold BPM-ALL/TLM-ALL']
    res=dict(start=first,outcome=out,release=load(STATE/'released.json'),completed=len(files),cycles=cycles,analyzed_blocks=len(used),primary={k:vals.get(k) for k in primary},comparisons=vals,arm_sizes=sizes,pages=pages,cleanup=terminals,retained=unfinished,host_free_bytes=shutil.disk_usage('/home').free)
    write(PUB/'results.json',res);export_verified_rounds(D,'formal',PUB/'formal-rounds.tsv')
    for f in ('handoff','registration-readback','open','formal-start','outcome','released','identity-stop','retry-registration-readback','transport-retries','failed-check','interruptions'):
        if (STATE/(f+'.json')).exists():shutil.copyfile(STATE/(f+'.json'),PUB/(f+'.json'))
    for src in (D/'code').glob('*.py'):shutil.copyfile(src,PUB/src.name)
    lines=['## K5b 交接后的 E4 正式结果','',f"状态 {out['status']}。{out['reason']}。正式开始 {first or '未开始'}，终态 {out['at']}，板锁释放 {res['release']['at']}。核验 {len(files)}/24 区块，{cycles} 个完整 Williams 周期，纳入分析 {len(used)} 区块。",'']
    if (STATE/'transport-retries.json').exists():
        retry=load(STATE/'transport-retries.json')
        discarded=[e['invalidated_block'] for e in retry['events'] if e.get('invalidated_block') is not None]
        lines.append(f"SDB 身份核验通过的技术重试 {retry['technical_retries']} 次。因连接异常作废的区块尝试 {discarded}。")
        lines.append('')
    if used:
        lines+=['| 主要对比 | 估计 % | 98.3333% 同时区间 % | ±3% 判定 |','|---|---:|---|---|']
        for k in primary:
            v=vals[k];ci=v['ci'];rng=f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else '—'
            lines.append(f"| {k} | {v['estimate']:+.3f} | {rng} | {v['verdict']} |")
        lines+=['','| 相对 DEF 的变化 % | OF-ALL | TLM-ALL | BPM-ALL |','|---|---:|---:|---:|']
        for k in endpoints:lines.append('| '+k+' | '+' | '.join(f"{vals[k+' '+a+'/DEF']['estimate']:+.3f}" for a in ARMS[1:])+' |')
        lines+=['','| 臂 | ELF 总字节 | .text 字节 | 稳态驻留页（逐库中位数之和） |','|---|---:|---:|---:|']
        for a in ARMS:lines.append(f"| {a} | {sizes[a]['file_bytes']:,} | {sizes[a]['text_bytes']:,} | {sum(pages[a].values()):g} |")
    else:lines+=['三个主要对比均无完整周期可供估计。']
    last=max(terminals,key=lambda x:x['time'])['final'] if terminals else None
    lines+=['',f"主机 /home 可用 {res['host_free_bytes']/2**30:.2f} GiB。"+(f"板上 /opt 收尾可用 {last['free_bytes']/2**20:.2f} MiB、{last['free_inodes']:,} 个 inode。" if last else '本轮没有板上收尾空间读数。')+('待清理私有目录 '+str(unfinished) if unfinished else '私有部署清理已核对。'),'','[原始轮次](evidence/efl-e4-board/formal-rounds.tsv) · [结果和收据](evidence/efl-e4-board/results.json)']
    (D/'results.md').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':analyze()
