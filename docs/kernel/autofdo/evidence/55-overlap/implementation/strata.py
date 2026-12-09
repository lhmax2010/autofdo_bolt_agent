from pathlib import Path
from datetime import datetime, timezone
import json,statistics
def read(p):return json.loads(p.read_bytes())
def artifact(root,block,arm,stage):
    rel=block['by_arm'][arm]['path']
    dirs=[root] if stage=='K5b' else [root,*root.parent.glob('k4c-*')]
    for d in dirs:
        path=d/rel
        result=path/'measurement-result.json'
        if result.exists() and read(result)['boot_id']==block['by_arm'][arm]['boot_id'] and (path.parent/'host').exists():
            return path
    return None
def classify(root,block,stage):
    state={};paths={}
    for arm,value in block['by_arm'].items():
        d=artifact(root,block,arm,stage)
        if d is None:state[arm]=None;continue
        now=d/'measurement/transport-observation.json';past=d.parent/'host/activity.jsonl'
        if now.exists():
            log=read(now);state[arm]=bool(log['overlap']) if log['samples'] and not log['disruption'] else None
            paths[arm]=str(now.relative_to(root.parent.parent.parent))
        elif past.exists():
            window=read(d/'measurement/measure.json')
            samples=[json.loads(line) for line in past.read_text().splitlines()]
            inside=[r for r in samples if window['start']<=datetime.fromisoformat(r['utc']).timestamp()<=window['end']]
            state[arm]=any(r['processes'] for r in inside) if inside else None
            paths[arm]=str(past.relative_to(root.parent.parent.parent))
        else:state[arm]=None
    label='有' if True in state.values() else '未知' if None in state.values() else '无'
    return dict(id=block['id'],group=label,arms=state,source=paths)
def calculate(root,stage,stats):
    blocks=[read(p) for p in sorted(root.glob('formal/block-*/block.json'))]
    index=[classify(root,b,stage) for b in blocks]
    groups={x['id']:x['group'] for x in index}
    pairs=[('C','A'),('B','A'),('C','B')] if stage=='K4c' else [('C','B')]
    seed=20261204 if stage=='K4c' else 20261207
    lines=['## 外部构建分层敏感性分析','','任一臂计时命令窗口观测到构建即归入有构建层。历史区块以原有 GBS、depanneur、rpmbuild 定期采样为依据，新区块还覆盖编译器、make、ninja 与链接器。无构建表示监测期间未观测到。标准配对 log 比、20,000 次 bootstrap、t 区间及遥测门禁在各层单独计算；样本不足不作方向推断。','', '| pipe 比较 | 分层 | 区块编号 | 估计 | bootstrap 95% CI | t 95% CI | 判定 |','|---|---|---|---:|---|---|---|']
    details={}
    for c,a in pairs:
        verdicts=[]
        for label in ('有','无','未知'):
            selected=[b for b in blocks if groups[b['id']]==label]
            if label=='未知' and not selected:continue
            rows=[]
            for i,b in enumerate(selected,1):
                x,y=[b['by_arm'][j]['benchmarks']['pipe'] for j in (a,c)]
                rows.append(dict(id=i,complete=True,control=x['geomean'],candidate=y['geomean'],control_flag=x['flag'],candidate_flag=y['flag']))
            verdict=stats.analyze(rows,len(rows),seed,.01,20000)['primary'] if rows else {'n':0,'verdict':'inconclusive'}
            if len(rows)==1:
                verdict['single_block_ratio_minus_one']=rows[0]['candidate']/rows[0]['control']-1
            details[f'{c}/{a}-{label}']=verdict
            ids=','.join(str(b['id']) for b in selected) or '无'
            def ci(key):return ' 至 '.join(f'{x:+.3%}' for x in verdict[key]) if key in verdict else '—'
            est=f"{verdict['estimate']:+.3%}" if 'estimate' in verdict else '—'
            if len(rows)==1:est=f"{verdict['single_block_ratio_minus_one']:+.3%}（单区块）"
            lines.append(f"| {c}/{a} | {label} | {ids} | {est} | {ci('bootstrap_CI95')} | {ci('t_CI95')} | {verdict['verdict']} |")
            if label!='未知':verdicts.append(verdict)
        if all('estimate' in v for v in verdicts):
            same=('一致' if verdicts[0]['verdict']==verdicts[1]['verdict'] else '不同')
            lines.append(f'| {c}/{a} 两层判定 | {same} | | | | | |')
        else:lines.append(f'| {c}/{a} 两层判定 | 至少一层不足两个区块，无法判断一致性 | | | | | |')
    return lines,dict(blocks=index,estimates=details)
def add_files(root,stage,stats,lines,files,dest):
    section,data=calculate(root,stage,stats)
    lines.extend(['',*section])
    files[dest+'/sensitivity.json']=(json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode()
    for p in sorted(root.glob('formal/*/*/host')):
        for name in ('summary.json','load.jsonl'):
            f=p/name
            if f.exists():files[dest+'/'+str(f.relative_to(root))]=f.read_bytes()
        log=p/'processes.jsonl'
        if log.exists():
            import hashlib
            events=[]
            for s in log.read_text().splitlines():
                r=json.loads(s)
                if 'argv' in r:
                    args=r.pop('argv')
                    r['command_excerpt']=[x for x in args if x in ('build','-bb','-ba','make','ninja','gbs','rpmbuild') or (x.endswith('.spec') and '://' not in x)]
                events.append(r)
            files[dest+'/'+str(p.relative_to(root))+'/build-events.json']=json.dumps(dict(events=events,raw=str(log),sha256=hashlib.sha256(log.read_bytes()).hexdigest()),indent=2).encode()+b'\n'
