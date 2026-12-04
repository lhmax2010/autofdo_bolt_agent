"""A3 placement, correctness gates, and cutoff-bounded verified block timing."""
from contextlib import contextmanager
from datetime import datetime
from functools import partial
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from afdo_wf import stats
from afdo_wf.common import GateError, TechnicalFailure, require, sha256, save
from board_assets import Session, NAMES, REMOTE, TMP, PLAT, observe
import placement_helpers as placement
from round_stream import sdb_runner

root=Path.cwd().resolve()
run=root/'temp/m6-a3-20261204'
code=run/'code'
ev=run/'evidence'
l2=root/'temp/m6-launch-layout-20261201/continuation/v02/l2-20261202'
a_old=l2.parent/'l3-resume-20261202/a-run'
base=a_old/'attempt/A_DEF/rpm/usr'
stop_time=datetime.fromisoformat('2026-12-04T03:00:00-08:00').timestamp()
read=lambda p:json.loads(Path(p).read_text())
oracle_pattern=re.compile(r'^M6_ORACLE (frame|packet) \d+ \d+ [0-9a-f]{64}$')
steady_digest='4c2610c37b7790240c9158277981ed9c3ac81399e3e9df554ffebb2d2ff80c4e'
short=('avcodec','avformat','avutil')
scenes=('tos1','sintel','steady')

def state(stage,block=None,round_number=None,**other):
    save(run/'board-progress.json',dict(stage=stage,block=block,round=round_number,**other))

def directory(session, path):
    session.created.append(path)
    session.register()
    session.sh('mkdir -m 700 '+path)

@contextmanager
def lease(deadline, label):
    lock=root/'temp/board-rpi4.lock'
    with lock.open('a+') as stream:
        while time.time()<deadline:
            try:
                fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except BlockingIOError:
                time.sleep(min(5,max(0,deadline-time.time())))
        else:
            raise TimeoutError('RPi4 lock deadline before '+label)
        record=dict(track='workflow',experiment='m6-a3',stage=label,pid=os.getpid(),started=time.time())
        stream.seek(0)
        stream.truncate()
        stream.write(json.dumps(record)+'\n')
        stream.flush()
        yield stream

def health_board(session):
    require(session.sh('cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor').strip()=='schedutil','governor differs')
    require(session.baseline['boot_id']==read(l2/'status.json')['boot_id'],'PLAT boot changed')
    require(session.baseline['rpm_count']=='1233','RPM inventory count differs')

def selected():
    data=read(ev/'host-gates.json')
    mandatory=('DEF','OF','OFH','TL')
    rejected={}
    result=[]
    for tag in (*mandatory,'TLM','BPM'):
        failing={d:out['arms'][tag].get('error') or 'coverage <99%' for d,out in data.items()
                 if 'error' in out['arms'][tag] or (tag not in mandatory and not out['arms'][tag].get('coverage_pass'))}
        if failing:
            require(tag not in mandatory, f'mandatory arm A-{tag}: {failing}')
            rejected['A-'+tag]=failing
        else:
            result.append('A-'+tag)
    return result,rejected

