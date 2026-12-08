"""Replay E2 recipes with the frozen target compiler and linker via explicit QEMU."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ['E3_WORK']).resolve()
W = ROOT.parents[1]
sys.path.insert(0, str(W/'temp/efl-e2-20261204/code'))
from bisect import bisect_right
from lists import Functions, union_bytes
from config import write, sha, now
from host import host, link_recipe, dirkey, inputs_hash
from arms import linked_objects

output = ROOT/'output'
evidence = ROOT/'evidence'
e2 = W/'temp/efl-e2-20261204'
frame = W/'temp/efl-e1-p27-20261204/efl/frame'
qemu = '/usr/bin/qemu-arm-static'

def sandbox(mount):
    args = json.loads((frame/'sandbox.json').read_text())
    for dst, src in [('/mnt',mount),('/var/tmp',output),('/tmp',output/'tmp')]:
        args[args.index(dst)-1] = str(src)
    return args[:-1]+['--ro-bind',qemu,'/usr/bin/qemu-arm','--','/usr/bin/qemu-arm']

def driver_argv(line):
    # The inverse of llvm::sys::printArg (llvm/lib/Support/Program.cpp).
    tokens = re.compile(r'\s+"((?:[^"\\]|\\["\\$])*)"')
    pos = 0
    args = []
    while pos < len(line):
        item = tokens.match(line, pos)
        if not item:
            raise ValueError('malformed clang -### output')
        args.append(re.sub(r'\\(["\\$])', r'\1', item[1]))
        pos = item.end()
    return args

def compile_or_link(mount, driver, args, cwd):
    # clang -### supplies the exact cc1 and LLD child argv, including target startup files.
    box = sandbox(mount)
    req = [*box,'/usr/bin/'+driver,'-###',*args]
    plan = subprocess.run(req,capture_output=True,text=True)
    (cwd/'driver.log').write_text(plan.stderr)
    plan.check_returncode()
    steps = [driver_argv(l) for l in plan.stderr.splitlines() if l.startswith(' "') ]
    if not steps or any(Path(step[0]).name not in ('ld.lld','clang','clang-22','clang++') for step in steps):
        raise ValueError('unexpected clang driver plan: '+plan.stderr[-800:])
    log = ''
    for step in steps:
        run = subprocess.run([*box,*step],capture_output=True,text=True)
        log += run.stdout + run.stderr
        (cwd/'link.log').write_text(log)
        run.check_returncode()
    return log

def relink(key, target, src, folder, bpm):
    folder.mkdir(exist_ok=True,parents=True)
    base='/var/tmp/'+str(folder.relative_to(output))
    comp, flags, objs, ld = link_recipe(target)
    opts=['-Wl,--irpgo-profile=/mnt/temporal.profdata','-Wl,--bp-startup-sort=function','-Wl,--verbose-bp-section-orderer'] if bpm else []
    argv=[*flags,'-o',base+'/linked.elf',*objs,*ld,*opts,'-Wl,-Map,'+base+'/link.map']
    (folder/'args.rsp').write_text(''.join('"'+x.replace('\\','\\\\').replace('"','\\"')+'"\n' for x in argv))
    return compile_or_link(src,comp,['@'+base+'/args.rsp'],folder)

def published(name):
    path='docs/workflow/m6/evidence/efl-e2-formal-20261204/'+name
    return json.loads(subprocess.check_output(['git','-C',W/'temp/m6-p1-verification-report-20261202','show','79746def:'+path]))

def coverage(elf, mapfile, names, log):
    counts=re.findall(r'Functions for startup: (\d+) \((\d+) bytes\)',log)
    if len(counts)!=1:raise ValueError('missing or ambiguous BP startup prefix count')
    n,size=map(int,counts[0])
    pattern=r'^\s*([a-fA-F0-9]+)\s+[a-fA-F0-9]+\s+([a-fA-F0-9]+)\s+\d+\s+\S+:\((\.text(?:\.[^()]*)?)\)$'
    spans=sorted((int(m[1],16),int(m[2],16)) for l in mapfile.read_text().splitlines() if (m:=re.match(pattern,l)) and int(m[2],16))
    prefix=spans[:n]
    if len(prefix)!=n or sum(z for _,z in prefix)!=size:raise ValueError('map prefix disagrees with BP verbose')
    starts=[a for a,z in prefix];symbols=Functions(elf).names
    selected=[]
    for name in names:
        if name not in symbols:continue
        a,z=symbols[name];idx=bisect_right(starts,a)-1
        if idx>=0 and a+z<=starts[idx]+prefix[idx][1]:selected.append((a,a+z))
    return dict(startup_sections=n,startup_input_bytes=size,covered_function_bytes=union_bytes(selected),covered_names=len(selected))

def main():
    from config import load
    expected=published('lists.json')
    objects=published('linked-object-identities.json')
    original=published('arm-gates-host.json')
    targets=load(e2/'host/provider-targets.json')
    base_inputs=load(e2/'host/reference-objects.json')
    cache={}; inputs={}; rows={}
    for provider,target in targets.items():
        key=dirkey(provider);ref=e2/'host/DEF'/key
        write(ROOT/'progress.json',dict(stage='BPM-ALL host',provider=provider,at=now()))
        inputs.update(inputs_hash(target))
        row=expected['providers'][provider]
        folder=output/key
        if 'profile_sha256' in row:
            src=e2/'host/lists'/key
            names=src/'TLM-ALL.txt'
            assert sha(src/'temporal.profdata')==row['profile_sha256'] and sha(names)==row['arms']['TLM-ALL']['sha256']
            if not (evidence/'def-replay.json').exists():
                check=output/'replay'/key
                relink(key,target,src,check,False)
                a,b=sha(check/'linked.elf'),sha(ref/'linked.elf')
                if a!=b:raise ValueError('DEF byte identity '+repr((key,a,b)))
                write(evidence/'def-replay.json',dict(provider=provider,original_sha256=b,replay_sha256=a))
            log=relink(key,target,src,folder,True)
            measured=coverage(folder/'linked.elf',folder/'link.map',names.read_text().splitlines(),log)
            measured['profile_sha256']=row['profile_sha256']
        else:
            folder=ref
            measured=dict(covered_function_bytes=0,startup_sections=0,startup_input_bytes=0,covered_names=0)
        linked=linked_objects(folder/'link.map',cache)
        if linked!=objects[provider]:raise ValueError(provider+' ET_REL mismatch')
        for arm in ('DEF','OF-ALL','TLM-ALL'):
            assert original[arm]['providers'][provider]['actual_et_rel_count']==len(linked)
        rows[provider]=dict(**measured,et_rel=len(linked),elf_sha256=sha(folder/'linked.elf'),map_sha256=sha(folder/'link.map'))
        write(evidence/'providers.json',rows)
    assert set(expected['providers'])==set(rows) and inputs==base_inputs
    total=sum(v['covered_function_bytes'] for v in rows.values())
    limit=(expected['totals']['OF-ALL']*99+99)//100
    assert limit==1019817
    write(evidence/'gate.json',dict(at=now(),passed=total>=limit,coverage_bytes=total,required_bytes=limit,of_all_bytes=expected['totals']['OF-ALL'],providers=len(rows),profiled=sum('profile_sha256' in r for r in rows.values()),input_paths=len(inputs),et_rel_provider_members=sum(len(v) for v in objects.values()),et_rel_differences=0))
if __name__=='__main__':
    with host(): main()
