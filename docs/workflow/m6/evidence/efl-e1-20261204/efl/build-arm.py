from pathlib import Path
import os,sys,fcntl,time,shutil,re,json,subprocess
from datetime import datetime
here=Path(__file__).resolve().parent
d=here.parent
root=d.parents[1]
e0=root/'temp/efl-build-env-20261204'
def now():return datetime.now().astimezone().isoformat()
def stage(name):
 p=here/'progress.tmp';p.write_text(json.dumps(dict(stage=name,time=now())));p.replace(here/'progress.json')
def main():
 stage('waiting for exclusive host build lock')
 lock=(root/'temp/host-gbs.lock').open('r')
 while True:
  fcntl.flock(lock,fcntl.LOCK_EX)
  cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::')[1].lstrip('/')
  mem=int(re.search(r'MemAvailable:\s+(\d+)',Path('/proc/meminfo').read_text())[1])*1024
  for folder in (cg,*cg.parents):
   if (folder/'memory.max').exists() and (v:=(folder/'memory.max').read_text().strip())!='max':
    mem=min(mem,int(v)-int((folder/'memory.current').read_text()))
  psi=float(re.search(r'full .*?avg60=([\d.]+)',Path('/proc/pressure/io').read_text())[1])
  if mem>=10*2**30 and psi<=20 and shutil.disk_usage(d).free>=50*2**30:break
  fcntl.flock(lock,fcntl.LOCK_UN);time.sleep(10)
 print('lock admission',now(),mem,psi,flush=True)
 src=d/'src';run=subprocess.run
 top=here/'top'
 for n in ('BUILD','BUILDROOT','SRPMS','SOURCES','SPECS','RPMS'): (top/n).mkdir(parents=True,exist_ok=True)
 for n in ('tmp','var-tmp'): (here/n).mkdir(exist_ok=True)
 for f in (e0/'prepared-sources').iterdir():
  if f.name!='efl.spec' and not (top/'SOURCES'/f.name).exists():os.link(f,top/'SOURCES'/f.name)
 for n in ('entry.c','provider.inc','fixture.c'):shutil.copyfile(src/n,top/'SOURCES'/n)
 source=(e0/'prepared-sources/efl.spec').read_text()
 flags='/home/abuild/rpmbuild/SOURCES'
 spec=source.replace('meson setup '+chr(92),'export LD_LIBRARY_PATH='+flags+'\nexport CFLAGS="$CFLAGS -finstrument-function-entry-bare"\nexport CXXFLAGS="$CXXFLAGS -finstrument-function-entry-bare"\nexport LDFLAGS="$LDFLAGS -L'+flags+' -Wl,-rpath-link,'+flags+' -lm6_e1_entry"\nmeson setup '+chr(92)).replace('%install\n','%install\nexport LD_LIBRARY_PATH='+flags+'\n')
 (top/'SPECS/efl.spec').write_text(spec)
 base=Path(json.loads((root/'temp/m6-p-reference-20261203/evidence/reference-inputs.json').read_text())['read_only_sysroot'])
 sandbox=['bwrap','--unshare-user','--uid','1000','--gid','1000','--unshare-pid','--unshare-net','--die-with-parent','--clearenv']
 for k,v in dict(PATH='/usr/local/bin:/usr/bin:/bin',HOME='/home/abuild',USER='abuild',LOGNAME='abuild',TZ='UTC',SHELL='/bin/bash').items():sandbox.extend(['--setenv',k,v])
 sandbox+=['--ro-bind',str(e0/'materialized4'),'/','--ro-bind',str(base/'emul'),'/emul','--proc','/proc','--dev','/dev','--bind',str(top),'/home/abuild/rpmbuild','--bind',str(here/'tmp'),'/tmp','--bind',str(here/'var-tmp'),'/var/tmp','--chdir','/home/abuild','--']
 (here/'sandbox.json').write_text(json.dumps(sandbox))
 stage('ARM shared recorder')
 run(sandbox+['clang','-mthumb','-O2','-fPIC','-shared','-Wl,-soname,libm6_e1_entry.so','-Wl,--build-id=sha1',flags+'/entry.c','-ldl','-pthread','-o',flags+'/libm6_e1_entry.so'],check=True)
 stage('ARM runtime fixture')
 run(sandbox+['clang','-O1','-mthumb','-finstrument-function-entry-bare','-Wl,--build-id=sha1',flags+'/fixture.c','-L'+flags,'-lm6_e1_entry','-pthread','-o',flags+'/fixture'],check=True)
 run([sys.executable,'-B',str(src/'test_trace.py'),str(here/'sandbox.json'),str(here/'tmp')],check=True)
 stage('instrumented EFL rpmbuild')
 with (here/'rpmbuild.log').open('w') as log:run(sandbox+['rpmbuild','--target=armv7l-tizen-linux','--define','_smp_mflags -j2','--define','_srcdefattr (-,root,root)','--nosignature','-ba','/home/abuild/rpmbuild/SPECS/efl.spec'],stdout=log,stderr=subprocess.STDOUT,check=True)
 stage('build complete')
main()
