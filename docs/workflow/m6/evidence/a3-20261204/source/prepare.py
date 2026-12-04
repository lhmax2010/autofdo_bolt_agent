from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

from elftools.elf.elffile import ELFFile
from a3_temporal import proftext, sequences

root=Path.cwd().resolve()
work=root/'temp/m6-a3-20261204'
frozen=root/'temp/m6-p1-verification-report-20261202/docs'
assets=frozen/'shared/orderfile_joint'
local=root/'shared/orderfile_joint_assets/20261204/A-DEF'
llvm_root=root/'temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0'
linker=root/'temp/m6-launch-layout-20261201/tool/usr/bin/ld.lld'
afdo='bab0130ccf4b72952092cfbdcd0c19b820bb2e85cb7843d9ecff667225be8485'
dsos=('avcodec','avformat','avutil')
base=frozen/'workflow/m6/evidence/l3-a-20261202/layouts-manifest.json'
prior=json.loads(base.read_text())
m1=json.loads((root/'temp/m1-ffmpeg-rpi4-thumb-01/attempt-11/job.json').read_text())
rows=[json.loads(line) for line in (assets/'entry/C_A.jsonl').read_text().splitlines()]
actual=json.loads((assets/'objects/publication-identity.json').read_text())['A-DEF']['elf']
order_manifest=json.loads((assets/'lists/manifest.json').read_text())
a2=frozen/'workflow/m6/evidence/a2-order-seal-20261203'
a2_info=json.loads((a2/'order-seal.json').read_text())
pinned_linker='332c68b5da35dd8faa120ac609b94d62570492ea03f9460f88985d13f590b8a3'

