from design import *
import statistics,collections,re,time
def effect(result):
 return [100*math.expm1(x) for x in (result['estimate'],*result['log_ci'])]
def verdict(lo,hi):
 if lo>-3 and hi<3:return '等价'
 if hi<-3:return '加快超过 3%'
 if lo>3:return '变慢超过 3%'
 return '不确定'
def analyze():
 p=load(EV/'schedule.json');verified=[];cycles=[]
 for spec in p['blocks']:
  rec=D/'state/blocks'/('%02d.json'%spec['block'])
  if not rec.exists():break
  r=load(rec)
  if sha(r['raw'])!=r['sha256'] or r['completed']>CUT:raise ValueError('block identity or cutoff')
  verified.append(r)
 for i in range(0,len(verified)-3,4):
  group=verified[i:i+4]
  if len({g['cycle'] for g in group})!=1:raise ValueError('Williams cycle boundary')
  cycles.extend(group)
 output=dict(verified=len(verified),analyzed=len(cycles),cycles=len(cycles)//4,excluded_incomplete=len(verified)-len(cycles),estimates={},resident={},retries=0,block_sha=[r['sha256'] for r in verified])
 for ev in (D/'board').glob('c*-a*/events.jsonl'):
  output['retries']+=sum('technical_failure' in json.loads(line) for line in ev.read_text().splitlines())
 if not cycles:return output
 blocks=[load(r['raw']) for r in cycles]
 with (EV/'analyzed-rounds.tsv').open('w') as stream:
  stream.write('block\tcycle\tsession\tplacement\tposition\tarm\tscene\telapsed_ns\tretry\tarchive_sha256\n')
  for rec,rows in zip(cycles,blocks):
   spec=p['blocks'][rec['block']-1]
   for row in rows:
    stream.write('\t'.join(map(str,[rec['block'],rec['cycle'],spec['session'],spec['placement'],row['position'],row['arm'],row['scene'],row['elapsed_ns'],row['retry'],row['archive']['archive_sha256']]))+'\n')
 for group,names in dict(primary=p['train'],**{c:[c] for c in p['hold']},steady=['steady']).items():
  fitted=[]
  for rows in blocks:
   values=[]
   for arm in ARMS:
    v=[r for r in rows if r['arm']==arm and r['scene'] in names]
    if len(v)!=len(names) or len({r['scene'] for r in v})!=len(names):raise ValueError('scenario imbalance')
    values.append((arm,v[0]['position'],math.exp(mean(math.log(r['elapsed_ns']) for r in v))))
   fitted.append(values)
  pairs=contrasts if group!='steady' else [(a,'DEF') for a in ARMS[1:]]
  fit=JointFit(fitted) if len(cycles)>=8 else None
  table={}
  for a,b in pairs:
   ratios=[]
   for block in fitted:
    by={k:v for k,pos,v in block};ratios.append(math.log(by[a]/by[b]))
   key=a+' / '+b
   table[key]=dict(estimate=math.expm1(mean(ratios))*100,ci=None,judgment='仅描述')
   if fit:
    est,lo,hi=effect(fit.contrast({a:1,b:-1},p['alpha']))
    judg=verdict(lo,hi) if group!='steady' else ('非劣成立' if hi<1 else '超过非劣界' if lo>1 else '非劣未证实')
    table[key]=dict(estimate=est,ci=[lo,hi],judgment=judg,df=fit.df)
  output['estimates'][group]=table
 for arm in ARMS:
  samples=collections.defaultdict(list)
  for rec,rows in zip(cycles,blocks):
   st=next(r for r in rows if r['arm']==arm and r['mode']=='steady')
   path=Path(rec['raw']).parent/'rounds'/st['tag']/'state'
   for line in path.read_text().splitlines():
    s=re.match(r'(\S+) page_size=\d+ pages=\d+ resident=(\d+) ',line)
    if not s:raise ValueError('invalid mincore result '+line[:120])
    samples[s[1]].append(int(s[2]))
  output['resident'][arm]={k:statistics.median(v) for k,v in samples.items()}
 return output
def report(reason):
 final=D/'publication/36_efl_e2_results.md'
 marker='## 核对恢复后的最终结果'
 prior=final.read_text()
 if marker in prior:return
 if hashlib.sha256(prior.encode()).hexdigest()!='ac8e17de9b8934cb8e0925373bd0a3ca0084a8180c1e16aad2d59e3353c88803':raise RuntimeError('first preparation report SHA changed')
 nowstr=now();sc=load(EV/'scenes.json') if (EV/'scenes.json').exists() else {}
 aa=load(EV/'aa.json') if (EV/'aa.json').exists() else {}
 lis=load(EV/'lists.json') if (EV/'lists.json').exists() else {}
 sched=load(EV/'schedule.json') if (EV/'schedule.json').exists() else {}
 outcome=analyze() if sched and (D/'state/registered.json').exists() else dict(verified=0,analyzed=0,cycles=0,retries=0,estimates={})
 write(EV/'results.json',outcome)
 boards={}
 for f in sorted((D/'board').glob('*/terminal-board.json')):
  boards[f.parent.name]=load(f)
 write(EV/'board-terminal.json',boards)
 free=shutil.disk_usage('/home').free
 lines=[marker,'','首次部署的工具退出回执见上文。恢复后改用板上 SHA-256 比对，下面给出本轮最终封口数据。','',f'{nowstr}。{reason}','',f"已核验 {outcome['verified']} 个正式区块，完整 Williams 周期 {outcome['cycles']} 个，分析纳入 {outcome['analyzed']} 个区块。正式技术失败轮数 {outcome['retries']}。",'']
 qualification=D/'board/qualification.json'
 if qualification.is_file():
  audit={case:[{k:r.get(k) for k in ('tag','arm','settings','ok','app_status','private_efl','system_efl','cross_install_efl')} for r in attempts] for case,attempts in load(qualification).items()}
  write(EV/'qualification-outcomes.json',audit)
 if sc:
  lines+=['训练场景为 '+', '.join(sc['train'])+'。留出场景为 '+', '.join(sc['hold'])+'。','',f"逐场景系统 EFL 路径数为 { {k:len(v) for k,v in sc['system_efl'].items()} }。逐对象路径和 SHA 见 [模块记录](evidence/efl-e2-formal-20261204/scenes.json)。",'']
 else:lines+=['八场景及逐臂模块一致性尚未核验。','']
 if aa:
  lines+=['| 场景 | A/A 配对对数方差 | 每轮耗时中位数（秒） |','| --- | ---: | ---: |',*[f"| {k} | {v['paired_log_variance']:.7g} | {v['round_median_seconds']:.2f} |" for k,v in aa['scenes'].items()],'',f"主终点 A/A 配对对数方差 {aa['primary_paired_log_variance']:.7g}。区块数 N = {sched.get('N','未登记')}。",'']
 else:lines+=['A/A 方差和样本量 N 未确定。','']
 if lis:lines+=['列表覆盖字节数为 '+str(lis['totals'])+'。','']
 else:lines+=['OF-1、OF-ALL、TLM-ALL 列表覆盖字节数未完成。','']
 if outcome['estimates']:
  lines+=['| 终点 | 对比 | 耗时变化 | 98.3333% 同时区间 | 判定 |','| --- | --- | ---: | --- | --- |']
  for k,table in outcome['estimates'].items():
   for pair,res in table.items():
    ci='—' if res['ci'] is None else '[%+.3f%%, %+.3f%%]'%tuple(res['ci'])
    lines.append(f"| {k} | {pair} | {res['estimate']:+.3f}% | {ci} | {res['judgment']} |")
  lines+=['','[逐库尺寸及布局](evidence/efl-e2-formal-20261204/arm-gates-host.json) · [稳态后逐库驻留页中位数及各项结果](evidence/efl-e2-formal-20261204/results.json)','']
 else:lines+=['TLM-ALL / OF-1、TLM-ALL / OF-ALL、OF-ALL / OF-1 均无可分析的完整周期。留出场景、稳态与驻留页亦无正式估计。','']
 hostfile=EV/'arm-gates-host.json'
 if hostfile.exists():
  lines+=['','| 臂 | 76 项 ELF 文件字节 | .text 字节总计 | 私有 ELF 稳态后驻留页数（逐库中位数之和） |','| --- | ---: | ---: | ---: |']
  for arm,info in load(hostfile).items():
   values=list(info['providers'].values());pages=outcome.get('resident',{}).get(arm)
   lines.append(f"| {arm} | {sum(r['file_bytes'] for r in values):,} | {sum(r['text_bytes'] for r in values):,} | {sum(pages.values()) if pages else '未测'} |")
  lines.append('')
 lines+=[f'主机 /home 可用 {free/2**30:.2f} GiB。']
 if boards:
  last=max(boards.values(),key=lambda x:x['time']);q=last['final'];lines+=[f"最后板上收据的 /opt 可用 {q['free_bytes']/2**20:.2f} MiB，剩余 {q['free_inodes']:,} 个 inode。[各次板锁内的起止值](evidence/efl-e2-formal-20261204/board-terminal.json)"]
 else:lines+=['板锁内尚无本轮终态容量回执。']
 lines+=['','P 族按 PM 裁定在 2026-12-05 05:20:32 PST 入场窗口截止时记为未执行，正式区块 0/72。S5-REF 与 P-DEF 继续保留。']
 final.write_text(prior+'\n'+'\n'.join(lines)+'\n')
