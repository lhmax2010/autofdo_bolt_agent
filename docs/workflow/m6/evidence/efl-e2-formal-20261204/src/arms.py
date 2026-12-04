from lists import *
from bisect import bisect_right
import base64,gzip,shutil,tarfile
def audit_map(elf,mapfile,seq):
 funcs=Functions(elf);areas=[];text=None;active=False
 for line in mapfile.read_text().splitlines():
  cols=line.split(None,4)
  if len(cols)!=5 or not re.fullmatch(r'[0-9a-fA-F]+',cols[0]):continue
  a,z=int(cols[0],16),int(cols[2],16);s=cols[-1].strip()
  if re.match(r'^\s*\w+\s+\w+\s+\w+\s+\d+ \.\S*$',line):
   active=(s=='.text')
   if active:text=(a,z)
  elif active and ':(' in s and z:areas.append((a,a+z,s))
 assert text
 if not seq:return dict(listed=0,coverage_bytes=0,text_bytes=text[1])
 spans=[(funcs.names[n][0],sum(funcs.names[n])) for n in seq if n in funcs.names]
 if len(spans)!=len(seq):raise RuntimeError('list names missing after link '+str(set(seq)-set(funcs.names)))
 starts=[a for a,b,s in areas];marked=set()
 for a,b in spans:
  idx=bisect_right(starts,a)-1
  if idx<0 or not areas[idx][0]<=a<b<=areas[idx][1]:raise RuntimeError('no input section for listed symbol '+str((a,b)))
  marked.add(idx)
 end=max(marked);foreign=[s for i,(a,b,s) in enumerate(areas[:end+1]) if i not in marked and '<internal>' not in s and 'thunk' not in s.lower()]
 if foreign:raise RuntimeError('unlisted input sections inside startup prefix '+str(foreign[:12]))
 return dict(listed=len(seq),coverage_bytes=union_bytes(spans),text_bytes=text[1],startup_vma=text[0],last_selected_end=max(b for a,b in spans),prefix_input_sections=end+1)
def linked_objects(mapfile,cache):
 selected=set()
 for line in mapfile.read_text().splitlines():
  if ':(' not in line:continue
  fields=line.split(None,4)
  if len(fields)!=5:continue
  obj=fields[4].split(':(',1)[0].strip()
  if obj=='<internal>' or not re.search(r'\.o$|\.a\(.+\.o\)$',obj):continue
  selected.add(obj)
 result={}
 for obj in sorted(selected):
  if obj not in cache:
   path,_,member=obj.partition('(')
   f=(E0/'materialized4'/os.path.normpath(path).lstrip('/')) if path.startswith('/') else B/path
   if not member:
    data=f.read_bytes()
   else:
    member=member.removesuffix(')')
    with f.open('rb') as stream:thin=stream.read(8)==b'!<thin>\n'
    data=(f.parent/member).read_bytes() if thin else subprocess.check_output(['ar','p',f,member])
   assert data[:4]==b'\x7fELF' and data[16:18]==b'\x01\x00',obj
   cache[obj]=hashlib.sha256(data).hexdigest()
  result[obj]=cache[obj]
 return result
def install(raw,dest,n):
 # Apply Meson's installation-time removal of its build-tree RPATH.
 shutil.copyfile(raw,dest)
 info=subprocess.check_output(['readelf','-dW',raw],text=True)
 rpath=re.search(r'\((?:RUNPATH|RPATH)\).*?\[([^\]]*)\]',info)
 if rpath:
  code='from mesonbuild.scripts.depfixer import fix_elf; import sys; fix_elf(sys.argv[1],set(x.encode() for x in sys.argv[2].split(":")),b"",False)'
  box(['python3','-c',code,'/var/tmp/'+str(dest.relative_to(D/'host')),rpath[1]])
def bundle(arm,tree,members):
 bd=tree.parent
 files=[p for p in sorted(tree.rglob('*')) if p.is_file() and not p.is_symlink() and p.name!='SHA256SUMS']
 (tree/'SHA256SUMS').write_text(''.join(sha(f)+'  '+str(f.relative_to(tree))+'\n' for f in files))
 tar=bd/(arm+'.tar')
 with tarfile.open(tar,'w',dereference=False) as stream:
  for f in sorted(tree.iterdir()):stream.add(f,arcname=f.name)
 enc=base64.b64encode(gzip.compress(tar.read_bytes(),compresslevel=1,mtime=0))
 with (bd/(arm+'.payload')).open('wb') as f:
  for j in range(0,len(enc),512):f.write(enc[j:j+512]+b'\n')
 (bd/(arm+'.lines')).write_text(str((len(enc)+511)//512))
 write(bd/(arm+'-manifest.json'),dict(arm=arm,libraries=members,tar_sha256=sha(tar),tar_bytes=tar.stat().st_size))
def make_arms():
 paths=load(D/'host/provider-targets.json');orig=load(D/'host/reference-objects.json');listing=load(D/'host/lists.json')
 mapped_baseline={};map_sha={}
 base=E1/'board/DEF';bd=D/'host/bundles';bd.mkdir(exist_ok=True);report={}
 for arm in ARMS:
  tree=base if arm=='DEF' else bd/arm
  if arm!='DEF':
   shutil.copytree(base,tree,symlinks=True,dirs_exist_ok=True)
  rows={};arm_objs={};mapped_cache={}
  for n,t in paths.items():
   seq=listing.get(arm,{}).get(n,[]);ref=D/'host/DEF'/dirkey(n)
   folder=relink(n,t,arm,seq) if seq else ref
   raw=folder/'linked.elf'
   arm_objs.update(inputs_hash(t));dest=tree/n.removeprefix('/usr/')
   if seq:install(raw,dest,n)
   item=audit_map(dest,folder/'link.map',seq)
   linked=linked_objects(folder/'link.map',mapped_cache)
   if arm=='DEF':mapped_baseline[n]=linked
   if linked!=mapped_baseline[n]:raise RuntimeError('linked ET_REL or extracted archive members differ '+arm+' '+n)
   item['actual_et_rel_count']=len(linked)
   rows[n]=dict(**item,file_bytes=dest.stat().st_size,build_id=build_id(dest),sha256=sha(dest),map_sha256=sha(folder/'link.map'))
   write(D/'host'/('audit-'+arm+'.json'),rows)
  if arm_objs!=orig:raise RuntimeError(arm+' ET_REL identity mismatch')
  report[arm]=dict(objects=len(orig),closure_sha256=sha(D/'host/reference-objects.json'),providers=rows)
  if arm!='DEF':bundle(arm,tree,rows)
 write(EV/'linked-object-identities.json',mapped_baseline)
 write(EV/'arm-gates-host.json',report)
 write(D/'state/host-arms-pass.json',dict(time=now()))
if __name__=='__main__':
 try:
  with host():
   make_lists();make_arms()
 except RuntimeError as error:
  scientific=('list names missing after link','no input section for listed symbol','unlisted input sections inside startup prefix','linked ET_REL or extracted archive members differ')
  if str(error).startswith(scientific) or 'ET_REL identity mismatch' in str(error):
   write(D/'state/host-gate-stop.json',dict(reason=str(error),at=now()))
  raise
