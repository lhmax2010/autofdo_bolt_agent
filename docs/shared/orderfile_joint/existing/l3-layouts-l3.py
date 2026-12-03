"""Freeze per-DSO L3 source lists and replay the accepted code-family links."""
from collections import defaultdict
import re
import statistics
import subprocess
import sys
from pathlib import Path

from afdo_wf import launch_layout as layout, layout_relink as relink
from afdo_wf.common import json_load, require, save, sha256

DSOS=('avcodec','avformat','avutil')
EVENT_MAP=re.compile(r'^\s*(\d+)/\d+\s+[\d.]+:\s+PERF_RECORD_MMAP2?\s+\d+/\d+: \[(0x[0-9a-f]+)\((0x[0-9a-f]+)\) @ (0x[0-9a-f]+|0)[^\]]*\]: (\S+) (\S+)\s*$')
FAULT=re.compile(r'^\s*(\d+)/\d+\s+[\d.]+:\s+(?:page-faults|major-faults):\s+([0-9a-f]+) \(([^()]+)\)')
K=10


def execute(argv, receipt=None):
    command=list(map(str,argv))
    result=subprocess.run(command,capture_output=True,text=True)
    if receipt:
        save(receipt,dict(argv=command,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
    require(result.returncode==0,'L3 command failed: '+str(receipt or command))
    return result.stdout


def inspections(identities):
    result={}
    for dso,row in identities.items():
        require(sha256(row['path'])==row['sha256'] and sha256(row['debug_path'])==row['debug_sha256'],
                'collector or frozen DEF ELF changed')
        text=layout.inspect_elf(row['path'],row['debug_path'])
        require(text.build_id==row['build_id'],'collector ELF build ID changed')
        result[dso]=text
    return result


def summarize_names(runs, definition):
    positions=defaultdict(list)
    known={}
    for symbol in definition.functions:
        known.setdefault(symbol.name,symbol.address)
        known.setdefault(layout.profile_symbol(symbol.name),symbol.address)
    for names in runs:
        for rank,name in enumerate(names):
            positions[name].append(rank)
    order=sorted(positions,key=lambda n:(statistics.median(positions[n]),known.get(n,float('inf')),n))
    require(order,'empty L3 startup order')
    return order


def native_faults(raw, identities, remote_base):
    paths={remote_base+'/'+row['soname']:dso for dso,row in identities.items()}
    raw_ids=raw.with_suffix('.buildids').read_text()
    builds={path:digest for digest,path in re.findall(r'(?m)^([0-9a-f]{40}) +([^\n]+)$',raw_ids)}
    require(all(builds.get(file)==identities[dso]['build_id'] for file,dso in paths.items()),
            'native F build IDs differ from manifest')
    maps=defaultdict(list)
    pages={name:[] for name in identities}
    for line in raw.with_suffix('.script').read_text().splitlines():
        require('PERF_RECORD_LOST' not in line,'native F events lost')
        if match:=EVENT_MAP.search(line):
            pid,begin,length,offset,permissions,path=match.groups()
            if path in paths:
                start=int(begin,16)
                maps[pid].append((start,start+int(length,16),int(offset,16),permissions,path))
        if match:=FAULT.search(line):
            pid,addr,path=match.groups()
            if path not in paths:
                continue
            index=int(addr,16)
            matching=next((index-start+off for start,stop,off,_,actual in reversed(maps[pid])
                           if actual==path and start<=index<stop),None)
            require(matching is not None,'F target event lacks a live mapping')
            dso=paths[path]
            if matching < Path(identities[dso]['path']).stat().st_size:
                page=matching//4096
                if page not in pages[dso]:
                    pages[dso].append(page)
    return pages


def source_files(root, run, l2):
    attempt=run/'attempt'
    data=run/'collect-l3'
    out=run/'sources'
    out.mkdir()
    a_ids=json_load(attempt/'A_DEF/elf-manifest.json')
    a=inspections(a_ids)
    ca=inspections(json_load(attempt/'C_A/elf-manifest.json'))
    temporal=inspections(json_load(attempt/'P1_PGOGEN/elf-manifest.json'))
    captures=[data/f'C_A-{n:02}.entry' for n in range(1,K+1)]
    entry=layout.freeze_entry_providers(captures,ca)
    save(out/'entry-providers.json',entry)
    tool=json_load(root/'temp/m1-ffmpeg-rpi4-thumb-01/attempt-11/job.json')['profdata']
    def binary_ids(path):
        text=execute([*tool,'show','--binary-ids',path])
        match=re.search(r'^Binary IDs:[ \t]*\n((?:[0-9a-f]+\n?)+)',text,re.M)
        return match[1].splitlines() if match else ()
    runs=[[path for path in sorted(data.iterdir()) if path.name.startswith(f'P1_PGOGEN-{n:02}.')
          and path.suffix=='.profraw'] for n in range(1,K+1)]
    observed=layout.freeze_temporal_providers(runs,temporal,binary_ids)
    save(out/'temporal-providers.json',observed)
    merge=['merge','--num-threads=1','--temporal-profile-trace-reservoir-size=10',
           '--temporal-profile-max-trace-length=1000000']
    compiled=out/'p1-compile.profdata'
    compile_inputs=[row['providers'][name]['path'] for row in observed for name in DSOS]
    compilation_merge=[part.replace('size=10','size=30') for part in merge]
    execute([*tool,*compilation_merge,'-o',compiled,*compile_inputs],out/'compile-merge.json')
    indexed=execute([*tool,'show','--profile-version','--counts','--all-functions',compiled])
    (out/'compile-counts.txt').write_text(indexed)
    families={'A':{},'P1':{}}
    u_lists=json_load(l2/'layouts/rankings.json')
    native=[native_faults(data/f'A_DEF-F-{n:02}',a_ids,
                          '/opt/afdo_agent/work/m6-l3-20261202/A_DEF') for n in range(1,K+1)]
    residency=(run/'collect-l3-stdout.txt').read_text()
    for symbol in a:
        soname=a_ids[symbol]['soname']
        for index,pages in enumerate(native,1):
            match=re.search(r'@@ residency='+f'{index:02}/'+re.escape(soname)+r'\n[^\n]*\nresident_pages=([0-9,]*)',
                            residency)
            require(match is not None,'F residency receipt missing')
            final=match[1].split(',')
            if '0' in final and 0 not in pages[symbol]:
                pages[symbol].insert(0,0)
    save(out/'a-native-f.json',native)
    for name in DSOS:
        folder=out/name
        folder.mkdir()
        e=[[alias for item in row['providers'][name] for alias in item['aliases']] for row in entry]
        order_e=summarize_names([list(dict.fromkeys(x)) for x in e],a[name])
        orders_f=[]
        for run_pages in native:
            ranks={page:rank for rank,page in enumerate(run_pages[name])}
            first={}
            for function in a[name].functions:
                if not function.size: continue
                ranges=layout.file_spans(a[name],[(function.address,function.address+function.size)])
                hits=[ranks[p] for lo,hi in ranges for p in range(lo//4096,(hi-1)//4096+1) if p in ranks]
                if hits: first[function.name]=min(min(hits),first.get(function.name,float('inf')))
            orders_f.append(sorted(first,key=lambda symbol:(first[symbol],symbol)))
        order_f=summarize_names(orders_f,a[name])
        families['A'][name] = dict(OF=order_e,FT=order_f,**{'OF-X':u_lists['OF'][name],
            'TL':u_lists['TL'][name], 'TL-NOCG':u_lists['TL'][name]},
            BP=str(l2/'layouts'/name/'T.profdata'))
        prof=folder/'p1-startup.profdata'
        execute([*tool,*merge,'-o',prof,*(r['providers'][name]['path'] for r in observed)],folder/'temporal-merge.json')
        trace=execute([*tool,'show','--temporal-profile-traces',prof])
        (folder/'temporal-traces.txt').write_text(trace)
        require('Temporal Profile Traces (samples=10 seen=10):' in trace,'temporal collection reservoir lost a run')
        require(all(int(x)<1000000 for x in re.findall(r'weight=\d+ count=(\d+)',trace)),'temporal trace truncated')
        tl=folder/'p1-temporal-order.txt'
        execute([*tool,'order',prof,'-o',tl],folder/'temporal-order.json')
        families['P1'][name]=dict(TL=layout.parse_function_order(tl.read_text()),BP=str(prof))
    save(out/'families.json',families)
    save(run/'p1-profile-lock.json',dict(compile=dict(path=str(compiled),sha256=sha256(compiled)),
         counts=sha256(out/'compile-counts.txt'),training_runs=K,raw_coverage=observed,
         orders_sha256=sha256(out/'families.json')))


def emit_layouts(root, run, l2):
    source=run/'sources'
    definitions=json_load(source/'families.json')
    profile_lock=json_load(run/'p1-profile-lock.json')
    require(sha256(source/'families.json')==profile_lock['orders_sha256'],'L3 source ordering changed')
    published=json_load(run/'job.json')['parameters']
    require(sha256(published['path'])==published['sha256'],'L3 schedule SHA changed')
    schedule=json_load(published['path'])['williams']['families']
    out=run/'layouts'
    out.mkdir()
    tool=root/'temp/m6-launch-layout-20261201/tool/usr/bin/ld.lld'
    loader_root=root/'temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0'
    loader=[loader_root/'lib64/ld-linux-x86-64.so.2','--library-path',f'{loader_root}/usr/lib64:{loader_root}/lib64']
    strip=loader_root/'usr/bin/llvm-strip'
    entries={}
    families=json_load(run/'job.json')['families']
    for family in families:
        mapping=definitions[family]
        stage=run/'attempt'/f'{family}_DEF'
        ids=json_load(stage/'elf-manifest.json')
        inspections(ids)
        for dso in DSOS:
            identity=ids[dso]
            frozen=stage/'relink'/dso/'inputs'
            sealed=json_load(frozen/'sealed.json')
            profile=json_load(run/'job.json')['afdo'] if family=='A' else profile_lock['compile']
            require(sealed['compile_profile_sha256']==profile['sha256'],'L3 linker freeze lacks correct compile profile')
            folder=out/family/dso
            folder.mkdir(parents=True)
            for arm in schedule[family]['arm_by_number']:
                mode=arm.split('-',1)[1]
                entry=entries.setdefault(arm,{})
                if mode=='DEF':
                    entry[dso]=identity|{'runtime':identity['path'],'symbols':identity['debug_path']}
                    continue
                inputs={}
                if mode=='BP':
                    inputs['temporal_profile']=mapping[dso][mode]
                elif mode!='NOCG':
                    report_order=folder/(mode+'.order')
                    report_order.write_text(''.join(name+'\n' for name in mapping[dso][mode]))
                    inputs['orderfile']=report_order
                if mode in ('NOCG','TL-NOCG'):
                    inputs['nocg']=True
                symbols=folder/(mode+'.linked.so')
                runtime=folder/(mode+'.runtime.so')
                proof=relink.replay(frozen,tool,symbols,launcher=loader,**inputs)
                execute([*loader,strip,'--strip-unneeded','-o',runtime,symbols],folder/(mode+'-strip.json'))
                text=layout.inspect_elf(runtime,symbols)
                entry[dso]=dict(runtime=str(runtime),symbols=str(symbols),soname=identity['soname'],
                    sha256=sha256(runtime),build_id=text.build_id,link_receipt_sha256=sha256(symbols.with_suffix('.so.json')),
                    lld_warning_lines=len(re.findall(r'(?m)^.*warning:',proof.get('stderr',''))))
    save(out/'manifest.json',entries)


if __name__=='__main__':
    root,run,l2=map(Path,sys.argv[2:5])
    {'sources':source_files,'links':emit_layouts}[sys.argv[1]](root,run,l2)
