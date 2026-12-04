"""Compare original ARM ET_REL sections and resolve both sides of every differing REL word."""
from pathlib import Path
from datetime import datetime
import hashlib, itertools, json, re, sys
from elftools.elf.elffile import ELFFile
from elftools.elf.descriptions import describe_reloc_type
from elftools.elf.relocation import RelocationSection
from elftools.elf.sections import SymbolTableSection

here = Path(__file__).resolve().parent
work = here.parents[2]
orig = work/'temp/m6-p-reference-20261203'
old, new = [orig/family/'rpmbuild/BUILD/ffmpeg-8.0.1' for family in ('S5-REF','P-DEF')]

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def config(tree):
    line = next(s for s in (tree/'config.h').read_text().splitlines() if s.startswith('#define FFMPEG_CONFIGURATION '))
    return json.loads(line.split(' ',2)[2])

def ranges(indices):
    return [[g[0], g[-1]] for _,group in itertools.groupby(enumerate(indices), lambda pair:pair[1]-pair[0])
            for g in [[x[1] for x in group]]]

def load(elf, cfg):
    sec=list(elf.iter_sections())
    blobs=[s.data() if s['sh_type']!='SHT_NOBITS' else b'' for s in sec]
    cfgids={i for i,blob in enumerate(blobs) if cfg.encode() in blob}
    rels={}
    for relsec in sec:
        if not isinstance(relsec,RelocationSection) or relsec.is_RELA():continue
        syms=sec[relsec['sh_link']]
        for rel in relsec.iter_relocations():
            sym=syms.get_symbol(rel['r_info_sym'])
            target=sym['st_shndx']
            desc=dict(type=describe_reloc_type(rel['r_info_type'],elf),symbol=sym.name,
                      target=sec[target].name if isinstance(target,int) else str(target),
                      target_section=target, symbol_index=rel['r_info_sym'])
            rels[(relsec['sh_info'],rel['r_offset'])]=desc
    return sec,blobs,cfgids,rels

def audit(name,configs):
    with (old/name).open('rb') as a,(new/name).open('rb') as b:
        le,ri=ELFFile(a),ELFFile(b)
        ls,lb,lc,lr=load(le,configs[0]); rs,rb,rc,rr=load(ri,configs[1])
        layout=[dict(i=i,name=x.name,type=x['sh_type'],flags=x['sh_flags'],old_offset=x['sh_offset'],new_offset=y['sh_offset'],old_size=x['sh_size'],new_size=y['sh_size']) for i,(x,y) in enumerate(zip(ls,rs))]
        same=[(s.name,s['sh_type'],s['sh_flags']) for s in ls]==[(s.name,s['sh_type'],s['sh_flags']) for s in rs]
        size_ok=all(x['old_size']==x['new_size'] or x['i'] in lc&rc for x in layout)
        diff=[];errors=0;exec_bad=0
        for i,(x,y) in enumerate(zip(lb,rb)):
            if x==y:continue
            offsets=[j for j in range(max(len(x),len(y))) if x[j:j+1]!=y[j:j+1]]
            data=dict(section=ls[i].name,index=i,changed_bytes=len(offsets),offset_ranges_inclusive=ranges(offsets))
            if i in lc&rc:
                data['kind']='contains configure string'
            else:
                words={};bad=[]
                for j in offsets:
                    for k in range(max(0,j-3),j+1):
                        left,right=lr.get((i,k)),rr.get((i,k))
                        if (left and right and left==right and left['target_section'] in lc&rc and
                            left['type'] in {'R_ARM_ABS32','R_ARM_REL32','R_ARM_TARGET1','R_ARM_TARGET2','R_ARM_PREL31'}):
                            word=words.setdefault(k,dict(offset=k,old_word=x[k:k+4].hex(),new_word=y[k:k+4].hex(),**left,bytes=[]))
                            word['bytes'].append(j)
                            break
                    else:
                        bad.append(dict(offset=j,old=x[j:j+1].hex(),new=y[j:j+1].hex()))
                data.update(allowed_words=list(words.values()),uncovered=bad)
                errors+=len(bad)
                if ls[i]['sh_flags']&4:exec_bad+=len(bad)
            diff.append(data)
        cfg_ok=bool(lc) and lc==rc and configs[1].count('-fuse-ld=lld ')==1 and configs[1].replace('-fuse-ld=lld ','',1)==configs[0]
        return dict(object=name,configure_keys=['S5-REF','P-DEF'],configuration_sections=sorted(ls[i].name for i in lc&rc),c1=cfg_ok,c2=same and size_ok,c3=errors==0,c4=exec_bad==0,uncovered_section_bytes=errors,uncovered_executable_bytes=exec_bad,sections=layout,differences=diff,elf_header_changes={k:[le.header[k],ri.header[k]] for k in le.header if le.header[k]!=ri.header[k]})
def main():
    configs=[config(old),config(new)]
    manifests=[json.loads((orig/'evidence/ruling25'/f'{key}-object-sha256.json').read_text()) for key in ('s5-ref','pdef')]
    for root,sealed in zip([old,new],manifests):
        actual={str(p.relative_to(root)):digest(p) for p in root.rglob('*.o')}
        if actual!=sealed:raise RuntimeError('frozen object set or hash changed')
    assert manifests[0].keys()==manifests[1].keys()
    different=[n for n in sorted(manifests[0]) if manifests[0][n]!=manifests[1][n]]
    assert len(different)==7 and len(manifests[0])==687
    rows=[audit(n,configs) for n in different]
    report=dict(time=datetime.now().astimezone().isoformat(),registration=(here/'registration-readback.txt').read_text().splitlines()[0],identical=680,guard=[],configurations=dict(zip(['S5-REF','P-DEF'],configs)),objects=rows,passed=all(all(r[k] for k in ('c1','c2','c3','c4')) for r in rows))
    (here/'verdict.json').write_text(json.dumps(report,indent=2)+'\n')
    for r in rows:print(r['object'],*[r[k] for k in ('c1','c2','c3','c4','uncovered_section_bytes','uncovered_executable_bytes')])
main()
