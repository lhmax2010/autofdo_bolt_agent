from boardio import *
from contextlib import contextmanager
from statistics import mean,stdev,median
import math,random,traceback
from itertools import permutations
sys.path.insert(0,str(E2/'model'))
from afdo_wf.layout_inference import critical,launch_power
ARMS=['DEF','OF-ALL','TLM-ALL','BPM-ALL']; HOLD=['Calendar','Slider']
base=load(E2/'publication/evidence/efl-e2-formal-20261204/scenes.json')
STATE=D/'state';DOC=D/'publication';PUB=DOC/'evidence/efl-e4-board'
def platform(b):
    if b.identity()!=load(STATE/'open.json')['boot']:raise Stop('board boot identity changed')
    if b.rpc('cat /sys/block/mmcblk0/queue/read_ahead_kb; cat /sys/devices/system/cpu/cpu3/cpufreq/scaling_governor').splitlines()!=['128','schedutil']:raise Stop('PLAT assertions')
    for raw in base['system_sha256']:
        if b.rpc('sha256sum '+q(raw[66:])).strip()!=raw:raise Stop('system EFL module mismatch')
@contextmanager
def setup(label,arms):
    b=Board(label)
    try:
        platform(b)
        for name,arm in arms:b.deploy(name,arm)
        b.helper('sync-private',E1/'efl/frame/sync-private')
        for name,_ in arms:b.rpc('cd '+q(b.path+'/'+name)+' && '+q(b.path+'/sync-private')+' $(find lib -type f)')
        b.helper('steady',T/'efl-e3-host-20261208/output/steady/steady_pmu')
        yield b
    except TransportIncident:
        # During transport recovery no cleanup may reach an unverified device.
        # The next verified session drains this deployment via tidy().
        raise
    except BaseException:
        b.close()
        raise
    else:
        b.close()
def attempt_id():
    return str(time.time_ns())[-12:]
def simple(b,name,case,window,tag,expected=None):
    steady=case=='steady'
    round_key=re.match(r'^(aa|formal)-(\d+)-',tag)
    progress(round_key[1] if round_key else 'qualification',block=int(round_key[2]) if round_key else None,round=tag)
    r=b.round(tag,name,case,window,mode='steady' if steady else 'frame',cold=True)
    if r['ok'] and steady:r['ok']=r['oracle']=='f085b054' and r.get('cycles',0)>0 and r.get('instructions',0)>0
    if r['ok'] and not steady:r['ok']=r['system_efl']==base['system_efl']['Button'] and (expected is None or expected==r['private_efl'])
    r['source']=str(b.local/'rounds'/tag)
    return r
def verified(b,name,case,window,tag,expected=None):
    for retry in range(2):
        r=simple(b,name,case,window,tag+'-'+str(retry),expected)
        if r['ok']:
            r['retry']=retry
            if sha(Path(r['source'])/'receipts.tar.gz')!=r['archive']['archive_sha256']:raise Stop('returned round digest '+tag)
            return r
        b.event(technical_failure=tag,status=r['app_status'])
    folder=Path(r['source']);log=folder/'app.log'
    signed=dict(tag=tag,scene=case,arm=name,status=r['app_status'],cold_zero=r.get('cold_zero'),archive=r['archive'],app_tail=log.read_text(errors='replace')[-1800:] if log.is_file() else '',measurement=(folder/'steady').read_text(errors='replace')[-600:] if (folder/'steady').is_file() else None)
    write(STATE/'failed-check.json',signed)
    write(PUB/'failed-check.json',signed)
    raise Stop('repeated round gate '+tag+'; app='+str(r['app_status'])+'; '+signed['app_tail'][-200:]+'; local receipts='+r['source'])
def qualify():
    result=STATE/'qual.json'
    if result.exists():return
    diag=[];windows={};private={};steady=[]
    with setup('qual-'+attempt_id(),[(a,a) for a in ARMS]) as b:
        choices=[[('Flip','flip')],[('Panes','panes')]]
        for idx,group in enumerate(choices+[[(k,v)] for k,v in CASES.items()]):
            for opt,(case,window) in enumerate(group):
                maps=None;accepted=True
                for pos,a in enumerate(ARMS):
                    for rep in range(2 if idx<2 else 1):
                        tag=f'qual-{idx}-{opt}-{pos}-{rep}'
                        r=simple(b,a,case,window,tag,maps)
                        diag.append(dict(arm=a,scene=case,ok=r['ok'],tag=tag,source=r['source'],status=r['app_status'],archive=r['archive']['archive_sha256']))
                        write(STATE/'qualification-attempts.json',diag)
                        if not r['ok']:
                            accepted=False;break
                        maps=r['private_efl']
                    if not accepted:break
                if accepted:
                    windows[case]=window;private[case]=maps;break
            else:raise Stop('no stable candidate in '+str(group))
        write(STATE/'frame-gates.json',dict(windows=windows,private=private))
        for a in ARMS:steady.append(verified(b,a,'steady','','qual-steady-'+a))
        for r in steady:
            if r.get('cross_install_efl') or not any(n.startswith('libevas.so.') for n in r.get('private_efl',[])):
                raise Stop('steady renderer mapping unavailable or wrong installation: '+r['source'])
        if any(r['private_efl']!=steady[0]['private_efl'] or r['system_efl']!=steady[0]['system_efl'] for r in steady):
            raise Stop('steady renderer providers differ across arms')
        write(PUB/'steady-qualification.json',[{k:r[k] for k in ('arm','private_efl','system_efl','oracle','archive')} for r in steady])
        write(result,dict(windows=windows,private=private,train=list(CASES)[:6],hold=[*HOLD,*list(windows)[:2]],steady=steady))
def raw_block(b,idx,order,windows,scene_private,tag):
    cases=list(windows);off=(idx-1)%len(cases);cases=cases[off:]+cases[:off]
    rows=[];platform(b)
    retry_state.start_block(idx)
    for pos,arm in enumerate(order):
        for c,case in enumerate([*cases,'steady']):
            r=verified(b,arm,case,windows.get(case,''),f'{tag}-{idx}-{pos}-{c}',scene_private.get(case))
            r.update(block=idx,position=pos);rows.append(r)
    return rows
def getrows(file):
    j=load(file)
    if sha(j['file'])!=j['sha256']:raise Stop('sealed block changed '+str(file))
    return load(j['file'])
from transport_retry import RetryState
retry_state = RetryState(STATE)

def block_receipt(mode,cycle,idx,b,order,sc):
    rec=STATE/mode/f'{idx:02}.json'
    if rec.exists():getrows(rec);return
    b.verify_serial()
    rows=raw_block(b,idx,order,sc['windows'],sc['private'],mode)
    raw=b.local/f'block-{idx}.json';write(raw,rows)
    write(rec,dict(block=idx,cycle=cycle,file=str(raw),sha256=sha(raw),completed=now()))
    retry_state.complete_block(idx)