def deploy(session, arms):
    local=session.local
    health_board(session)
    hosts={'startup-common.sh':code/'startup-common.sh','round.sh':code/'round.sh',
           'm6-cache':l2/'m6-cache','libm6oracle.so':l2.parent/'l1-platform-baseline/libm6oracle.so'}
    for key,source in hosts.items():
        session.push(source,f'{REMOTE}/{key}')
    session.sh('chmod 755 '+REMOTE+'/m6-cache')
    sources=read(a_old/'attempt/plan.json')['media']
    required=0
    for role in ('test','untrained'):
        item=sources[role]
        require(sha256(item['path'])==item['sha256'],'M6 media SHA differs')
        required+=Path(item['path']).stat().st_size
    free=session.sh("df -B 1 /tmp | tail -1 | awk '{print $4}'").strip()
    require(int(free)>=math.ceil(required*1.1)+16*1024**2,'tmpfs space insufficient')
    for role in ('test','untrained'):
        session.push(Path(sources[role]['path']),f'{TMP}/inputs/{role}.mp4')
    rows=read(ev/'host-gates.json')
    files_base={'ffmpeg':base/'bin/ffmpeg'}|{name:(base/'lib'/name).resolve() for name in NAMES[3:]}
    deployment={}
    for place in ('A','B'):
        directory(session,f'{REMOTE}/position-{place}')
        for arm in arms:
            tag=arm.removeprefix('A-')
            pair=f'position-{place}/{arm}'
            directory(session,f'{REMOTE}/{pair}')
            files=files_base.copy()
            for name in short:
                item=rows[name]['arms'][tag]
                require(sha256(item['runtime'])==item['runtime_sha256'],'prepared runtime changed')
                files[item['soname']]=Path(item['runtime'])
            for name,source in files.items():
                deployment[f'{pair}/{name}']=sha256(source)
                session.push(source,f'{REMOTE}/{pair}/{name}')
            session.sh(f'chmod 755 {REMOTE}/{pair}/ffmpeg')
    placement.place_replicas(session,local,deployment)
    manifest=local/'timing-deployment.sha256'
    manifest.write_text(''.join(f'{v}  {k}\n' for k,v in sorted(deployment.items())))
    session.push(manifest,REMOTE+'/'+manifest.name)
    save(local/'deployment.json',deployment)

def startup_oracle(session,arm,place):
    path=f'{REMOTE}/position-{place}/{arm}'
    for role,args in [
        ('test','-map 0:v:0 -frames:v 1 -pix_fmt yuv420p -f null -'),
        ('untrained','-map 0:v:0 -frames:v 60 -c:v copy -f null -'),
    ]:
        extra='AFDO_M6_PACKET_ORACLE=1' if role=='untrained' else ''
        command=f'taskset -c 3 env {extra} LD_DEBUG=files LD_LIBRARY_PATH={path} LD_PRELOAD={REMOTE}/libm6oracle.so {path}/ffmpeg -hide_banner -nostdin -v error -threads 1 -i {TMP}/inputs/{role}.mp4 {args}'
        result=session.sh(command,100)
        expected=(l2.parent/'l1-platform-baseline'/f'oracle-BASE-A-{role}.txt').read_text().splitlines()
        events=[line for line in result.splitlines() if oracle_pattern.fullmatch(line)]
        require(events==[line for line in expected if oracle_pattern.fullmatch(line)] and len(events)==(1 if role=='test' else 60)
                and all(f'{path}/{name}' in result for name in NAMES[:3]),f'A3 startup oracle failed {arm}/{place}/{role}')
        (session.local/f'{arm}-{place}-{role}-oracle.txt').write_text(result)

def remote_round(session, name, rows, mode, on_round=None):
    plan=session.local/(name+'.plan')
    plan.write_text(''.join(f'{idx} {sc} {arm} {place}\n' for idx,sc,arm,place in rows))
    remote=f'{REMOTE}/{plan.name}'
    directory=f'{TMP}/{name}'
    session.push(plan,remote)
    session.data.add(directory)
    session.register()
    session.board.runner=partial(sdb_runner,on_round=on_round) if on_round else session.default_runner
    error=None
    try:
        with session.board.technical_operations():
            reply=session.sh(f'bash {REMOTE}/round.sh {mode} {remote} {directory}; printf "\\nA3_DRIVER_EXIT=%s\\n" "$?"',900)
        require(reply.rstrip().endswith('A3_DRIVER_EXIT=0'), 'A3 board driver failed: '+reply[-1500:])
        (session.local/(name+'-driver.txt')).write_text(reply)
    except (GateError,TechnicalFailure,subprocess.SubprocessError) as exc:
        error=exc
    finally:
        session.board.runner=session.default_runner
        session.pull_generated(directory)
        session.sh(f'test "$(sha256sum {remote})" = "{sha256(plan)}  {remote}" && rm -- {remote}')
        session.owned.pop(remote)
        session.register()
    if error:
        raise error
    return session.local/name