def sha(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def save(path,data):
    tmp=path.with_suffix('.pending')
    tmp.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    tmp.replace(path)

def exec_(args,cwd=None,env=None):
    return subprocess.run([str(a) for a in args],check=True,cwd=cwd,env=env,
                          capture_output=True,text=True,timeout=140).stdout

def funcs(path):
    with path.open('rb') as f:
        elf=ELFFile(f)
        sec=elf.get_section_by_name('.text')
        text=(sec['sh_addr'],sec['sh_size'])
        names=defaultdict(set)
        thunk=set()
        for sym in elf.get_section_by_name('.symtab').iter_symbols():
            start=sym['st_value']&~1
            if sym['st_info']['type']=='STT_FUNC' and sym['st_size'] and text[0]<=start<sum(text):
                names[sym.name].add((start,start+sym['st_size']))
            if re.search(r'(?:Thunk|Veneer)',sym.name) and sym.name.startswith('__'):
                thunk.add(start)
        return names,dict(text_bytes=text[1],file_bytes=path.stat().st_size,thunks=len(thunk),
          loads=[{k:s[k] for k in ('p_flags','p_offset','p_vaddr','p_filesz','p_memsz','p_align')}
                 for s in elf.iter_segments() if s['p_type']=='PT_LOAD'])

def coverage(names, ordered):
    intervals=sorted({span for n in ordered for span in names.get(n,())})
    size=end=0
    for lo,hi in intervals:
        size+=max(0,hi-max(lo,end))
        end=max(hi,end)
    return size, [n for n in ordered if n in names]

def setup(short):
    dso='lib'+short
    folder=work/'links'/short
    folder.mkdir()
    sealed=local/dso
    hdr=json.loads((sealed/'sealed.json').read_text())
    assert hdr['compile_profile_sha256']==afdo and hdr['linker_sha256']==pinned_linker
    release,_=funcs(sealed/'reference.so')
    dst=folder/'inputs'
    for name,digest in hdr['members'].items():
        old=sealed/'inputs'/name
        assert sha(old)==digest
        here=dst/name
        here.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(old,here)
    cwd=dst/short
    def inputs():
        found={name:sha(dst/name) for name in hdr['members']}
        assert found==hdr['members']
        return hashlib.sha256(json.dumps(found,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    input_fingerprint=inputs()
    order={}
    for tag in ('OF','TL'):
        info=next(item for item in order_manifest if (item['family'],item['dso'],item['arm'])==('A',short,tag))
        src=assets/info['file']
        assert sha(src)==info['sha256']
        order[tag]=src
    order['OFH']=a2/short/'OFH.order'
    assert sha(order['OFH'])==a2_info['dsos'][short]['OFH_sha256']
    profile_receipt={}
    try:
        traces,excluded=sequences(rows,set(release),actual[short]["soname"])
        assert len(traces)==10
        source=folder/'startup.proftext'
        source.write_text(proftext(traces))
        profile=folder/'startup.profdata'
        exec_([*m1['profdata'],'merge','--num-threads=1','--temporal-profile-trace-reservoir-size=10','-o',profile,source])
        reread=exec_([*m1['profdata'],'show','--temporal-profile-traces',profile])
        assert 'samples=10 seen=10' in reread and 'unknown' not in reread
        (folder/'temporal-show.txt').write_text(reread)
        raw=folder/'temporal.order'
        exec_([*m1['profdata'],'order',profile,'-o',raw])
        names=[line for line in raw.read_text().splitlines() if line and not line.startswith('#')]
        assert set(names)=={name for trace in traces for name in trace} and len(names)==len(set(names))
        order['TLM']=folder/'TLM.order'
        order['TLM'].write_text('\n'.join(names)+'\n')
        profile_receipt=dict(sha256=sha(profile),temporal_text_sha256=sha(source),runs=[len(t) for t in traces],
                             excluded=excluded,order_sha256=sha(order['TLM']))
    except (subprocess.SubprocessError,ValueError,AssertionError) as exc:
        profile_receipt=dict(error=str(exc) or repr(exc))
    result={}
    startup_names=order['OF'].read_text().splitlines()
    strip=llvm_root/'usr/bin/llvm-strip'
    env={**os.environ,'LD_LIBRARY_PATH':f'{llvm_root}/usr/lib64:{llvm_root}/lib64'}
    for tag in ('DEF','OF','OFH','TL','TLM','BPM'):
        try:
            linked=folder/(tag+'.linked.so')
            mapfile=folder/(tag+'.map')
            opts=[]
            source_names=[]
            if tag=='BPM':
                if 'error' in profile_receipt: raise ValueError(profile_receipt['error'])
                shutil.copyfile(profile,cwd/'a3-startup.profdata')
                opts=['--irpgo-profile=a3-startup.profdata','--bp-startup-sort=function','--verbose-bp-section-orderer']
                source_names=order['TLM'].read_text().splitlines()
            elif tag!='DEF':
                source=order[tag]
                name=f'a3-{tag}.order'
                shutil.copyfile(source,cwd/name)
                opts=[f'--symbol-ordering-file={name}']
                source_names=source.read_text().splitlines()
            argv=[str(llvm_root/'lib64/ld-linux-x86-64.so.2'),'--library-path',f'{llvm_root}/usr/lib64:{llvm_root}/lib64',str(linker),'@response.txt','--why-extract=',*opts,'-o',str(linked),'-Map',str(mapfile)]
            process=subprocess.run(argv,env=env,cwd=cwd,capture_output=True,text=True,timeout=100)
            save(folder/(tag+'-link.json'),dict(argv=argv,exit_code=process.returncode,stderr=process.stderr,
                stdout=process.stdout,closure_sha256=input_fingerprint,response_sha256=sha(cwd/'response.txt')))
            assert process.returncode==0,process.stderr
            # OF/TL historic measured artifacts retain their accepted strip style and identity.
            runtime=folder/(tag+'.runtime.so')
            if tag=='DEF':
                assert sha(linked)==sha(sealed/'reference.so')
            elif tag in ('OF','TL'):
                assert sha(linked)==sha(prior[f'A-{tag}'][short]['symbols'])
            exec_([llvm_root/'lib64/ld-linux-x86-64.so.2','--library-path',
                   f'{llvm_root}/usr/lib64:{llvm_root}/lib64',strip,'--strip-unneeded','-o',runtime,linked],env=env)
            if tag in ('OF','TL'):
                assert sha(runtime)==prior[f'A-{tag}'][short]['sha256']
            names,_=funcs(linked)
            _, layout=funcs(linked)
            layout['file_bytes']=runtime.stat().st_size
            covered, matched=coverage(names,source_names)
            map_payload=mapfile.read_text()
            map_matches=[name for name in matched if re.search(r'(?m)\s'+re.escape(name)+r'\s*$',map_payload) or f':(.text.{name})' in map_payload or f':(.text.unlikely.{name})' in map_payload]
            map_bytes,_=coverage(names,map_matches)
            if tag=='BPM':
                verbose=re.search(r'Functions for startup: (\d+) \((\d+) bytes\)',process.stdout+process.stderr)
                assert verbose,'BP startup placement report absent'
                effective=min(int(verbose[2]),map_bytes)
                layout['startup_verbose_count']=int(verbose[1])
                layout['startup_verbose_bytes']=int(verbose[2])
            else:
                effective=map_bytes
            if tag=='TLM':
                assert map_matches,'TLM map lacks all matched symbols'
                # The name list enters LLD's explicit priority table. The final
                # positive-size symbol ranges corroborate the physical placement.
                layout['startup_last_end']=max(hi for n in map_matches for _,hi in names[n])
            if tag=='BPM':
                assert len(map_matches)>0
            result[tag]=dict(runtime=str(runtime),soname=actual[short]['soname'],runtime_sha256=sha(runtime),
                link_sha256=sha(linked),map_sha256=sha(mapfile),closure_sha256=input_fingerprint,
                order_sha256=sha(order[tag]) if tag in order else None,
                coverage_bytes=effective,map_selected_bytes=map_bytes,matched_names=len(matched),
                map_symbols=len(map_matches),layout=layout,linker_warnings=process.stderr.count('warning:'))
        except (AssertionError,ValueError,KeyError,subprocess.SubprocessError) as exc:
            result[tag]=dict(error=str(exc) or repr(exc))
    for tag in ('TLM','BPM'):
        if 'error' not in result[tag] and 'error' not in result['OF']:
            result[tag]['coverage_pass']=result[tag]['coverage_bytes']*100>=result['OF']['coverage_bytes']*99
    assert inputs()==input_fingerprint
    return short,dict(arms=result,profile=profile_receipt)

if __name__=='__main__':
    assert sha(linker)==pinned_linker
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=dict(pool.map(setup,dsos))
    save(work/'evidence/host-gates.json',results)
