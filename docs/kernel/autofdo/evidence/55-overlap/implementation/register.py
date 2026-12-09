from pathlib import Path
from datetime import datetime,timezone
import sys,json,subprocess,statistics as stat,collections
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'dec07-kernel'))
import shared as sh
k=here.parent
rd=sh.read
base=k/'k4c-dec09-reconnected/formal'
kinds=('pipe','mmfault','tmpfs','syscall','tos')
reference=collections.defaultdict(list)
accepted=sorted(base.glob('block-*/block.json'))
assert len(accepted)==9
for p in accepted:
    for arm,data in rd(p)['by_arm'].items():
        for w in kinds:reference[arm,w].append(data['benchmarks'][w]['geomean'])
def stamp(t):return datetime.fromtimestamp(t).astimezone().strftime('%m-%d %H:%M:%S')
def utc(s):return datetime.fromisoformat(s).timestamp()
cache={}
def sysstat(day):
    if day not in cache:
        raw=subprocess.check_output(['sadf','-j',f'/var/log/sysstat/sa{day:02}','--','-q','ALL'])
        records=json.loads(raw)['sysstat']['hosts'][0]['statistics']
        cache[day]=[(utc(x['timestamp']['date']+'T'+x['timestamp']['time']+'+00:00'),x['psi']['psi-io']['full_avg60'],x['queue']['ldavg-1']) for x in records if 'queue' in x and 'psi' in x]
    return cache[day]
files=sorted(p for p in k.glob('k4c-*/formal/block-*/attempt-*/attempt.json') if rd(p).get('reason')=='host_build_overlap')
rows=[];loads=[];arms=set();rcpts=[]
for p in files:
    a=p.parent;h=a/'host/activity.jsonl'
    rr=[json.loads(s) for s in h.read_text().splitlines() if s.strip()]
    obs=[(utc(r['utc']),r['processes']) for r in rr];assert any(pr for _,pr in obs)
    start,end=obs[0][0],obs[-1][0];code=f"{p.parents[1].name[6:]}/{a.name[8:]}";day=datetime.fromtimestamp(start).day
    sample=[{'at':stamp(t),'io':i,'load1':l,'overlap':any(procs and abs(t-u)<=5 for u,procs in obs)} for t,i,l in sysstat(day) if start<=t<=end]
    loads.append((start,code,stamp(end),sample))
    rcpts.append([str(p.relative_to(sh.R)),sh.sha(p),sh.sha(h)])
    for q in sorted(a.glob('*/measurement-result.json')):
        data=rd(q);arm=q.parent.name
        assert (code,arm) not in arms
        arms.add((code,arm))
        window=rd(q.parent/'measurement/measure.json')
        o=any(pr and window['start']<=t<=window['end'] for t,pr in obs)
        for w in kinds:
            x=data['benchmarks'][w]['geomean'];ref=reference[arm,w];m=stat.median(ref)
            rank=sum(v<=x for v in ref)
            rows.append((start,code,arm,w,x,m,x-m,(x/m-1)*100,rank,'低于范围' if x<min(ref) else '高于范围' if x>max(ref) else '范围内',o))
lines=['# K4c 主机构建重叠核对','','使用第 10 区块新尝试之前冻结的 9 个已接受区块，A 为 K-BASE、B 为全量 GCOV、C 为 GCOV-LOO。逐一检索 K4c 各次执行的 attempt.json，并核对相应活动日志与已完成的 measurement-result.json。每个臂的观测值是该次启动三次耗时的几何平均（秒）；参考分布为 9 个已接受区块中同臂的启动值。所有历史作废收据保留。','',f'共 {len(files)} 次重叠作废、{len(arms)} 个完成计时的臂、{len(rows)} 个臂与终点观测。整块作废可能发生在该臂计时前或计时后；明细单列臂计时命令窗口内是否实际观测到构建。','', '| 终点 | 臂 | 作废组启动数 | 作废组中位 s | 接受组中位 s | 差 s | 相对差 | 接受组范围 s | 低于／高于范围 |','|---|---|---:|---:|---:|---:|---:|---|---|']
for w in kinds:
    for arm in 'ABC':
        group=[r for r in rows if r[2:4]==(arm,w)];vals=[r[4] for r in group];ref=reference[arm,w];x=stat.median(vals);m=stat.median(ref)
        lines.append(f'| {w} | {arm} | {len(vals)} | {x:.4f} | {m:.4f} | {x-m:+.4f} | {(x/m-1)*100:+.3f}% | {min(ref):.4f}–{max(ref):.4f} | {sum(v<min(ref) for v in vals)}／{sum(v>max(ref) for v in vals)} |')
