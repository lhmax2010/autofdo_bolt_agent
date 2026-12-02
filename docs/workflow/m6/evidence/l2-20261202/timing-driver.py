"""Run locked U-family scenarios, releasing the host shared lock after each block."""
from contextlib import contextmanager
import hashlib, json, os, pathlib, re, signal, sys, tarfile, time
from afdo_wf import host_build, stats
from afdo_wf.common import GateError, TechnicalFailure, json_load, require, save, sha256
from afdo_wf.transport import SDB

local, root, sealed = map(pathlib.Path,sys.argv[1:])
assert sha256(sealed)=="e6980fd5b6216da6ea8ef2980a262c3ccf1b8cc95a1c2aaa01e12cd44d1d160b"
package=json_load(sealed)
schedule=package["williams"]["families"]["U"]
assert schedule["n"]==56 and package["primary_interval"]=="t"
remote="/opt/afdo_agent/work/m6-l2-20261202"
scratch="/tmp/afdo_probe/m6-l2-20261202/measure"
current=local/"measure"
current.mkdir(exist_ok=True)
board=SDB("192.168.108.26:26101",current/"transport")
m2b=root/"temp/m2b-rpi4-execution/combined-20261202"
host_build.POLL_INTERVAL=1800
stop=False

def stopped(sig, frame):
    raise SystemExit(128+sig)
signal.signal(signal.SIGTERM,stopped)
place_a=set(schedule["arm_by_number"][::2])
scenes=("tos1","tos60","sintel")
data=json_load(local/"layout-deploy-manifest.json")["files"]
verified=local/"timing-deployment.sha256"
verified.write_text("".join(f"{value}  {key}\n" for key,value in sorted(data.items())))
owned={remote+"/"+n:local/n for n in ("startup-common.sh","timing.sh","timing-deployment.sha256")}
save(current/"ownership.json",{position:sha256(path) for position,path in owned.items()})
mode='LOCK_SH'
deadline=8*3600
expected_settings="PLATFORM fault_around_bytes=4096 read_ahead_kb=128"

def push(path, dest):
    expect=sha256(path)
    with board.technical_operations():
        board.shell(f'test ! -e {dest}',True)
        rc,out,err=board.invoke(["push",str(path),dest],120)
        require(rc==0,out+err)
        actual=board.shell("sha256sum "+dest,True).strip()
    require(actual==f'{expect}  {dest}', 'board input SHA mismatch','identity',3)

@contextmanager
def host_timing_lock(output):
    import fcntl
    lock_path=host_build.lock_path(root)
    start=time.monotonic()
    rows=[]
    with lock_path.open("a+") as lock:
        while True:
            acquired=False
            try:
                fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
                acquired=True
            except BlockingIOError:
                pass
            other=host_build.active_builds()
            other_ready=False
            pending=m2b/"startup-wait.json"
            if pending.is_file() and (m2b/"build-worker.pid").is_file() and not (m2b/"host-build-result.json").is_file():
                pid=int((m2b/"build-worker.pid").read_text())
                try:
                    os.kill(pid,0)
                except ProcessLookupError:
                    pass
                else:
                    other_ready=json_load(pending).get("status")=="ready"
            rows.append(dict(time=time.time(),held=acquired,owner=host_build.observed_owner(lock),
                             other_builds=other,m2b_host_ready=other_ready))
            save(output,dict(mode=mode,checks=rows))
            if acquired and not other and not other_ready:
                break
            if acquired: fcntl.flock(lock,fcntl.LOCK_UN)
            elapsed=time.monotonic()-start
            require(elapsed<deadline,'L2 host timing lock wait exceeded 8 hours','lock-timeout',8)
            time.sleep(min(1800,deadline-elapsed))
        try:
            yield
        finally:
            fcntl.flock(lock,fcntl.LOCK_UN)
            save(output,dict(mode=mode,checks=rows,released_at=time.time()))

def receipt(path, rounds):
    frequencies=int((path/"fixed-frequency.txt").read_text())
    paths=(path/"capabilities.txt").read_text().splitlines()
    rules={p:"temperature" if p.endswith("/temp") else "voltage" if "alarm" in p else "frequency" for p in paths}
    caps={kind:[p for p in paths if rules[p]==kind] for kind in ("frequency","temperature","voltage")}
    proof=[]
    for number, role, arm, place in rounds:
        key=f"{number}.{role}.{arm}"
        records={}
        for suffix in ("times","platform","stderr","perf","telemetry","disk-before","disk-after","resident"):
            item=path/(key+"."+suffix)
            require(item.is_file(),'missing timing evidence '+item.name)
            records[suffix]=item.read_text()
        require(records["platform"].splitlines()==[expected_settings]*2,'round platform assertion failed')
        start,end,rc=map(float,records["times"].split())
        require(rc==0,'FFmpeg timing command failed')
        m=re.search(r'M6_TIMING pid=(\d+) elapsed_ns=(\d+) major_faults=(\d+) status=0',records["stderr"])
        require(m is not None,'monotonic wrapper receipt missing')
        raw=[]
        for sample in records["telemetry"].splitlines():
            stamp,*values=sample.split()
            require(len(values)==len(paths),'truncated telemetry')
            row=dict(time=float(stamp),frequency={},temperature={},voltage={})
            for p,t in zip(paths,values):
                if t!="unknown":
                    kind=rules[p]
                    row[kind][p]=int(t)/1000 if kind=="temperature" else int(t)
            raw.append(row)
        classification=stats.telemetry(raw,start,end,frequencies,caps)
        counters={}
        for line in records["perf"].splitlines():
            columns=line.split(';')
            if len(columns)>=3 and columns[2] in ("task-clock","cycles","instructions"):
                counters[columns[2]]=float(columns[0])
        require(set(counters)=={"task-clock","cycles","instructions"} and all(v>0 for v in counters.values()),
                'timing perf counters incomplete')
        proof.append(dict(order_index=number,scenario=role,arm=arm,placement=place,elapsed_ns=int(m[2]),
                          major_faults=int(m[3]),counters=counters,telemetry=classification,
                          period=[start,end],fault_around_bytes=4096,read_ahead_kb=128))
    return proof

