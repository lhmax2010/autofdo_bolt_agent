from boardio import *
from statistics import mean,variance,median
import math
def acceptable(r):return r['ok']
def cache_sync(b,arm):
 b.rpc('cd '+q(b.path+'/'+arm)+' && '+q(b.path+'/sync-private')+' $(find lib -type f)')
def train_metrics(b,r,providers):
 out=b.local/'rounds'/r['tag'];seen=set();pids=[]
 for f in out.glob('*.e1'):
  t=read_trace(f)
  if t['incomplete'] or t['dropped'] or t['count']!=len(t['rows']):raise Stop('incomplete training journal '+r['tag'])
  entries=[(row['build_id'],row['relative_lr']) for row in t['rows']]
  if not entries or any(i not in providers or lr%2 for i,lr in entries) or len(set(entries))!=len(entries):raise Stop('unattributed or duplicate training PC')
  seen.update(entries);pids.append(dict(name=f.name,sha256=sha(f),entries=len(entries)))
 if not pids:raise Stop('entry recorder produced no trace')
 return seen,pids
def prepare(b):
 for name,arm in [('AA','DEF'),('AB','DEF'),('CE','CE')]:b.deploy(name,arm)
 b.helper('sync-private',E1/'efl/frame/sync-private')
 for arm in ('AA','AB','CE'):cache_sync(b,arm)
 b.helper('steady',D/'host/steady')
 selected={};check={};settings='private'
 for index,(case,window) in enumerate(candidates().items()):
  trials=[]
  for options in (['private','baseline'] if not selected else [settings]):
   stable=True;these=[]
   for arm in ('AA','CE'):
    for attempt in (1,2):
     progress('qualifying scene',round=case+' '+arm+' '+str(attempt))
     r=b.round(f'qual-{index}-{options}-{arm}-{attempt}',arm,case,window,settings=options)
     trials.append(r);these.append(r)
     if not acceptable(r):stable=False;break
    if not stable:break
   if stable and len({tuple(r['system_efl']) for r in these})==1:
    selected[case]=window;settings=options;break
  check[case]=trials
  write(D/'board/qualification.json',check)
  if len(selected)==8:break
 if len(selected)<8:raise Stop('fewer than eight stable scenes across both builds')
 # Preserve the two preselected holdouts when possible. Replacements use the
 # next qualified case without using any formal timings.
 hold=[k for k in HOLD if k in selected]
 for k in reversed(list(selected)):
  if len(hold)>=2:break
  if k not in hold:hold.insert(0,k)
 train=[k for k in selected if k not in hold]
 assert train[0]=='Button' and len(train)==6 and len(hold)==2
 scene_baseline={}
 for case in selected:
  good=[r for r in check[case] if r['ok'] and r['settings']==settings]
  scene_baseline[case]=good[-1]['system_efl']
 system=sorted({n for paths in scene_baseline.values() for n in paths})
 hashes=b.rpc('sha256sum -- '+' '.join(q(n) for n in system)).splitlines() if system else []
 write(EV/'scenes.json',dict(selected=selected,train=train,hold=hold,settings=settings,system_efl=scene_baseline,system_sha256=hashes))
 aa=[];steady=[];timeouts=[];oracle=None
 # Each virtual session opens each physical placement for a two-arm AB/BA
 # cycle. The two labels exchange physical paths at the second placement.
 for block in range(8):
  sess=block//4;position=(block//2)%2;reverse=block%2
  order=['AA','AB'][::(-1 if reverse else 1)]
  arm_name={k:order[j^position] for j,k in enumerate(order)}
  scenes=list(selected);scenes=scenes[block%8:]+scenes[:block%8]
  for idx,arm in enumerate(order):
   for j,case in enumerate(scenes):
    for attempt in (1,2):
     progress('A/A cold first frame',block=block+1,round=f'{arm} {case}')
     r=b.round(f'aa-{block}-{idx}-{j}-{attempt}',arm_name[arm],case,selected[case],cold=True,settings=settings)
     if r['ok'] and r['system_efl']==scene_baseline[case]:break
     timeouts.append(dict(block=block,case=case,arm=arm,tag=r['tag'],status=r['app_status']))
    else:raise Stop('A/A cold or first frame repeatedly failed '+case)
    aa.append(dict(block=block,session=sess,placement=position,label=arm,position=idx,scene=case,elapsed_ns=r['elapsed_ns'],wall_seconds=r['wall_seconds'],tag=r['tag']))
   rt=b.round(f'aa-steady-{block}-{idx}',arm_name[arm],'steady','',mode='steady',settings=settings)
   if not rt['ok']:raise Stop('steady qualification failed')
   if oracle is None:oracle=rt['oracle']
   if oracle!=rt['oracle']:raise Stop('steady pixel oracle mismatch')
   steady.append(dict(block=block,label=arm,elapsed_ns=rt['elapsed_ns'],oracle=oracle))
  write(D/'board/aa.json',aa);write(D/'board/aa-steady.json',steady)
 table={}
 all_deltas={}
 for case in selected:
  deltas=[];durations=[];cost=[]
  for block in range(8):
   rows={r['label']:r for r in aa if r['block']==block and r['scene']==case}
   deltas.append(math.log(rows['AA']['elapsed_ns']/rows['AB']['elapsed_ns']))
   durations.extend([math.log(r['elapsed_ns']) for r in rows.values()]);cost.extend([r['wall_seconds'] for r in rows.values()])
  all_deltas[case]=deltas
  med=median(durations);mad=median(abs(v-med) for v in durations)
  table[case]=dict(paired_log_variance=variance(deltas),log_time_variance=variance(durations),round_median_seconds=median(cost),outliers_mad=sum(abs(v-med)>3*1.4826*mad for v in durations) if mad>0 else None)
 primary=[mean(all_deltas[k][i] for k in train) for i in range(8)]
 write(EV/'aa.json',dict(scenes=table,blocks=8,cycles=4,technical= ctimeout(timeouts),primary_paired_log_variance=variance(primary),steady_pixel_oracle=oracle,steady_paired_log_variance=variance([math.log(steady[i]['elapsed_ns']/steady[i+1]['elapsed_ns'])*(1 if steady[i]['label']=='AA' else -1) for i in range(0,len(steady),2)])))
 ids={v['build_id'] for v in load(E1/'board/CE-manifest.json')['libraries'].values()};summary={}
 for n,case in enumerate(train):
  covers=[];runs=[]
  for i in range(3):
   progress('C_E first-entry collection',round=f'{case} {i+1}')
   r=b.round(f'train-{n}-{i}','CE',case,selected[case],trace=True,settings=settings)
   if not r['ok'] or r['system_efl']!=scene_baseline[case]:raise Stop('training frame or module identity failed '+case)
   seen,pids=train_metrics(b,r,ids);covers.append(seen);runs.append(dict(tag=r['tag'],pids=pids,distinct=len(seen)))
  summary[case]=dict(runs=runs,union=len(set.union(*covers)),common=len(set.intersection(*covers)),pairwise_jaccard=[len(x&y)/len(x|y) for i,x in enumerate(covers) for y in covers[i+1:]])
  write(EV/'training.json',summary)
 write(D/'state/prep-passed.json',dict(at=now(),boot=b.boot))
def ctimeout(rows):return dict(failed_attempts=len(rows),timeouts=sum(r['status'] in (137,143) for r in rows),rows=rows)
if __name__=='__main__':
 while not (D/'host/steady-build.json').is_file():
  term=D/'host/steady-unit/terminal.json'
  if (term.exists() and load(term).get('exit_code')!=0) or time.time()>=CUT:raise Stop('steady host tool unavailable')
  time.sleep(3)
 disk()
 if time.time()>=CUT:raise Stop('preparation ended at cutoff before using the board')
 b=Board('prep')
 try:prepare(b)
 finally:b.close()