def steady_oracle(session,arm,place,phase):
    dest=remote_round(session,f'{phase}-{arm}-{place}',[(1,'steady',arm,place)],'oracle')
    prefix=dest/f'1.steady.{arm}'
    path=f'{REMOTE}/position-{place}/{arm}'
    require((prefix.with_suffix(prefix.suffix+'.digest')).read_text().split()[0]==steady_digest
            and int((prefix.with_suffix(prefix.suffix+'.bytes')).read_text())==2488320000
            and all(path+'/'+name in (prefix.with_suffix(prefix.suffix+'.stderr')).read_text()
                    for name in ('libavcodec.so.62','libavutil.so.60')),
            f'A3 steady oracle differs for {arm}/{place}')

def with_session(local,label,deadline,func):
    local.mkdir()
    with lease(deadline,label) as lock:
        session=Session(root,local)
        session.default_runner=session.board.runner
        with session.opened():
            try:
                return func(session,lock)
            finally:
                fcntl.flock(lock,fcntl.LOCK_EX)
                if not session.board.root_state(): session.board.root(True)

def preflight():
    arms,rejected=selected()
    state('board-gates')
    deadline=datetime.fromisoformat('2026-12-03T21:30:00-08:00').timestamp()
    def gates(session,lock):
        deploy(session,arms)
        oracle={}
        for arm in arms:
            try:
                for place in ('A','B'):
                    startup_oracle(session,arm,place)
                    steady_oracle(session,arm,place,'pre')
                oracle[arm]='PASS'
            except (GateError,TechnicalFailure,FileNotFoundError) as exc:
                require(arm in ('A-TLM','A-BPM'),str(exc))
                rejected[arm]=dict(oracle=str(exc))
                oracle[arm]='FAIL'
        save(ev/'board-gates.json',dict(arms=[arm for arm in arms if arm not in rejected],
                                       rejected=rejected,oracles=oracle))
    with_session(run/'board-preflight','placement-and-oracle',deadline,gates)
    state('board-gates-passed')

def parse_round(directory, index, scene, arm, place):
    prefix=f'{index}.{scene}.{arm}.'
    get=lambda suffix:(directory/(prefix+suffix)).read_text()
    require(get('platform').splitlines()==[PLAT,PLAT],'platform assertion failed')
    m=re.search(r'M6_TIMING pid=\d+ elapsed_ns=(\d+) major_faults=(\d+) status=0',get('stderr'))
    require(m and int(m[1])>0,'M6 timer receipt missing')
    paths=(directory/'capabilities').read_text().splitlines()
    caps={k:[p for p in paths if (p.endswith('/temp') if k=='temperature' else 'alarm' in p)] for k in ('temperature','voltage')}
    begin,end=map(float,get('times').split())
    samples=[]
    frequencies=[]
    for line in get('telemetry').splitlines():
        ts,*values=line.split()
        require(len(values)==len(paths),'truncated telemetry')
        sample=dict(time=float(ts),temperature={},voltage={})
        for path,value in zip(paths,values):
            if value=='unknown':
                continue
            if path in caps['temperature']:
                sample['temperature'][path]=int(value)/1000
            elif path in caps['voltage']:
                sample['voltage'][path]=int(value)
            else:
                frequencies.append(int(value))
        samples.append(sample)
    result=stats.telemetry(samples,begin,end,None,caps)
    return dict(index=index,scenario=scene,arm=arm,place=place,elapsed_ns=int(m[1]),major_faults=int(m[2]),
                telemetry=result,frequency_khz=sorted(set(frequencies)),resident=get('resident') if scene=='steady' else None)

def hash_verify(session_root,name):
    verified=read(session_root/(name+'-verified-pull.json'))
    require(sha256(session_root/(name+'.tar'))==verified['archive_sha256'],'block tar SHA differs')
    require(all(sha256(session_root/name/f)==digest for f,digest in verified['members'].items()),'block member SHA differs')
    return sha256(session_root/(name+'-verified-pull.json'))