def pull_block(remote_id,destination):
    location=scratch+"/"+remote_id
    archive=location+".tar"
    checks=location+".sha"
    # No shell manifests longer than the SDB service request limit are sent.
    board.shell(f'cd {location} && sha256sum -- * > {checks} && tar -cf {archive} -- *')
    tar_sha=board.shell(f"sha256sum {archive}",True).split()[0]
    manifest=board.shell(f"cat {checks}",True)
    raw=destination/"block.tar"
    with board.technical_operations():
        board.invoke(["pull",archive,str(raw)],180)
    require(sha256(raw)==tar_sha,'timing tar SHA mismatch')
    expected={path:sha for sha,path in [line.split() for line in manifest.splitlines()]}
    unpack=destination/"rounds"
    unpack.mkdir()
    with tarfile.open(raw) as tar:
        members=tar.getmembers()
        require(all(row.isfile() and re.fullmatch('[A-Za-z0-9._-]+',row.name) for row in members)
                and set(row.name for row in members)==expected.keys() and len(members)==len(expected), 'unexpected tar members')
        for row in members:
            with tar.extractfile(row) as source:
                data=source.read()
            require(hashlib.sha256(data).hexdigest()==expected[row.name],'timing member SHA mismatch')
            (unpack/row.name).write_bytes(data)
    save(destination/"verified-pull.json",dict(tar_sha256=tar_sha,members=expected))
    # The measurement directory is unique to a single attempt and has just been verified.
    board.shell(f'cd {location} && sha256sum -c {checks} >/dev/null && rm -- * && cd {scratch} && rmdir {location} && rm -- {archive} {checks}')
    return unpack

def run_block(index,stratum,row):
    task=current/f"block-{index:03}"
    task.mkdir(exist_ok=True)
    logical=[]
    for view in scenes:
        for i, arm in enumerate(row,1):
            place="A" if (arm in place_a)==(stratum["installation_assignment"]=="ab") else "B"
            logical.append((i,view,arm,place))
    with host_timing_lock(task/"host-lock.json"):
        for retry in (1,2):
            run=f'{index:03}-{retry}'
            here=task/f"try-{retry}"
            here.mkdir(exist_ok=False)
            plan=here/"board-plan.tsv"
            plan.write_text("".join(f'{i} {scene} {arm} {place}\n' for i,scene,arm,place in logical))
            remote_plan=scratch+"/"+run+".plan"
            save(here/"pending.json",dict(remote=scratch+"/"+run,plan=remote_plan,plan_sha=sha256(plan)))
            try:
                assert board.shell("id -u",True).strip()=="5001"
                board.root(True)
                push(plan,remote_plan)
                with board.technical_operations():
                    response=board.shell(f'bash {remote}/timing.sh {run}; printf "driver_rc=%s\\n" "$?"',timeout=15200)
                require(response.strip()=="driver_rc=0","timing script returned "+response)
                parsed=receipt(pull_block(run,here),logical)
                require(board.shell(f'sha256sum {remote_plan}',True).strip()==f'{sha256(plan)}  {remote_plan}', 'board timing plan changed')
                board.shell(f'rm -- {remote_plan}')
                save(task/"result.json",dict(block=index,stratum=stratum["installation_assignment"],
                                             session=stratum["session"],order=row,rounds=parsed,
                                             try_index=retry))
                return
            except (TechnicalFailure,GateError) as err:
                save(here/"failure.json",dict(message=str(err),reason=getattr(err,'reason','error')))
                # Preserve any complete or partial remote data before giving up.
                if board.root_state():
                    if board.shell(f'if test -d {scratch}/{run}; then echo yes; fi',True).strip()=="yes":
                        if not (here/"verified-pull.json").exists():
                            pull_block(run,here)
                    if board.shell(f'if test -e {remote_plan}; then echo yes; fi',True).strip()=="yes":
                        board.shell(f'test "$(sha256sum {remote_plan})" = "{sha256(plan)}  {remote_plan}" && rm -- {remote_plan}')
                if not isinstance(err,TechnicalFailure) or retry==2:
                    raise
            finally:
                if board.root_state(): board.root(False)
                require(board.shell("id -u",True).strip()=="5001",'root restore failed','recovery-required')
    raise RuntimeError('unreachable')

try:
    require((local/"layout-oracle-results.json").is_file() and (local/"place-layout-stdout.txt").is_file(),
            'seven-arm identity/placement gate is incomplete')
    last=0
    try:
        assert board.shell("id -u",True).strip()=="5001"
        board.root(True)
        board.shell(f'mkdir -m 700 {scratch}')
        for dest,path in owned.items():
            push(path,dest)
    finally:
        if board.root_state(): board.root(False)
    for stratum in schedule["strata"]:
        for row in stratum["sequences"]:
            last+=1
            save(current/"progress.json",dict(status="running",complete=last-1,block=last,
                 session=stratum["session"],placement=stratum["installation_assignment"],updated=time.time()))
            run_block(last,stratum,row)
    save(current/"progress.json",dict(status="complete",complete=last,updated=time.time()))
except BaseException as error:
    save(current/"progress.json",dict(status="stopped",complete=max(0,last-1) if 'last' in locals() else 0,
                                     reason=str(error),updated=time.time()))
    raise
