from host import *
from collections import defaultdict,Counter
from bisect import bisect_right
import sys
sys.path.insert(0,str(WT/'docs/workflow/m6/evidence/l3-poc-20261203/controller'))
sys.path.insert(0,str(W/'temp/m6-a3-20261204/code'))
sys.path.insert(0,str(E1/'src'))
from chromium_cluster import Clustering
from a3_temporal import proftext,normalized
from trace import read_trace
class Functions:
 def __init__(self,path):
  by_name=defaultdict(set);by_addr=defaultdict(set)
  for line in subprocess.check_output(['readelf','-sW',path],text=True).splitlines():
   s=line.split()
   if len(s)<8 or s[3]!='FUNC' or not s[6].isdigit() or not int(s[2],0):continue
   name=s[7].split('@')[0];addr=int(s[1],16)&~1;size=int(s[2],0)
   by_addr[addr].add((name,size));by_name[name].add((addr,size))
  self.rows=by_addr;self.starts=sorted(by_addr);self.names={n:next(iter(v)) for n,v in by_name.items() if len(v)==1}
  self.choices=defaultdict(set)
  for name in self.names:self.choices[normalized(name)].add(name)
 def lookup(self,pc):
  i=bisect_right(self.starts,pc)-1
  if i<0:return set()
  a=self.starts[i]
  return {name for name,size in self.rows[a] if pc<a+size}
 def project(self,n):
  if n in self.names:return n
  options=self.choices[normalized(n)]
  return next(iter(options)) if len(options)==1 else None
def union_bytes(intervals):
 total=0;end=-1
 for a,b in sorted(intervals):
  total+=max(0,b-max(end,a));end=max(b,end)
 return total
def make_lists():
 scenes=load(EV/'scenes.json');training=load(EV/'training.json')
 assert list(training)==scenes['train'] and not set(training)&set(scenes['hold'])
 sources=load(E1/'board/CE-manifest.json')['libraries'];ids={v['build_id']:k for k,v in sources.items()}
 targets=load(D/'host/provider-targets.json')
 tracefiles=[];providers=set()
 for case,info in training.items():
  for r in info['runs']:
   for p in r['pids']:
    f=D/'board/prep/rounds'/r['tag']/p['name'];assert sha(f)==p['sha256']
    j=read_trace(f);assert not j['incomplete'] and not j['dropped']
    tracefiles.append((case,r['tag'],p['name'],j['rows']))
    providers.update(ids[x['build_id']] for x in j['rows'])
 lists={k:{} for k in ARMS[1:]};summ={};out=D/'host/lists';out.mkdir(exist_ok=True)
 for n in sorted(targets):
  traces=[];stats=Counter();strings={}
  folder=out/dirkey(n);folder.mkdir(exist_ok=True)
  if n in providers:
   ce=Functions(E1/'board/CE'/n.removeprefix('/usr/'));rel=Functions(B/targets[n])
   for case,tag,pid,rows in tracefiles:
    sequence={}
    for r in rows:
     if ids[r['build_id']]!=n:continue
     hits=ce.lookup((r['relative_lr']&~1)-1)
     if len(hits)!=1:stats['ambiguous' if hits else 'unknown']+=1;continue
     name=next(iter(hits));release=rel.project(name)
     if not release:stats['unmatched_release']+=1;continue
     strings[name]=release;sequence[name]=None;stats['bound']+=1
    if sequence:traces.append((case,list(sequence)))
  for arm in lists:
   runs=[s for case,s in traces if arm!='OF-1' or case=='Button']
   order=[]
   if runs:
    if arm=='TLM-ALL':
     # The LLVM ordering operates in the release IR naming domain.
     projected=[list(dict.fromkeys(strings[n] for n in r)) for r in runs]
     (folder/'traces.txt').write_text(proftext(projected))
     base='/var/tmp/lists/'+dirkey(n)+'/'
     box(['llvm-profdata','merge','--num-threads=1','--temporal-profile-trace-reservoir-size='+str(len(runs)),base+'traces.txt','-o',base+'temporal.profdata'])
     box(['llvm-profdata','order',base+'temporal.profdata','-o',base+'llvm-order.txt'])
     order=[s.strip() for s in (folder/'llvm-order.txt').read_text().splitlines() if s.strip() and not s.lstrip().startswith('#')]
     traced=set().union(*map(set,projected))
     if not set(order)<=traced:raise RuntimeError('llvm-profdata emitted unknown provider names '+n)
     stats['temporal_names_not_ordered']=len(traced-set(order))
    else:
     merged=Clustering.ClusteredSymbolLists(runs,None)
     # Chromium can omit isolated symbols. Keep first-seen residuals as in the
     # published implementation only if the published routine itself emits them.
     order=list(dict.fromkeys(strings[k] for k in merged))
   assert len(order)==len(set(order));lists[arm][n]=order
   file=folder/(arm+'.txt');file.write_text(''.join(k+'\n' for k in order))
   spans=[(a,a+s) for name in order for a,s in [rel.names[name]]]
   summ.setdefault(n,dict(binding=dict(stats),runs=len(traces),arms={} ))['arms'][arm]=dict(names=len(order),bytes=union_bytes(spans),sha256=sha(file))
  if (folder/'temporal.profdata').exists():summ[n]['profile_sha256']=sha(folder/'temporal.profdata')
 for arm,providers in lists.items():
  outfile=EV/'symbol-lists'/(arm+'.tsv');outfile.parent.mkdir(exist_ok=True)
  with outfile.open('w') as stream:
   stream.write('provider\tordinal\tsymbol\n')
   for n,names in providers.items():
    for i,name in enumerate(names):stream.write(f'{n}\t{i+1}\t{name}\n')
 write(D/'host/lists.json',lists)
 families=defaultdict(lambda:{a:0 for a in lists})
 for n,provider in summ.items():
  component=n.removeprefix('/usr/lib/').removeprefix('lib')
  family=next((k for k in ('elementary','evas','ecore') if component.startswith(k)),'other')
  for a in lists:families[family][a]+=provider['arms'][a]['bytes']
 if any(families[k][arm]<=0 for k in ('elementary','evas','ecore') for arm in lists):raise RuntimeError('one of the three required library families lacks a resolvable list')
 write(EV/'lists.json',dict(providers=summ,families=dict(families),totals={arm:sum(v['arms'][arm]['bytes'] for v in summ.values()) for arm in lists}))
if __name__=='__main__':
 with host():make_lists()
