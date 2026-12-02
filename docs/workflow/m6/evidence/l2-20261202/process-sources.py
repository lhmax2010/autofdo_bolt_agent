"""Reconstruct on-board E/T/S/F sources and replay the sealed ARM32 links."""
from collections import Counter, defaultdict
import json, os, re, shutil, statistics, subprocess, sys
from pathlib import Path
from afdo_wf import launch_layout as layout, layout_relink as relink
from afdo_wf.common import json_load, require, save, sha256

root, work, attempt = map(Path, sys.argv[1:])
stage = work/'layouts'
stage.mkdir()
et = work/'collect-startup-files'
sf = work/'collect-sf-files'
lib_names = ('avcodec','avformat','avutil')
sources = {kind:{} for kind in ('OF','TL','TF','BP','SO','FT')}
settings = dict(k=10, sample_event='cycles', sample_period=1000003, temporal_writer_seed=5489,
                temporal_merge_threads=1, temporal_reservoir=10, temporal_max_length=1000000)
save(stage/'collection-lock.json',settings)
K = settings['k']
reader = json_load(root/'temp/m1-ffmpeg-rpi4-thumb-01/attempt-11/job.json')['profdata']
loader = reader[:3]
clangroot = root/'temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0'
strip_tool = clangroot/'usr/bin/llvm-strip'
lld = root/'temp/m6-launch-layout-20261201/tool/usr/bin/ld.lld'

