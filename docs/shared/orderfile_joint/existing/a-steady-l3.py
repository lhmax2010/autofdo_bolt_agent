"""Run the sealed A-family C4 steady-state test with the M1 workload."""
from math import expm1, log, sqrt
from pathlib import Path
import re
import statistics

from afdo_wf import host_build, stats
from afdo_wf.common import require, save, sha256
from afdo_wf.layout_inference import critical
from board_collection import REMOTE, TMP

EXPECTED_DIGEST='4c2610c37b7790240c9158277981ed9c3ac81399e3e9df554ffebb2d2ff80c4e'
CONTROL='A-DEF'
CANDIDATE='A-OF'


def read_round(path):
    begin,end=map(float,(path/'times').read_text().split())
    fixed=int((path/'fixed-frequency').read_text())
    paths=(path/'capabilities').read_text().splitlines()
    kinds={file:'temperature' if file.endswith('/temp') else 'voltage' if 'alarm' in file else 'frequency'
           for file in paths}
    caps={kind:[file for file in paths if kinds[file]==kind] for kind in ('frequency','temperature','voltage')}
    samples=[]
    for line in (path/'telemetry').read_text().splitlines():
        stamp,*values=line.split()
        require(len(values)==len(paths),'steady telemetry serialization truncated')
        sample=dict(time=float(stamp),frequency={},temperature={},voltage={})
        for file,value in zip(paths,values,strict=True):
            if value!='unknown':
                kind=kinds[file]
                sample[kind][file]=int(value)/1000 if kind=='temperature' else int(value)
        samples.append(sample)
    time=re.search(r'M6_TIMING pid=\d+ elapsed_ns=(\d+) major_faults=\d+ status=0',
                   (path/'stderr').read_text())
    require(time is not None and int(time[1])>0, 'steady monotonic timer receipt missing')
    require((path/'platform').read_text().splitlines()==
            ['PLATFORM fault_around_bytes=4096 read_ahead_kb=128']*2,'steady platform values changed')
    return dict(seconds=int(time[1])/1e9,telemetry=stats.telemetry(samples,begin,end,fixed,caps))


def work(root, run, plan, session, boundary):
    local=run/'steady'
    local.mkdir()
    remote=REMOTE+'/steady.sh'
    session.push(run/'steady.sh',remote)
    coord_out=local/'locks'
    coord_out.mkdir()
    ordinal=0
    def one_round(mode, arm, label):
        generated=TMP+'/'+label
        session.data.add(generated)
        session.register()
        try:
            host_build.POLL_INTERVAL=1800
            share=host_build.BuildCoordination(host_build.lock_path(root),coord_out/(label+'.json'),
                'm6-l3','steady','C4-'+label,shared=True)
            try:
                share.acquire()
                share.ready(lambda:{},lambda _:True)
                output=session.sh(f'bash {remote} {mode} {arm} {label}',960)
                (local/(label+'-driver.log')).write_text(output)
            finally:
                import sys
                share.finish(sys.exc_info()[1])
        finally:
            session.pull_generated(generated)
        return session.local/label

    def oracle(arm, when):
        output=one_round('oracle',arm,when+'-steady-'+arm)
        path=REMOTE+'/position-A/'+arm
        links=(output/'stderr').read_text()
        require(int((output/'bytes').read_text())==2488320000 and
                (output/'digest').read_text().split()[0]==EXPECTED_DIGEST and
                all(path+'/'+name in links for name in ('libavcodec.so.62','libavutil.so.60')),
                'M1 ToS correctness or runtime library gate failed for '+arm,'correctness',5)

    for arm in (CONTROL,CANDIDATE):
        boundary('pre-oracle-'+arm)
        oracle(arm,'pre')
    pilot=[]
    for index in range(1,11):
        boundary(f'pilot-{index:02}')
        pilot.append(read_round(one_round('measure',CONTROL,f'steady-pilot-{index:02}')))
    n=stats.budget([row['seconds'] for row in pilot])
    sequence_seed=plan['steady']['order_seeds']['C4']
    bootstrap=plan['steady']['bootstrap_seeds']['C4']
    sequence=stats.order(n,sequence_seed,(CONTROL,CANDIDATE))
    locked=local/'plan.json'
    save(locked,dict(pilot=pilot,pilot_cv=statistics.stdev(row['seconds'] for row in pilot)/
                    statistics.mean(row['seconds'] for row in pilot),n=n,order=sequence,
                    order_seed=sequence_seed,bootstrap_seed=bootstrap,epsilon=.01,
                    confidence=1-.05/6,oracle=EXPECTED_DIGEST,warmups_per_variant=2))
    checksum=sha256(locked)
    (local/'plan.sha256').write_text(checksum+'  plan.json\n')
    for index in range(1,3):
        boundary(f'warm-{index}')
        for arm in (CONTROL,CANDIDATE):
            read_round(one_round('measure',arm,f'steady-warm-{index}-{arm}'))
    rows=[]
    for index,pair in enumerate(sequence,1):
        boundary(f'block-{index:02}')
        require(sha256(locked)==checksum,'steady plan changed')
        data={}
        for arm in pair:
            data[arm]=read_round(one_round('measure',arm,f'steady-{index:02}-{arm}'))
        reference,candidate=data[CONTROL],data[CANDIDATE]
        rows.append(dict(id=index,complete=True,control=reference['seconds'],candidate=candidate['seconds'],
                         control_flag=reference['telemetry']['classification'],
                         candidate_flag=candidate['telemetry']['classification'],order=pair))
        save(local/'blocks.json',rows)
    for arm in (CONTROL,CANDIDATE):
        boundary('post-oracle-'+arm)
        oracle(arm,'post')
    stats_record=stats.analyze(rows,n,bootstrap)
    ratios=[log(row['candidate']/row['control']) for row in rows]
    effect=statistics.mean(ratios)
    half=critical(n-1)*statistics.stdev(ratios)/sqrt(n)
    confidence=[expm1(effect-half),expm1(effect+half)]
    save(local/'result.json',dict(plan_sha256=checksum,n=n,relative=expm1(effect),
        adjusted_t_ci=confidence,noninferior=confidence[1]<.01 and not stats_record['primary'].get('cap_reasons'),
        comparison=[CANDIDATE,CONTROL],m1_checks=stats_record))
