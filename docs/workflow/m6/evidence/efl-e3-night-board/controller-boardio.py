from config import *
import base64,fcntl,io,re,shlex,subprocess,sys,tarfile,time
sys.path.insert(0,str(W/'temp/kernel-afdo-k0/k4c-20261204-final'))
import control
from control import SDB,check_listener
sys.path.insert(0,str(E1/'src'))
from read_frame import read as frame_read
from trace import read_trace
q=shlex.quote
class Stop(RuntimeError):pass
class RoundError(RuntimeError):pass
PREFIXES=('evas','ecore_evas','ecore_imf','ecore_wl2','edje','elementary','eina','ecore_buffer','emotion','ethumb','eeze','ector','ecore','efl')
manifest=load(E1/'board/DEF-manifest.json')['libraries']
TOPLEVEL={Path(x).name for x in manifest if Path(x).parent==Path('/usr/lib')}
def candidates():
 return {**CASES,'Check':'check','Radio':'radios','Box Vert':'box-vert','Table Homogeneous':'table2'}
class Board:
 def __init__(self,label,resume=False):
  fd=int(os.environ['E2_BOARD_FD'])
  assert os.path.samestat(os.fstat(fd),(W/'temp/board-rpi4.lock').stat())
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  self.label=label;self.local=D/'board'/label;self.local.mkdir(parents=True,exist_ok=True)
  check_listener(bind=control.listener is None)
  self.boot=self.identity()
  self.opening=self.space()
  existing=self.local/'ownership.json'
  if resume and existing.is_file():
   own=load(existing);self.path=own['path'];self.ino=own['owner_dev_inode']
   self.check_directory()
  else:
   assert not existing.exists()
   self.path=self.rpc('umask 077; mktemp -d /opt/afdo_agent/work/efl-e3-'+label+'-XXXXXX').strip()
   assert re.fullmatch(r'/opt/afdo_agent/work/efl-e3-[A-Za-z0-9-]+-[A-Za-z0-9]{6}',self.path)
   self.ino=self.rpc('stat -c "%u %d:%i" '+q(self.path)).strip()
   assert self.ino.startswith('5001 ')
   write(existing,dict(path=self.path,owner_dev_inode=self.ino,boot=self.boot,opening=self.opening))
  self.log=self.local/'events.jsonl'
 def event(self,**values):
  with self.log.open('a') as f:f.write(json.dumps(dict(at=now(),**values))+'\n')
 def call(self,cmd,timeout=120,stdin=None):
  check_listener()
  payload=None;framed=False
  if len(cmd.encode())>900:
   if stdin is not None:raise ValueError('multiple input streams')
   encoded=base64.b64encode(cmd.encode()+b'\n')
   parts=[encoded[i:i+512] for i in range(0,len(encoded),512)]
   payload=b'\n'.join(parts)+b'\n'
   cmd=f'stty -echo; echo E2_SCRIPT_BEGIN; set -o pipefail; head -n {len(parts)} | base64 -d | /bin/sh'
   framed=True
  r=subprocess.run(SDB+['shell',cmd],stdin=stdin,input=payload,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
  if r.returncode:raise Stop('SDB transport rc='+str(r.returncode)+' '+r.stderr.decode(errors='replace')[-320:])
  body=r.stdout.replace(b'\r\n',b'\n')
  if framed:
   header=b'E2_SCRIPT_BEGIN\n'
   if header not in body:raise Stop('long command framing failed')
   body=body.split(header,1)[1]
  return body
 def rpc(self,cmd,timeout=120):
  s=self.call('(\nset -o pipefail\n'+cmd+'\n); rc=$?; echo; echo E2_STATUS=$rc',timeout)
  m=re.search(rb'\nE2_STATUS=(\d+)\s*$',s)
  if not m or m[1]!=b'0':raise Stop('board command: '+cmd[:145]+' -> '+s[-850:].decode(errors='replace'))
  return s[:m.start()].decode()
 def identity(self):
  # The live K4c run writes release immediately after unlocking. An exit alone
  # cannot establish that its ordinary PLAT boot was restored.
  handoff=T/'kernel-afdo-k0/k4c-dec08-night'
  for _ in range(25):
   if (handoff/'release.json').is_file() and (handoff/'handoff-platform/passed.json').is_file():break
   time.sleep(.2)
  else:raise Stop('K4c verified PLAT handoff receipts missing')
  for attempt in range(2):
   try:
    data=self.rpc("id -u; tr -d '\\000' </proc/device-tree/serial-number; echo; sha256sum /sys/kernel/notes; cat /proc/sys/kernel/random/boot_id").splitlines()
    break
   except Stop as error:
    if attempt or not re.search(r'offline|not found|disconnected|closed|no device',str(error),re.I):raise
    check_listener()
    subprocess.run(['sdb','connect',SDB[2]],capture_output=True,timeout=20)
    time.sleep(2)
  if len(data)!=4 or data[:3]!=['5001','100000004694d889','146a4e2d870f3f65fdc6c6f9ca738e3cabcb83bbf4dc6f96bbcdd18c6776ab35  /sys/kernel/notes']:raise Stop('PLAT board identity mismatch '+str(data))
  return data[-1]
 def check_directory(self):
  self.rpc('test ! -L '+q(self.path)+' && test "$(stat -c \'%u %d:%i\' '+q(self.path)+')" = '+q(self.ino))
 def space(self,require=True):
  vals=self.rpc("df -Pk /opt | tail -1 | awk '{print $4}'; df -Pi /opt | tail -1 | awk '{print $4}'").splitlines()
  s=dict(free_bytes=int(vals[0])*1024,free_inodes=int(vals[1]))
  if require and (s['free_bytes']<200*2**20 or s['free_inodes']<5000):raise Stop('board capacity '+str(s))
  return s
 def stream(self,remote_cmd,data,lines,timeout=180):
  check_listener()
  # Suppress PTY echo so the SDK cannot copy the entire encoded archive to the log.
  cmd=f'stty -echo; umask 077; set -o pipefail; head -n {lines} | base64 -d | '+remote_cmd+' && echo E2_STREAM_OK'
  with data.open('rb') as f, (self.local/'last-stream.log').open('wb') as out:
   r=subprocess.run(SDB+['shell',cmd],stdin=f,stdout=out,stderr=out,timeout=timeout)
  with (self.local/'last-stream.log').open('rb') as f:
   f.seek(max(0,os.fstat(f.fileno()).st_size-2048));tail=f.read()
  if r.returncode or b'E2_STREAM_OK' not in tail:raise Stop('private transfer failed '+str(r.returncode))
 def deploy(self,name,arm):
  assert re.fullmatch(r'[A-Z0-9-]+',name)
  sp=self.space()
  p=E1/'board' if arm in ('CE','DEF') else (D/'bundles' if (D/'bundles'/(arm+'-manifest.json')).exists() else E2/'host/bundles')
  man=load(p/(arm+'-manifest.json'))
  self.check_directory()
  dst=self.path+'/'+name
  if self.rpc('test -f '+q(dst+'/.verified')+' && echo yes || true').strip()=='yes':
   self.rpc('cd '+q(dst)+' && test "$(cat .verified)" = '+q(man['tar_sha256'])+' && sha256sum -c SHA256SUMS >/dev/null');return
  if sp['free_bytes']<2*man['tar_bytes']+20*2**20:raise Stop('cannot stage verified archive '+str(sp))
  self.rpc('mkdir -m 700 '+q(dst))
  self.stream('gzip -dc > '+q(dst+'/transfer.tar'),p/(arm+'.payload'),int((p/(arm+'.lines')).read_text()))
  self.rpc('cd '+q(dst)+' && test "$(sha256sum transfer.tar | cut -d\' \' -f1)" = '+q(man['tar_sha256'])+' && tar -xf transfer.tar && sha256sum -c SHA256SUMS >/dev/null && rm -- transfer.tar && printf %s '+q(man['tar_sha256'])+' >.verified',150)
  # This platform-provided theme module is absent from the E0 RPM set.
  addon='/usr/lib/edje/modules/feedback/v-1.25/module.so'
  rel=addon.removeprefix('/usr/')
  addon_sha=self.rpc('cd '+q(dst)+' && test -f '+q(addon)+' && test ! -e '+q(rel)+' && mkdir -p '+q(str(Path(rel).parent))+' && cp -- '+q(addon)+' '+q(rel)+ ' && sha256sum '+q(addon)+' '+q(rel)).strip().splitlines()
  if len(addon_sha)!=2 or addon_sha[0][:64]!=addon_sha[1][:64]:raise Stop('private platform module SHA mismatch')
  self.event(deployed=name,arm=arm,sha256=man['tar_sha256'],private_platform_module=addon,private_platform_sha256=addon_sha[0][:64])
 def helper(self,name,f):
  assert re.fullmatch('[a-z-]+',name)
  data=base64.b64encode(f.read_bytes()).decode()
  import tempfile
  with tempfile.NamedTemporaryFile(dir=D/'board',mode='w') as tmp:
   lines=[data[k:k+512] for k in range(0,len(data),512)];tmp.write('\n'.join(lines)+'\n');tmp.flush()
   self.stream('cat > '+q(self.path+'/'+name),Path(tmp.name),len(lines))
  self.rpc('cd '+q(self.path)+' && test "$(sha256sum '+name+' | cut -d\' \' -f1)" = '+sha(f)+' && chmod 700 '+name)
 def archive(self,logs,out):
  before=self.rpc('cd '+q(logs)+' && sha256sum -- *').splitlines()
  hashes={s[66:]:s[:64] for s in before}
  if not hashes or not all(re.fullmatch(r'[a-zA-Z0-9_.-]+',n) and re.fullmatch(r'[0-9a-f]{64}',h) for n,h in hashes.items()):raise Stop('unrecognized receipt filenames')
  wire=self.call('set -o pipefail; cd '+q(logs)+' && tar -cf - -- * | gzip -1c | base64 && echo E2_DATA_END').splitlines()
  if not wire or wire[-1]!=b'E2_DATA_END':raise Stop('incomplete receipt stream')
  dest=out/'receipts.tar.gz';dest.write_bytes(base64.b64decode(b''.join(wire[:-1]),validate=True))
  with tarfile.open(dest,'r:gz') as t:
   ms=t.getmembers()
   assert len(ms)==len(hashes) and {m.name for m in ms}==set(hashes)
   for m in ms:
    assert m.isfile()
    data=t.extractfile(m).read()
    assert hashlib.sha256(data).hexdigest()==hashes[m.name],m.name
    if m.name in ('frame','maps','steady','capacity','platform','state','cold','status','app.log') or m.name.endswith('.e1'):
     (out/m.name).write_bytes(data)
  if self.rpc('cd '+q(logs)+' && sha256sum -- *').splitlines()!=before:raise Stop('board receipts changed during verification')
  return dict(archive_sha256=sha(dest),members=hashes)
 def round(self,tag,arm,scene,window,mode='frame',cold=False,trace=False,settings='private'):
  if time.time()>=CUT:raise Stop('03:00 PST cutoff reached before launch')
  if not re.fullmatch('[A-Za-z0-9-]+',tag):raise ValueError(tag)
  out=self.local/'rounds'/tag;out.mkdir(exist_ok=False,parents=True)
  top=self.path; dst=top+'/'+arm;run=top+'/r-'+tag;logs=run+'/logs'
  start=time.monotonic();disk()
  cmd=f'''set -eu
cd {q(dst)}
test -f .verified
mkdir -m 700 {q(run)}
mkdir -m 700 {q(logs)} {q(run)}/home {q(run)}/cache {q(run)}/config {q(run)}/data
export HOME={q(run)}/home XDG_CACHE_HOME={q(run)}/cache XDG_CONFIG_HOME={q(run)}/config XDG_DATA_HOME={q(run)}/data
export LD_LIBRARY_PATH="$PWD/lib" XDG_RUNTIME_DIR=/run WAYLAND_DISPLAY=wayland-0 ELM_ENGINE=wayland_egl
L={q(logs)}
'''
  if settings=='private':
   for var,package in [('EVAS','evas'),('ELM','elementary'),('ECORE_IMF','ecore_imf')]:
    cmd+=f'export {var}_PREFIX=/usr {var}_LIB_DIR="$PWD/lib" {var}_DATA_DIR=/usr/share/{package} {var}_LOCALE_DIR=/usr/share/locale\n'
   cmd+='export ECORE_WL2_SURFACE_MODULE_DIR="$PWD/lib/ecore_wl2/engines"\n'
  if trace:cmd+='export M6_E1_TRACE_DIR="$L"\n'
  cmd+='export M6_E1_MAPS="$L/maps"\n'
  if cold:
   cmd+='''for f in $(find lib -type f); do
 ./m6-cache cold "$f" | sed -n 1p | sed "s|^|$f |" >> "$L/cold"
done
'''
  cmd+='''kb=$(df -Pk /opt | tail -1 | awk '{print $4}')
ino=$(df -Pi /opt | tail -1 | awk '{print $4}')
printf '%s %s\\n' "$kb" "$ino" >"$L/capacity"
status=125
ra=$(cat /sys/block/mmcblk0/queue/read_ahead_kb)
gov=$(cat /sys/devices/system/cpu/cpu3/cpufreq/scaling_governor)
fa=unreadable
if test -r /sys/kernel/debug/fault_around_bytes; then fa=$(cat /sys/kernel/debug/fault_around_bytes); fi
printf '%s %s %s\\n' "$ra" "$gov" "$fa" >"$L/platform"
if [ "$ra" = 128 ] && [ "$gov" = schedutil ] && { [ "$fa" = unreadable ] || [ "$fa" = 4096 ]; } && [ "$kb" -ge 204800 ] && [ "$ino" -ge 5000 ]; then
'''
  if cold:cmd+='if awk \'!/ resident=0 / {bad=1} END {exit (bad || NR==0)}\' "$L/cold"; then\n'
  if mode=='frame':cmd+=' ./frame-exec "$L/frame" "$PWD/frame-shim.so" '+q(window)+' /usr/bin/elementary_test -to '+q(scene)+' >"$L/app.log" 2>&1 &\n'
  else:cmd+=' '+q(top+'/steady')+' >"$L/steady" 2>"$L/app.log" &\n'
  cmd+=' app=$!\n'
  probe=mode=='steady' and tag.startswith('qual-steady-')
  if probe:
   # Only qualification runs sample the renderer's maps, outside A/A and formal runs.
   cmd+=''' (
     for delay in $(seq 1 100); do
       children=$(cat "/proc/$app/task/$app/children" 2>/dev/null) || children=$(ps -eo pid,ppid | awk -v p="$app" '$2==p {print $1}')
       for pid in $children; do
         if cat "/proc/$pid/maps" > "$L/maps.tmp" 2>/dev/null && grep -q '/lib/libevas.so' "$L/maps.tmp"; then
           cp "$L/maps.tmp" "$L/maps"
           if grep -q '/engines/buffer/' "$L/maps.tmp"; then break 2; fi
         fi
       done
       sleep 0.02
     done
     rm -f -- "$L/maps.tmp"
   ) >/dev/null 2>&1 &
   e3_probe=$!
'''
  cmd+=''' (sleep 60; kill -TERM "$app" 2>/dev/null; sleep 2; kill -KILL "$app" 2>/dev/null) >/dev/null 2>&1 &
 watch=$!
 set +e
 wait "$app"; status=$?
 kill "$watch" 2>/dev/null; wait "$watch" 2>/dev/null
 set -e
'''
  if probe:cmd+='wait "$e3_probe" || true\n'
  if cold:cmd+='else status=124; fi\n'
  cmd+='fi\nprintf "%s\\n" "$status" >"$L/status"\n'
  if mode=='steady':cmd+='for f in $(find lib -type f); do ./m6-cache state "$f" | sed -n 1p | sed "s|^|$f |" >> "$L/state"; done\n'
  self.rpc(cmd,125)
  archive=self.archive(logs,out)
  cleanup=self.rpc('cd '+q(top)+' && test ! -L '+q(run)+' && test "$(stat -c %u '+q(run)+')" = 5001 && find '+q(run)+' -xdev -depth -delete && test ! -e '+q(run)+' && echo verified')
  assert cleanup.strip()=='verified'
  kb,ino=map(int,(out/'capacity').read_text().split())
  status=int((out/'status').read_text().strip())
  result=dict(tag=tag,arm=arm,scene=scene,mode=mode,archive=archive,app_status=status,board_kib=kb,board_inodes=ino,wall_seconds=time.monotonic()-start,settings=settings)
  if cold:
   lines=(out/'cold').read_text().splitlines()
   result['cold_zero']=bool(lines) and all(re.search(r' pages=[1-9][0-9]* resident=0 ',line) for line in lines)
   result['cold_count']=len(lines)
  if cold:
   expected={p.removeprefix('/usr/') for p in manifest}|{'lib/edje/modules/feedback/v-1.25/module.so'}
   if arm=='CE':expected.add('lib/libm6_e1_entry.so')
   result['cold_zero'] &= {line.split()[0] for line in lines}==expected
  if status==0 and mode=='frame':
   try:result['elapsed_ns']=frame_read(out/'frame',status)['elapsed_ns']
   except (ValueError,OSError):pass
  if status==0 and (mode=='frame' or probe):
   if (out/'maps').exists():
    paths={l.split(None,5)[5].strip() for l in (out/'maps').read_text().splitlines() if len(l.split(None,5))==6}
    result['private_efl']=sorted(n[len(dst+'/lib/'):] for n in paths if n.startswith(dst+'/lib/'))
    result['cross_install_efl']=sorted(n for n in paths if n.startswith('/opt/afdo_agent/') and '/lib/' in n and not n.startswith(dst+'/lib/'))
    system=[]
    for path in paths:
     n='/usr'+path if path.startswith('/lib/') else path
     if not n.startswith('/usr/lib/'):continue
     if n in manifest or Path(n).name in TOPLEVEL or any(n.startswith('/usr/lib/'+prefix+'/') for prefix in PREFIXES):system.append(path)
    result['system_efl']=sorted(system)
  if status==0 and mode=='steady':
   content=(out/'steady').read_text()
   m=re.fullmatch(r'RENDER warm=120 frames=960 elapsed_ns=(\d+) pixel_fnv=([a-f0-9]{8})\s+PMU cycles=(\d+) instructions=(\d+) cycles_enabled_ns=(\d+) cycles_running_ns=(\d+) instructions_enabled_ns=(\d+) instructions_running_ns=(\d+)\s*',content)
   if m and all(int(m[k])>0 for k in (1,3,4,5,6,7,8)) and m[5]==m[6] and m[7]==m[8]:
    result.update(elapsed_ns=int(m[1]),oracle=m[2],cycles=int(m[3]),instructions=int(m[4]))
  result['ok']=status==0 and result.get('elapsed_ns',0)>0 and (mode!='frame' or (bool(result.get('private_efl')) and not result.get('cross_install_efl'))) and (not cold or result['cold_zero'])
  write(out/'result.json',result)
  pf=(out/'platform').read_text().split()
  if pf not in (['128','schedutil','4096'],['128','schedutil','unreadable']):raise Stop('platform assertion '+str(pf))
  if kb<204800 or ino<5000:raise Stop('prelaunch board capacity failed '+str((kb,ino)))
  return result
 def close(self,verified=True):
  self.check_directory()
  remains=self.rpc('cd '+q(self.path)+" && find . -maxdepth 1 -type d -name 'r-*' -print").splitlines()
  for rel in remains:
   if not re.fullmatch(r'\./r-[A-Za-z0-9-]+',rel):raise Stop('unexpected residual receipt path '+rel)
   rd=self.path+'/'+rel[2:];logs=rd+'/logs'
   scan=self.rpc('test ! -L '+q(rd)+' && test "$(stat -c %u '+q(rd)+')" = 5001 && if test -d '+q(logs)+'; then find '+q(logs)+' -mindepth 1 -maxdepth 1 | wc -l; else echo 0; fi').strip()
   if int(scan):
    out=self.local/'recovered'/rel[2:];out.mkdir(parents=True,exist_ok=True)
    proof=self.archive(logs,out);write(out/'recovered.json',proof)
   self.rpc('find '+q(rd)+' -xdev -depth -delete && test ! -e '+q(rd))
  remains=self.rpc('cd '+q(self.path)+" && find . -maxdepth 1 -type d -name 'r-*' -print").splitlines()
  if verified and not remains:
   self.rpc('find '+q(self.path)+' -xdev -depth -delete && test ! -e '+q(self.path))
  write(self.local/'terminal-board.json',dict(time=now(),path=self.path,removed=bool(verified and not remains),retained_rounds=remains,initial=self.opening,final=self.space(False),boot=self.boot))