def command(argv, receipt=None):
    argv = [str(value) for value in argv]
    result = subprocess.run(argv,capture_output=True,text=True,check=False)
    if receipt:
        save(receipt,dict(argv=argv,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
    require(result.returncode == 0, f"failed: {argv!r} {result.stderr}")
    return result.stdout

identities = {variant:json_load(attempt/variant/'elf-manifest.json') for variant in ('BASE','C_E','C_U')}
elf = {}
for variant, inventory in identities.items():
    for name in lib_names:
        item=inventory[name]
        require(sha256(item['path'])==item['sha256'] and sha256(item['debug_path'])==item['debug_sha256'],'collector ELF changed')
        elf.setdefault(variant,{})[name]=layout.inspect_elf(item['path'],item['debug_path'])
names = {item['soname']:name for name,item in identities['BASE'].items()}
entry = layout.freeze_entry_providers(sorted(et.glob('C_E-*.entry')),elf['C_E'])
require(len(entry)==K,'wrong E collection run count')
def candidate_raw(index):
    return sorted(et.glob(f'C_U-{index:02}.*.profraw'))
def ids(path):
    log = command([*reader,'show','--binary-ids',path])
    match = re.search(r'^Binary IDs:[ \t]*\n((?:[0-9a-f]+\n?)+)',log,re.M)
    return match[1].splitlines() if match else ()
temporal = layout.freeze_temporal_providers([candidate_raw(i) for i in range(1,K+1)],elf['C_U'],ids)
save(stage/'entry-providers.json',entry)
save(stage/'temporal-providers.json',temporal)
ev=(sf/'S-01.evlist').read_text()
require(len(ev.splitlines())==1 and ev.startswith('cycles:') and
        all(re.search(pattern,ev) for pattern in (r'\btype: 0\b',r'\bconfig: 0\b',r'\}: 1000003\b')),
        'S event did not retain the declared hardware cycle period')
maps = re.compile(r'^\s*(\d+)/\d+\s+[\d.]+:\s+PERF_RECORD_MMAP2?\s+\d+/\d+: \[(0x[0-9a-f]+)\((0x[0-9a-f]+)\) @ (0x[0-9a-f]+|0)[^\]]*\]: (\S+) (\S+)\s*$')
samples = {
    'S':re.compile(r'^\s*(\d+)/\d+\s+[\d.]+:\s+\d+ cycles:\s+([0-9a-f]+)\s+.*? \(([^()]+)\)\s*$'),
    'F':re.compile(r'^\s*(\d+)/\d+\s+[\d.]+:\s+(?:page-faults|major-faults):\s+([0-9a-f]+) \(([^()]+)\)'),
}
def target_file_samples(method, index):
    stem=sf/f'{method}-{index:02}'
    buildids = stem.with_suffix('.buildids').read_text()
    ids = {path:digest for digest,path in re.findall(r'(?m)^([0-9a-f]{40}) +([^\n]+)$',buildids)}
    expected_prefix = '/opt/afdo_agent/work/m6-l2-20261202/BASE-A/'
    require(all(ids.get(expected_prefix+item['soname'])==item['build_id']
                for item in identities['BASE'].values()), 'perf DSO identity mismatch')
    result=defaultdict(list)
    mmaps=defaultdict(list)
    rejected=Counter()
    for line in stem.with_suffix('.script').read_text().splitlines():
        require('PERF_RECORD_LOST' not in line,'lost perf event: '+str(stem))
        if match:=maps.search(line):
            pid,begin,length,offset,perms,file=match.groups()
            lo=int(begin,16)
            mmaps[pid].append((lo,lo+int(length,16),int(offset,16),perms,file))
        if match:=samples[method].search(line):
            pid,addr,file=match.groups()
            name=names.get(Path(file).name)
            if name is None or '/BASE-A/' not in file:
                continue
            addr=int(addr,16)
            addr=addr&~1 if method=='S' else addr
            for lo,hi,off,permissions,actual in reversed(mmaps[pid]):
                if actual==file and lo<=addr<hi and (method=='F' or 'x' in permissions):
                    offset=addr-lo+off
                    if offset < Path(identities['BASE'][name]['path']).stat().st_size:
                        result[name].append(offset)
                    else:
                        rejected[name+'.outside-file']+=1
                    break
            else:
                rejected[name+'.unmapped']+=1
    return result,rejected

def resident_file_pages():
    result={}
    key=None
    for line in (work/'collect-sf-stdout.txt').read_text().splitlines():
        if line.startswith('@@ residency='):
            run,soname=line.partition('=')[2].split('/')
            key=run,names[soname]
        if key and line.startswith('resident_pages='):
            result[key]={int(page) for page in line.partition('=')[2].split(',') if page}
            key=None
    require(len(result)==2*K*len(lib_names), 'incomplete residence evidence')
    return result

residence=resident_file_pages()
by_source={arm:{name:[] for name in lib_names} for arm in ('OF','TF','SO','FT')}
f_pages={name:[] for name in lib_names}
t_observed={}
run_samples=[]
per_symbol={}
for name,text in elf['BASE'].items():
    per_symbol[name]={}
    for symbol in text.functions:
        if symbol.size:
            span=layout.file_spans(text,[(symbol.address,symbol.address+symbol.size)])
            if span:
                per_symbol[name].setdefault(symbol.name,[]).extend(span)
for i in range(1,K+1):
    s,rejected_s=target_file_samples('S',i)
    f,rejected_f=target_file_samples('F',i)
    require(not any(key.endswith('.unmapped') for key in rejected_f) and
            not any(key.endswith('.unmapped') for key in rejected_s),
            'perf target sample lacks active mapping')
    summary=dict(run=i,s_rejected=dict(rejected_s),f_rejected=dict(rejected_f),dso={})
    for name in lib_names:
        by_source['OF'][name].append(list(dict.fromkeys(
            alias for occurrence in entry[i-1]['providers'][name] for alias in occurrence['aliases'])))
        first_s={}
        for file,spans in per_symbol[name].items():
            hits=[j for j,off in enumerate(s[name]) if any(lo<=off<hi for lo,hi in spans)]
            if hits: first_s[file]=min(hits)
        by_source['SO'][name].append(sorted(first_s,key=lambda key:(first_s[key],key)))
        raw_pages=list(dict.fromkeys(off//4096 for off in f[name]))
        if 0 in residence[f'F-{i:02}',name] and 0 not in raw_pages: raw_pages.insert(0,0)
        f_pages[name].append(raw_pages)
        ranks={page:index for index,page in enumerate(raw_pages)}
        first_f={}
        for file,spans in per_symbol[name].items():
            hits=[ranks[page] for lo,hi in spans for page in range(lo//4096,(hi-1)//4096+1) if page in ranks]
            if hits: first_f[file]=min(hits)
        by_source['FT'][name].append(sorted(first_f,key=lambda key:(first_f[key],key)))
        summary['dso'][name]=dict(samples=len(s[name]),unique_sampled_symbols=len(first_s),
            fault_samples=len(f[name]),unique_file_pages=len(raw_pages),exit_resident=len(residence[f'F-{i:02}',name]))
    run_samples.append(summary)
save(stage/'sample-runs.json',run_samples)
save(stage/'f-pages.json',f_pages)

for name in lib_names:
    out=stage/name
    out.mkdir()
    compiled=out/'T.profdata'
    command([*reader,'merge','--num-threads=1','--temporal-profile-trace-reservoir-size=10',
          '--temporal-profile-max-trace-length=1000000','-o',compiled,
          *(run['providers'][name]['path'] for run in temporal)],out/'T-merge.json')
    traces=command([*reader,'show','--temporal-profile-traces',compiled])
    (out/'T-traces.txt').write_text(traces)
    require('Temporal Profile Traces (samples=10 seen=10):' in traces,'T reservoir omitted a run')
    ordered=[]
    for count,lines in re.findall(r'^  Temporal Profile Trace \d+ \(weight=\d+ count=(\d+)\):\n((?:    [^\n]+\n)+)',traces,re.M):
        events=lines.splitlines()
        require(len(events)==int(count) and int(count)<settings['temporal_max_length'],'truncated T trace')
        ordered.append(list(dict.fromkeys(layout.profile_symbol(x.strip()) for x in events)))
    require(len(ordered)==K,'T trace count mismatch')
    by_source['TF'][name]=ordered
    t_observed[name]=layout.temporal_names(traces)
    prof_order=out/'T-profdata-order.txt'
    command([*reader,'order',compiled,'-o',prof_order],out/'T-order.json')
    sources['TL'][name]=layout.parse_function_order(prof_order.read_text())
    sources['BP'][name]=t_observed[name]

def median_list(runs,text):
    positions=defaultdict(list)
    offsets={}
    for symbol in text.functions:
        offsets.setdefault(symbol.name,symbol.address)
        offsets.setdefault(layout.profile_symbol(symbol.name),symbol.address)
    for run in runs:
        for rank,name in enumerate(run):
            positions[name].append(rank)
    return sorted(positions,key=lambda n:(statistics.median(positions[n]),offsets.get(n,float('inf')),n))
def compare_lists(first,second):
    set_first,set_second=set(first),set(second)
    ranks={value:index for index,value in enumerate(second)}
    shared=[ranks[v] for v in first if v in ranks]
    return dict(jaccard=len(set_first&set_second)/max(1,len(set_first|set_second)),
                kendall_tau_b=layout.kendall_address_tau(shared))
stability={}
for arm,dsos in by_source.items():
    stability[arm]={}
    for name,runs in dsos.items():
        require(len(runs)==K,'training sequence missing')
        combined=median_list(runs,elf['BASE'][name])
        require(combined,'no admitted names for order '+arm+'/'+name)
        sources[arm][name]=combined
        stability[arm][name]=dict(runs=runs,full_list=combined,union_names=len(set().union(*runs)),
            per_run_vs_full=[compare_lists(row,combined) for row in runs],
            leave_one_out=[compare_lists(median_list(runs[:i]+runs[i+1:],elf['BASE'][name]),combined) for i in range(K)],
            observed_union_by_k=[len(set().union(*runs[:i])) for i in range(1,K+1)])
save(stage/'stability.json',stability)
save(stage/'rankings.json',sources)
save(stage/'base-build-identity.json',identities['BASE'])

outputs={}
for name in lib_names:
    out=stage/name
    frozen=out/'frozen-links'
    shutil.copytree(attempt/'BASE/relink'/name/'inputs',frozen,copy_function=os.link,
                    ignore=shutil.ignore_patterns('m6-relink'))
    outputs[name]={}
    for arm in ('DEF','OF','TL','TF','BP','SO','FT'):
        if arm=='DEF':
            runtime=Path(identities['BASE'][name]['path'])
            symbols=Path(identities['BASE'][name]['debug_path'])
            evidence={}
        else:
            symbols=out/(arm+'.linked.so')
            if arm=='BP':
                evidence=relink.replay(frozen,lld,symbols,launcher=loader,temporal_profile=out/'T.profdata')
            else:
                orderfile=out/(arm+'.order')
                orderfile.write_text(''.join(n+'\n' for n in sources[arm][name]))
                evidence=relink.replay(frozen,lld,symbols,launcher=loader,orderfile=orderfile)
            runtime=out/(arm+'.runtime.so')
            command([*loader,strip_tool,'--strip-unneeded','-o',runtime,symbols],out/(arm+'-strip.json'))
        text=layout.inspect_elf(runtime,symbols)
        outputs[name][arm]=dict(runtime=str(runtime),symbols=str(symbols),sha256=sha256(runtime),build_id=text.build_id,
            source_lines=len(sources.get(arm,{}).get(name,[])),
            lld_warning_lines=len(re.findall(r'(?m)^.*warning:',evidence.get('stderr',''))))
    require(len({row['build_id'] for row in outputs[name].values()})>=2,'layout replay has no effect')
save(stage/'layout-artifacts.json',outputs)
print({n:{a:x['build_id'] for a,x in arms.items()} for n,arms in outputs.items()})