lines+=['','## 逐次主机负载','','主机 sysstat 通常每 10 分钟取点。下表依次列出尝试窗口内各取点的 PST 时间、I/O full avg60（%）和 1 分钟 load average；* 表示在该点前后 5 秒内活动日志观测到了构建。未命中构建的负载点只能描述整块环境。','', '| 区块／尝试 | 监视起止（PST） | 取点（时间，I/O，load1） |','|---|---|---|']
for start,code,end,ss in sorted(loads):
    vals='；'.join(f"{v['at'][6:]} {v['io']:.2f}% {v['load1']:.2f}"+(' *' if v['overlap'] else '') for v in ss)
    lines.append(f'| {code} | {stamp(start)}–{end[6:]} | {vals or "窗口内无 sysstat 取点"} |')
lines+=['','## 逐臂位置','','位置为 9 个接受值中小于或等于本次观测的个数；另给实测范围判定。','', '| 区块／尝试 | 臂 | 臂计时窗内见构建 | 终点 | 启动值 s | 参考中位 s | 差 s | 差 % | 位置 | 范围 |','|---|---|---|---|---:|---:|---:|---:|---:|---|']
for t,c,a,w,x,m,d,p,r,j,o in sorted(rows):lines.append(f"| {c} | {a} | {'是' if o else '未观测到'} | {w} | {x:.4f} | {m:.4f} | {d:+.4f} | {p:+.3f} | {r}/9 | {j} |")
out=sum(r[9]!='范围内' for r in rows);direct=len({(r[1],r[2]) for r in rows if r[-1]})
lines+=['',f'{len(rows)-out}/{len(rows)} 个观测位于同臂参考范围内，{out} 个在范围外；{direct}/{len(arms)} 个完成臂的计时命令窗口实际观测到构建。历史分组按整块作废形成，暴露时长与运行时段不同，这组数据无法单独估计外部构建的因果效应。','', '[来源文件与 SHA](evidence/55-overlap/sources.json)']
sources=dict(attempts=rcpts,accepted=[(str(p.relative_to(sh.R)),sh.sha(p)) for p in accepted],measurements=[(str(q.relative_to(sh.R)),sh.sha(q)) for p in files for q in sorted(p.parent.glob('*/measurement-result.json'))],sysstat_days=list(cache))
filesout={'55_host_overlap_check.md':('\n'.join(lines)+'\n').encode(),'evidence/55-overlap/sources.json':(json.dumps(sources,indent=2)+'\n').encode()}
rule="""## 12 月 9 日　外部构建观测与板端计时完整性

本修订在新的计时数据产生前生效，以第 10 区块新尝试为起点；适用于随后 K5b。历史接受和作废结果原样保留。外部构建不再触发区块作废、入场等待或独占写者让行；每块记录主机进程命令行、工作目录、起止时间与观测精度、I/O full avg60 和系统负载。计时期间内核会话不运行重型主机作业。计时窗口内 SDB 断开、其他主体操作登记板或身份偏离仍作废；身份不明、恢复失败等安全停止条件和原有计时前技术重试规则继续适用。主结果用全部接受区块，另按各臂计时期间是否观测到外部构建分层，对 pipe 主比较复算并说明判定是否一致；样本不足的层注明不可判定。

本轮 K4c 保留 9 个区块，第 10 区块从 A、B、C 中的第一臂 A 开始，继续至 10/10。此前按外部构建作废并在最多两次后以 9/10 结束的条款，由本修订取代。K5b 须在 K4c 已结束并完成 PLAT 交还复核、K5a 已通过后执行。板锁贯穿本轮部署、计时与恢复。上一轮已于 04:26:43 完成交还并释放板锁，E4 已接板；本轮等待其正常释放后取锁，重新核对 PLAT，K5b 结束并完成交还后释放。"""
for f in ('42_k4c_registration.md','53_k5b_registration.md'):
    filesout[f]=(sh.W/sh.D/f).read_bytes().rstrip()+b'\n\n'+rule.encode()+b'\n'
sh.publish('42-53-55-overlap-dec09',filesout,'Audit overlap-invalidated arms and register external-build observation before timing')
print(len(arms),len(rows),out,direct,sh.read(sh.H/'42-53-55-overlap-dec09-readback.json')['commit'])
