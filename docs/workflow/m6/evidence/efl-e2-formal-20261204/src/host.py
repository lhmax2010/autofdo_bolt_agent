from config import *
import fcntl,re,time,subprocess,shlex,contextlib
@contextlib.contextmanager
def host():
 with (W/'temp/host-gbs.lock').open('r') as lock:
  while True:
   fcntl.flock(lock,fcntl.LOCK_EX)
   disk()
   cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::')[-1].lstrip('/')
   mem=int(re.search(r'MemAvailable:\s+(\d+)',Path('/proc/meminfo').read_text())[1])*1024
   for v in (cg,*cg.parents):
    if (v/'memory.max').exists() and (mx:=(v/'memory.max').read_text().strip())!='max':mem=min(mem,int(mx)-int((v/'memory.current').read_text()))
   psi=float(re.search(r'full .*?avg60=([\d.]+)',Path('/proc/pressure/io').read_text())[1])
   if mem>=10*2**30 and psi<=20:break
   fcntl.flock(lock,fcntl.LOCK_UN);time.sleep(10)
  yield
def box(argv):
 base=load(E1/'efl/frame/sandbox.json')
 base[base.index('/mnt')-1]=str(D/'code')
 base[base.index('/var/tmp')-1]=str(D/'host')
 (D/'host/tmp').mkdir(exist_ok=True)
 base[base.index('/tmp')-1]=str(D/'host/tmp')
 return subprocess.check_output(base+argv,stderr=subprocess.PIPE)
def build_id(f):
 s=subprocess.check_output(['readelf','-nW',str(f)],text=True)
 return re.search(r'Build ID: (\w+)',s)[1]
def libraries():
 m=load(E1/'board/DEF-manifest.json')['libraries']
 targets=load(B/'meson-info/intro-targets.json')
 ids={}
 for t in targets:
  if t['type'] not in ('shared library','shared module'):continue
  for path in t['filename']:
   rel=path.split('/builddir/')[-1]
   if (B/rel).is_file():ids.setdefault(build_id(B/rel),[]).append(rel)
 result={}
 for n,row in m.items():
  paths=ids.get(row['build_id'],[])
  assert len(paths)==1,(n,row['build_id'],paths)
  result[n]=paths[0]
 return result
from functools import lru_cache
@lru_cache(maxsize=128)
def link_recipe(target):
 lines=(B/'build.ninja').read_text().splitlines()
 needle='build '+target+': '
 i=next(i for i,x in enumerate(lines) if x.startswith(needle))
 spec=lines[i][len(needle):].split(' |')[0].split()
 rule=spec[0].removesuffix('_RSP')
 assert rule in ('c_LINKER','cpp_LINKER'),(target,spec[0])
 args=[];ld=[]
 for line in lines[i+1:]:
  if not line.startswith(' '):break
  if line.startswith(' ARGS = '):args=shlex.split(line.split(' = ',1)[1].replace('$$','$'))
  if line.startswith(' LINK_ARGS = '):ld=shlex.split(line.split(' = ',1)[1].replace('$$','$'))
 assert ld and '-fuse-ld=lld' in ld
 return ('clang++' if rule=='cpp_LINKER' else 'clang'),args,spec[1:],ld
def dirkey(n):return n.removeprefix('/usr/lib/').replace('/','__')
def relink(n,target,arm,inputs=None):
 comp,flags,objs,ld=link_recipe(target)
 folder=D/'host'/arm/dirkey(n);folder.mkdir(parents=True,exist_ok=True)
 name='/var/tmp/'+arm+'/'+dirkey(n)
 extra=[] if not inputs else ['-Wl,--symbol-ordering-file='+name+'/symbols.txt']
 argv=[comp,*flags,'-o',name+'/linked.elf',*objs,*ld,*extra,'-Wl,-Map,'+name+'/link.map']
 # Use a response file for the compiler driver, preserving all argument values.
 (folder/'args.rsp').write_text('\n'.join('"'+x.replace('\\','\\\\').replace('"','\\"')+'"' for x in argv[1:])+'\n')
 if inputs:(folder/'symbols.txt').write_text('\n'.join(inputs)+'\n')
 try:box([comp,'@'+name+'/args.rsp'])
 except subprocess.CalledProcessError as err:
  (folder/'error.txt').write_bytes(err.stderr);raise
 return folder
def inputs_hash(target):
 comp,flags,objs,ld=link_recipe(target)
 paths=list(objs)+[x for x in ld if not x.startswith('-') and not x.startswith('/') and x.endswith(('.o','.a'))]
 return {n:sha(B/n) for n in paths}
