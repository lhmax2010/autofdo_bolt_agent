"""Replay the frozen FFmpeg and EFL link steps with private output paths."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,sys
from collections import Counter
D=Path(__file__).resolve().parents[1];W=D.parents[1];T=W/'temp'
E3=T/'efl-e3-night-20261208';E2=T/'efl-e2-20261204';A3=T/'m6-a3-20261204'
SDK=T/'GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0'
os.environ['E3_WORK']=str(E3);sys.path.insert(0,str(E3/'code'))
from hostlink import driver_argv,dirkey,inputs_hash,link_recipe,published,sha,write,now,sandbox
from map_proof import audit,map_entries,root
from arms import linked_objects,build_id,Functions,bundle
from config import load,E0,E1
patch=D/'evidence/0001-lld-elf-bp-arm-mapping-symbol.patch'
tool=T/'tools'/('lld-bp-mapsym-'+sha(patch)[:12])/'ld.lld'
def run(args,cwd=None):
 r=subprocess.run(args,capture_output=True,text=True,cwd=cwd)
 if r.returncode:raise RuntimeError(f'{args[0]} rc={r.returncode}: '+(r.stderr+r.stdout)[-2400:])
 return r
def ffmpeg():
 frozen=load(A3/'evidence/host-gates.json')
 dst=D/'ffmpeg';rows={}
 for dso,info in frozen.items():
  work=A3/'links'/dso;staging=D/'ffmpeg-inputs'/dso;cwd=staging/dso;rows[dso]={}
  sealed=W/'shared/orderfile_joint_assets/20261204/A-DEF'/('lib'+dso)
  for rel,digest in load(sealed/'sealed.json')['members'].items():
   source=sealed/'inputs'/rel;dest=staging/rel;assert sha(source)==digest
   dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.exists():dest.symlink_to(source)
  for source in (work/'inputs'/dso).glob('a3-*'):
   dest=cwd/source.name
   if not dest.exists():dest.symlink_to(source)
  for arm in ('DEF','OF','OFH','TL','TLM','BPM'):
   rec=load(work/(arm+'-link.json'));assert sha(cwd/'response.txt')==rec['response_sha256']
   pair={}
   for kind in ('original','patched'):
    out=dst/dso/arm/kind;out.mkdir(parents=True,exist_ok=True)
    argv=rec['argv'][:];idx=argv.index('@response.txt')-1
    if kind=='patched':argv[idx]=str(tool)
    argv[argv.index('-Map')+1]=str(out/'link.map');argv[argv.index('-o')+1]=str(out/'linked.elf')
    res=run(argv,cwd);(out/'verbose.txt').write_text(res.stderr+res.stdout)
    pair[kind]=dict(elf_sha256=sha(out/'linked.elf'),map_sha256=sha(out/'link.map'),verbose=res.stderr)
   pair['sealed_sha256']=info['arms'][arm]['link_sha256'];pair['verified_original']=pair['original']['elf_sha256']==pair['sealed_sha256']
   pair['identical']=pair['original']['elf_sha256']==pair['patched']['elf_sha256']
   rows[dso][arm]=pair;write(D/'evidence/ffmpeg.json',rows)
   if arm=='BPM' and not pair['identical']:explain(dso,arm,pair,cwd)
   write(D/'evidence/ffmpeg.json',rows)
def explain(dso,arm,pair,cwd):
 paths={};pref={};seqs={};names=(A3/'links'/dso/'TLM.order').read_text().splitlines()
 for k in ('original','patched'):
  p=D/'ffmpeg'/dso/arm/k;paths[k]=p
  n=int(re.search(r'Functions for startup: (\d+)',pair[k]['verbose'])[1])
  entries=map_entries(p/'link.map')['.text'];seqs[k]=[s['section'] for s in entries if not s['section'].startswith('<internal>:')];pref[k]={s['section'] for s in entries[:n]}
  assert sum(s['size'] for s in entries[:n])==int(re.search(r'Functions for startup: \d+ \((\d+) bytes',pair[k]['verbose'])[1])
 added=sorted(pref['patched']-pref['original']);removed=sorted(pref['original']-pref['patched'])
 import functools
 from elftools.elf.elffile import ELFFile
 @functools.lru_cache(maxsize=64)
 def table(obj):
  src=cwd/obj.lstrip('/')
  with src.open('rb') as f:
   elf=ELFFile(f);syms=elf.get_section_by_name('.symtab');data={}
   for sym in syms.iter_symbols():
    sh=sym['st_shndx']
    if isinstance(sh,int) and sym['st_info']['type']!='STT_SECTION':
     data.setdefault(elf.get_section(sh).name,[]).append((sym.name,sym['st_info']['bind'],sym['st_info']['type']))
   return data
 explain_rows=[]
 for label in added:
  obj,section=label.rsplit(':(',1);section=section[:-1]
  if '(' in obj:
   arc,mem=obj.split('(',1);mem=mem[:-1];dest=D/'ffmpeg'/dso/'members'/mem;dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.is_file():dest.write_bytes(subprocess.check_output(['ar','p',cwd/arc.lstrip('/'),mem]))
   obj=os.path.relpath(dest,cwd)
  syms=table(obj).get(section,[])
  masked=bool(syms and re.fullmatch(r'\$[atd](?:\..*)?',syms[0][0]) and syms[0][1:]==('STB_LOCAL','STT_NOTYPE'))
  funcs=[s for s in syms if s[2]=='STT_FUNC']
  explain_rows.append(dict(section=label,first=syms[:1],functions=funcs,masked=masked,trace_match=any(root(s[0]) in {root(n) for n in names} for s in funcs)))
 def shas(p):
  with (p/'linked.elf').open('rb') as stream:
   e=ELFFile(stream)
   return {s.name:dict(addr=int(s['sh_addr']),size=int(s['sh_size']),digest=hashlib.sha256(s.data()).hexdigest() if s['sh_type']!='SHT_NOBITS' else None) for s in e.iter_sections()}
 oldsh,newsh=shas(paths['original']),shas(paths['patched'])
 pair['changed_sections']={n:[oldsh.get(n),newsh.get(n)] for n in sorted(set(oldsh)|set(newsh)) if oldsh.get(n)!=newsh.get(n)}
 pair['same_input_section_inventory']=Counter(seqs['original'])==Counter(seqs['patched'])
 pair['same_residual_input_order']=[s for s in seqs['original'] if s not in pref['original']|pref['patched']]==[s for s in seqs['patched'] if s not in pref['original']|pref['patched']]
 pair.update(added=explain_rows,removed=removed,added_count=len(added),removed_count=len(removed),all_added_masked=all(r['masked'] and r['trace_match'] for r in explain_rows))
def efl():
 targets=load(E2/'host/provider-targets.json');frozen=published('linked-object-identities.json');attest=load(E3/'evidence/arm-check.json')
 corr=load(E3/'evidence/corrected.json');old=published('arm-gates-host.json')
 inputs={};cache={};rows={};total=0;remaining=[]
 old_missing={(v['provider'],v['name']):v for v in load(E3/'evidence/lost.json')}
 sys.path.insert(0,str(next((E0/'materialized4/usr/lib').glob('python*/site-packages/mesonbuild')).parent))
 from mesonbuild.scripts.depfixer import fix_elf
 tree=D/'bundles/BPM-ALL'
 if not tree.exists():
  staging=D/'bundles'/('base-'+str(os.getpid()))
  shutil.copytree(E1/'board/DEF',staging,symlinks=True)
  staging.rename(tree)
 for provider,target in targets.items():
  key=dirkey(provider);r=corr.get(provider);inp=E3/'output'/key if r else D/'tmp'
  driver,flags,objs,ld=link_recipe(target);inputs.update(inputs_hash(target));rows[provider]={}
  for arm in ('DEF','OF-ALL','TLM-ALL','BPM-ALL'):
   priv=D/'efl'/arm/key;priv.mkdir(parents=True,exist_ok=True)
   opts=[];ref=E2/'host/DEF'/key;src=inp
   names=[]
   if old['OF-ALL']['providers'][provider]['listed'] and arm=='OF-ALL':
    src=E2/'host/lists'/key;opts=['-Wl,--symbol-ordering-file=/mnt/OF-ALL.txt'];ref=E2/'host/OF-ALL'/key
   if r and arm=='TLM-ALL':
    opts=['-Wl,--symbol-ordering-file=/mnt/TLM-ALL.txt'];ref=(E3/'output/tlm' if r['changed_ranks'] else E2/'host/TLM-ALL')/key
   if r and arm=='BPM-ALL':
    assert sha(src/'temporal.profdata')==r['profile'];opts=['-Wl,--irpgo-profile=/mnt/temporal.profdata','-Wl,--bp-startup-sort=function','-Wl,--verbose-bp-section-orderer'];names=(src/'TLM-ALL.txt').read_text().splitlines()
   args=[*flags,'-o','/var/tmp/linked.elf',*objs,*ld,*opts,'-Wl,-Map,/var/tmp/link.map']
   box=sandbox(src);box[box.index('/var/tmp')-1]=str(priv);box[box.index('/tmp')-1]=str(D/'tmp')
   plan=run([*box,'/usr/bin/'+driver,'-###',*args])
   steps=[driver_argv(l) for l in plan.stderr.splitlines() if l.startswith(' "')]
   assert len(steps)==1 and steps[0][0].endswith('/ld.lld')
   box=box[:box.index('--')]
   res=run([*box,'--ro-bind',str(SDK),'/tmp/sdk','--ro-bind',str(tool),'/tmp/ld.lld','--','/tmp/sdk/lib64/ld-linux-x86-64.so.2','--argv0','ld.lld','--library-path','/tmp/sdk/usr/lib64:/tmp/sdk/lib64','/tmp/ld.lld',*steps[0][1:]])
   log=res.stderr+res.stdout;(priv/'verbose.txt').write_text(log)
   (priv/'driver.log').write_text(plan.stderr)
   raw=priv/'linked.elf';mapped=linked_objects(priv/'link.map',cache);assert mapped==frozen[provider],(provider,arm,'objects')
   row=dict(sha256=sha(raw),map_sha256=sha(priv/'link.map'),et_rel_members=len(mapped))
   if arm!='BPM-ALL' or not r:
    row['original_sha256']=sha(ref/'linked.elf');row['identical']=row['sha256']==row['original_sha256']
   if arm=='BPM-ALL':
    row.update(audit(raw,priv/'link.map',names,log) if r else dict(covered_function_bytes=0,bp_sections=0));total+=row['covered_function_bytes']
    if r:
     from bisect import bisect_right
     count=next((v['input_sections'] for v in row['sections'] if v['output_section']=='.text'),0)
     prefix=map_entries(priv/'link.map')['.text'][:count];starts=[s['addr'] for s in prefix]
     fs=Functions(raw).names;train=set(names)
     for name in ((E2/'host/lists'/key/'OF-ALL.txt').read_text().splitlines() if old['OF-ALL']['providers'][provider]['listed'] else []):
      if not name:continue
      pos,size=fs[name];i=bisect_right(starts,pos)-1
      if i>=0 and pos+size<=starts[i]+prefix[i]['size']:continue
      old_m=old_missing.get((provider,name),{})
      why='absent from temporal trace' if name not in train else 'traced name outside verified BP prefix'
      remaining.append(dict(provider=provider,name=name,size=size,tags=old_m.get('tags',[]),cause=why,old_input=old_m.get('input')))
    dest=tree/provider.removeprefix('/usr/');shutil.copyfile(raw,dest)
    rp=re.search(r'\((?:RUNPATH|RPATH)\).*?\[([^\]]*)\]',run(['readelf','-dW',raw]).stdout)
    if rp:fix_elf(str(dest),set(x.encode() for x in rp[1].split(':')),b'',False)
    row.update(installed_sha256=sha(dest),build_id=build_id(dest),file_bytes=dest.stat().st_size)
    section_table=run(['readelf','-SW',dest]).stdout
    row['text_bytes']=int(re.search(r'\] \.text\s+PROGBITS\s+\w+\s+\w+\s+([0-9a-fA-F]+)',section_table)[1],16)
   rows[provider][arm]=row;write(D/'evidence/efl.json',rows)
  write(D/'progress.json',dict(stage='EFL regression',provider=provider,completed=len(rows)))
 assert inputs==load(E2/'host/reference-objects.json')
 gate=dict(coverage_bytes=total,of_all_bytes=1030118,threshold_bytes=1019817,providers=len(rows),explicit=len(inputs),members=sum(len(v) for v in frozen.values()),et_rel_differences=0,passed=total>=1019817)
 ff=load(D/'evidence/ffmpeg.json')
 gate['regression_differences']=[str((p,a)) for p,rr in rows.items() for a,v in rr.items() if v.get('identical') is False]
 gate['regression_differences'] += [str((lib,a)) for lib,arms in ff.items() for a,v in arms.items() if not v['verified_original'] or (a!='BPM' and not v['identical'])]
 gate['passed'] &= not gate['regression_differences']
 write(D/'evidence/remaining.json',remaining)
 gate['remaining_of_functions']=len(remaining);gate['remaining_categories']=dict(Counter(m['cause'] for m in remaining))
 write(D/'evidence/gate.json',gate)
 if not gate['passed']:raise ValueError('BPM admission: '+str(gate))
 bundle('BPM-ALL',tree,{p:v['BPM-ALL'] for p,v in rows.items()})
if __name__=='__main__':
 ffmpeg()
 efl()
