"""Reconcile BP's startup counts across output sections and count only traced FUNC spans."""
from hostlink import Functions,union_bytes
from bisect import bisect_right
from collections import defaultdict
import re

def root(name):
    return name.removesuffix('.Tgm').rsplit('.llvm.',1)[0].rsplit('.__uniq.',1)[0]

def map_entries(path):
    groups=defaultdict(list)
    group=entry=None
    for line in path.open():
        fields=line.split(None,4)
        if len(fields)!=5:continue
        a,_,size,_,name=fields;name=name.strip()
        if not re.fullmatch('[0-9a-fA-F]+',a):continue
        if name.startswith('.') and len(line.split(a,1)[1]) and not line.rstrip().endswith(')') and re.match(r'^\s*\w+\s+\w+\s+\w+\s+\d+ \.',line):
            group=name;entry=None
        elif ':(' in name and name.endswith(')') and group:
            entry=dict(addr=int(a,16),size=int(size,16),section=name,symbols=set())
            if entry['size']:groups[group].append(entry)
        elif entry is not None:
            entry['symbols'].add(name)
    return groups

def audit(elf,mapfile,names,log):
    n,z=map(int,re.findall(r'Functions for startup: (\d+) \((\d+) bytes\)',log)[0])
    traced=set(map(root,names))
    groups=map_entries(mapfile);found={};details=[]
    # LLD writes symbols in a demangled form to the map. Also resolve the raw ELF symbol names.
    import subprocess
    elf_symbols=defaultdict(list)
    for line in subprocess.check_output(['readelf','-sW',elf],text=True).splitlines():
        f=line.split()
        if len(f)<8 or not f[6].isdigit() or f[3] not in ('FUNC','OBJECT','NOTYPE','TLS'):continue
        name=f[7].split('@')[0]
        if root(name) in traced:
            a=int(f[1],16)
            if f[3]=='FUNC':a &= ~1
            elf_symbols[a].append(name)
    for section,entries in groups.items():
        prefix=[]
        for entry in entries:
            a=entry['addr']
            if entry['section'].startswith('<internal>:'):break
            candidates=entry['symbols']|set(elf_symbols.get(a,[]))
            if not any(root(s) in traced for s in candidates):break
            prefix.append(entry)
        if prefix:
            found[section]=prefix
            details.append(dict(output_section=section,input_sections=len(prefix),input_bytes=sum(e['size'] for e in prefix)))
    all_n=sum(x['input_sections'] for x in details);all_z=sum(x['input_bytes'] for x in details)
    if (all_n,all_z)!=(n,z):
        raise ValueError(f'{elf.parent.name} prefix match {(all_n,all_z)} vs BP {(n,z)}: {details}')
    prefix=found.get('.text',[]);starts=[x['addr'] for x in prefix];syms=Functions(elf).names;spans=[]
    for name in names:
        if name not in syms:continue
        a,size=syms[name];i=bisect_right(starts,a)-1
        if i>=0 and a+size<=starts[i]+prefix[i]['size']:spans.append((a,a+size))
    return dict(covered_function_bytes=union_bytes(spans),covered_names=len(spans),bp_sections=n,bp_bytes=z,sections=details)