def measure():
    param=read(ev/'parameters.json')
    signed=read(ev/'registration-readback.json')
    require(sha256(ev/'parameters.json')==signed['parameters_sha256'],'A3 registration SHA changed')
    require(all(sha256(code/f)==d for f,d in param['code_sha256'].items()),'A3 registered code changed')
    gate=read(ev/'board-gates.json')
    require(param['arms']==gate['arms'],'A3 arm seal differs')
    arms=param['arms']
    ledger=run/'blocks'
    ledger.mkdir(exist_ok=True)
    previous=sorted(ledger.glob('block-*.json'))
    for number,path in enumerate(previous,1):
        saved=read(path)
        require(saved['block']==number and saved['plan']==param['blocks'][number-1],'resume prefix lacks sealed block')
        require(hash_verify(Path(saved['receipt_directory']),saved['receipt_name'])==saved['verified_pull_sha256'],
                'resume verified block SHA changed')
    local=run/f'board-timing-attempt-{int(sys.argv[2])}'
    state('timing-placement',len(previous)+1)
    def timed(session,lock):
        deploy(session,arms)
        # Two warm-up decodes per arm, with one at each installation position.
        if not previous:
            warm=[(idx,'steady',arm,place) for idx,(arm,place) in enumerate(((arm,place) for place in ('A','B') for arm in arms),1)]
            remote_round(session,'warmup',warm,'warm')
        def row_status(number,scene,arm,place):
            state('timing',index,int(number),scene=scene,arm=arm,place=place)
        for index,expected in enumerate(param['blocks'],1):
            if index<=len(previous):
                continue
            if time.time()>=stop_time:
                break
            state('block-admission',index)
            require(session.sh('test "$(id -u)" = 0 && test "$(cat /proc/sys/kernel/random/boot_id)" = '+session.baseline['boot_id']).strip()=='',
                    'RPi4 identity readback differs')
            chosen=set(param['arm_numbering'][::2])
            rows=[(n,scene,arm,'A' if (arm in chosen)==(expected['assignment']=='ab') else 'B')
                  for scene in scenes for n,arm in enumerate(expected['order'],1)]
            started=time.time()
            if started>=stop_time:
                break
            name=f'b{index:03d}-a{sys.argv[2]}'
            where=remote_round(session,name,rows,'measure',row_status)
            receipts=[parse_round(where,*row) for row in rows]
            fingerprint=hash_verify(local,name)
            ended=time.time()
            save(ledger/f'block-{index:03d}.json',dict(block=index,plan=expected,rounds=receipts,started=started,
                 finished=ended,receipt_directory=str(local),receipt_name=name,verified_pull_sha256=fingerprint))
            if index==param['cycle_width']:
                span=[read(ledger/f'block-{n:03d}.json') for n in range(1,index+1)]
                duration=[v['finished']-v['started'] for v in span]
                save(ev/'first-cycle-rate.json',dict(block_seconds=duration,estimated_total_blocks=index+int(max(0,stop_time-ended)/(sum(duration)/len(duration)))))
            if time.time()>=stop_time:
                break
            # Reacquire at each boundary for other RPi4 work, with the same
            # identity and deployment hashes checked on the next round.
            session.board.root(False)
            require(session.board.shell('id -u',True).strip()=='5001','root restore failed')
            fcntl.flock(lock,fcntl.LOCK_UN)
            time.sleep(0.4)
            while time.time()<stop_time:
                try:
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    time.sleep(min(5,max(0,stop_time-time.time())))
            else:
                fcntl.flock(lock,fcntl.LOCK_EX)
                session.board.root(True)
                break
            session.board.root(True)
        state('post-timing-oracle',len(list(ledger.glob('block-*.json'))))
        for arm in arms:
            startup_oracle(session,arm,'A')
            steady_oracle(session,arm,'A','post')
        save(ev/'post-oracle.json',dict(passed=True,arms=arms))
    with_session(local,'A3-timing',stop_time,timed)
    state('timing-complete',len(list(ledger.glob('block-*.json'))))

if __name__=='__main__':
    try:
        {'preflight':preflight,'measure':measure}[sys.argv[1]]()
    except (TechnicalFailure, subprocess.TimeoutExpired) as error:
        print('Technical interruption:', error, file=sys.stderr)
        sys.exit(75)
