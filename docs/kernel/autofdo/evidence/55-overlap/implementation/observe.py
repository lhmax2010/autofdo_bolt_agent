"""Record host exposure and detect disruptions during the registered timing window."""
from contextlib import contextmanager
from datetime import datetime,timezone
from pathlib import Path
import os,time,threading,json,re,subprocess
from control import Stop, DEV
import uidrule
import fast_sdb

CLK=os.sysconf('SC_CLK_TCK')
BT=int(re.search(r'^btime (\d+)',Path('/proc/stat').read_text(),re.M)[1])
GROUP=Path('/proc/self/cgroup').read_bytes()
BUILD=re.compile(r'(?:gbs|rpmbuild|depanneur|make|gmake|ninja|cmake|(?:.*-)?(?:gcc|g\+\+|clang(?:\+\+)?|ld(?:\.lld)?)(?:-[0-9.]+)?|cc1(?:plus)?|rustc)')
live=None

def put(p,v):
    p.write_text(json.dumps(v,ensure_ascii=False)+'\n')
def emit(p,v):
    with p.open('a') as f:print(json.dumps(v,ensure_ascii=False),file=f)
def utc(t):
    return datetime.fromtimestamp(t,timezone.utc).isoformat()
def sockets():
    rows=[line.split() for line in Path('/proc/net/tcp').read_text().splitlines()[1:]]
    return sorted(row[9] for row in rows if row[2]=='1A6CA8C0:65F5' and row[3]=='01')
def targeted(args):
    if '-s' in args:
        i=args.index('-s')
        return i+1<len(args) and args[i+1]==DEV
    if 'connect' in args or 'disconnect' in args:
        return DEV in args or args[-1]=='disconnect'
    return any(x in args for x in ('root','reboot','kill-server','shell','push','pull','install','uninstall'))
def census():
    builds=[];others=[]
    for p in os.scandir('/proc'):
        if not p.name.isdigit():continue
        path=Path(p.path)
        try:
            parts=(path/'stat').read_text().rsplit(')',1)
            comm=parts[0].split('(',1)[1]; stat=parts[1].split()
            if stat[0] in ('Z','X') or not (comm=='sdb' or BUILD.fullmatch(comm)):continue
            if (path/'cgroup').read_bytes()==GROUP:continue
            args=os.fsdecode((path/'cmdline').read_bytes()).strip('\0').split('\0')
            if comm=='sdb' and not targeted(args[1:]):continue
            try:cwd=str((path/'cwd').readlink())
            except OSError:cwd='unavailable'
            data=dict(pid=int(p.name),comm=comm,cwd=cwd,start=BT+int(stat[19])/CLK,argv=args)
            (others if comm=='sdb' else builds).append(data)
        except (OSError,ValueError,IndexError):continue
    return builds,others
class Monitor:
    def __init__(self,d):
        self.d=d;self.last={};self.rows=[];self.error=None;self.lock=threading.RLock()
        self.timing=None;self.stop=threading.Event()
    def observe(self):
        start=time.time()
        builds,external=census()
        with self.lock:
            now=time.time();t=self.timing
            active={(p['pid'],p['start']):p for p in builds}
            for key,p in active.items():
                if key not in self.last:emit(self.d/'processes.jsonl',dict(event='observed',at=utc(now),**p))
            for key,p in self.last.items():
                if key not in active:emit(self.d/'processes.jsonl',dict(event='no_longer_observed',at=utc(now),pid=p['pid'],start=p['start']))
            self.last=active
            psi=float(re.search(r'^full .*?avg60=([\d.]+)',Path('/proc/pressure/io').read_text(),re.M)[1])
            emit(self.d/'load.jsonl',dict(at=utc(now),io_full_avg60=psi,load=os.getloadavg(),build_pids=[p['pid'] for p in builds],timing=str(t['path'].parent.name) if t else None))
            if t:
                if active:t['overlap']=True
                current=sockets()
                if current!=t['socket'] or not current:t['disruption']='SDB established transport changed'
                if external:t['disruption']='external SDB client addressed registered board or default transport'
                if external:emit(self.d/'target-access.jsonl',dict(at=utc(now),clients=[dict(pid=p['pid'],start=p['start'],cwd=p['cwd'],command=p['argv'][1:3]) for p in external]))
                t['samples']+=1
    def loop(self):
        try:
            while not self.stop.wait(1):self.observe()
        except BaseException as e:self.error=repr(e)
@contextmanager
def no_build(d,**kw):
    global live
    d.mkdir(parents=True,exist_ok=True)
    m=Monitor(d);live=m;m.observe()
    thread=threading.Thread(target=m.loop,daemon=True);thread.start()
    try:yield m
    finally:
        m.stop.set();thread.join();m.observe()
        put(d/'summary.json',dict(timing=m.rows,monitor_error=m.error,host_lock='not acquired',open_builds_at_end=[p['pid'] for p in m.last.values()]))
        live=None
        if m.error:raise Stop('host observation failed: '+m.error)
def guard_boot(d,monitor):
    if monitor.error:raise Stop('host observation failed: '+monitor.error)
@contextmanager
def measured_transport(path):
    m=live
    if m is None:raise Stop('no block monitor')
    with m.lock:
        row=dict(path=path,socket=sockets(),start=time.time(),samples=0,overlap=bool(m.last),disruption=None)
        m.timing=row
    try:
        m.observe()
        with fast_sdb.watch(m.observe):
            yield
    finally:
        m.observe()
        with m.lock:
            row['end']=time.time();m.timing=None
            output=dict(row,path=str(path),arm=path.parent.name)
            m.rows.append(output);put(path/'transport-observation.json',output)
        if m.error:raise Stop(m.error)
        if row['disruption']:raise uidrule.TimedChange(row['disruption'])
