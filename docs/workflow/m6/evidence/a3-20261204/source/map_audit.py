"""Independently prove selected .text input sections occupy the startup prefix."""
from pathlib import Path
import re

from prepare import coverage, dsos, funcs, save, work

def input_spans(path):
    grammar=r'^\s+([a-f0-9]+)\s+[a-f0-9]+\s+([a-f0-9]+)\s+\d+\s+\S+:\((\.text(?:\.[^()]*)?)\)$'
    for line in path.read_text().splitlines():
        if m:=re.match(grammar,line):
            low,size=int(m[1],16),int(m[2],16)
            if size:
                yield low,low+size,m[3]

record={}
for name in dsos:
    directory=work/'links'/name
    names=(directory/'TLM.order').read_text().splitlines()
    result={}
    for tag in ('OF','TLM','BPM'):
        symbols,_=funcs(directory/(tag+'.linked.so'))
        spans=sorted(input_spans(directory/(tag+'.map')))
        starts={addr for function in names for addr,_ in symbols.get(function,())}
        selected=[(lo,hi,label) for lo,hi,label in spans if any(lo<=a<hi for a in starts)]
        last=max(hi for _,hi,_ in selected)
        prefix=[(lo,hi,label) for lo,hi,label in spans if lo<last]
        prefix_size=sum(hi-lo for lo,hi,_ in prefix)
        symbol_size,covered=coverage(symbols,[n for n in names if
                            any(lo<=address<hi for address,_ in symbols.get(n,()) for lo,hi,_ in selected)])
        if tag in ('OF','TLM'):
            assert len(prefix)==len(selected)
        else:
            link=__import__('json').loads((directory/'BPM-link.json').read_text())
            verbose=re.search(r'Functions for startup: (\d+) \((\d+) bytes\)',link['stderr']+link['stdout'])
            assert verbose and (int(verbose[1]),int(verbose[2]))==(len(prefix),prefix_size)
        result[tag]=dict(prefix_input_sections=len(prefix),selected_input_sections=len(selected),
                         prefix_input_bytes=prefix_size,covered_function_bytes=symbol_size,
                         complete_resolved_names=len(covered),last_ordered_input_end=last)
    for candidate in ('TLM','BPM'):
        result[candidate]['pass']=result[candidate]['covered_function_bytes']*100>=result['OF']['covered_function_bytes']*99
    record[name]=result
save(work/'evidence/startup-prefix-map-audit.json',record)
