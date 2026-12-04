import json
from pathlib import Path
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection
from elftools.elf.descriptions import describe_reloc_type
here=Path(__file__).resolve().parent
p=here/'verdict.json';v=json.loads(p.read_text())
for row in v['objects']:
 for tag in ('S5-REF','P-DEF'):
  obj=here.parents[2]/'temp/m6-p-reference-20261203'/tag/'rpmbuild/BUILD/ffmpeg-8.0.1'/row['object']
  with obj.open('rb') as f:
   e=ELFFile(f)
   refs={}
   for s in e.iter_sections():
    if isinstance(s,RelocationSection):
     st=e.get_section(s['sh_link'])
     for r in s.iter_relocations():
      sy=st.get_symbol(r['r_info_sym']);t=sy['st_shndx']
      refs[s['sh_info'],r['r_offset']]=dict(offset=r['r_offset'],type=describe_reloc_type(r['r_info_type'],e),target=(e.get_section(t).name if isinstance(t,int) else str(t)),symbol=sy.name)
   for sec in row['differences']:
    for fail in sec.get('uncovered',[]):
     j=fail['offset'];fail[tag+'_relocations_within_previous_4_bytes']=[refs[sec['index'],off] for off in range(max(0,j-3),j+1) if (sec['index'],off) in refs]
out=here/'byte-audit.json';out.write_text(json.dumps(v,indent=2)+'\n')
