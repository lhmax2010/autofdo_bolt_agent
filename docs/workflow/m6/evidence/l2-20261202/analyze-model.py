"""Compare held-out F page footprints with link-model and timing evidence."""
from collections import defaultdict
import re, statistics, sys
from pathlib import Path
from afdo_wf import launch_layout as layout
from afdo_wf.common import json_load, require, save, sha256

work=Path(sys.argv[1])
root=work/"layouts"
art=json_load(root/"layout-artifacts.json")
ranking=json_load(root/"rankings.json")
base=json_load(root/"base-build-identity.json")
names={item["soname"]:n for n,item in base.items()}
bodies=work/"model-held-out-files"
ranges={}
present={}
for dso,arms in art.items():
    present[dso]={}
    for arm,record in arms.items():
        require(sha256(record["runtime"])==record["sha256"],"runtime DSO changed after timing")
        text=layout.inspect_elf(record["runtime"],record["symbols"])
        require(text.build_id==record["build_id"],"model DSO identity differs")
        spans=layout.file_spans(text,[(text.address,text.address+text.size)])
        indexed={}
        for row in text.functions:
            if row.size:
                indexed.setdefault(row.name,[]).extend(layout.file_spans(text,[(row.address,row.address+row.size)]))
        present[dso][arm]=dict(text=text,text_file=spans,symbols=indexed)
        ranges[dso,arm]=spans

maps=re.compile(r"^\s*(\d+)/\d+\s+[\d.]+:\s+PERF_RECORD_MMAP2?\s+\d+/\d+: \[(0x[0-9a-f]+)\((0x[0-9a-f]+)\) @ (0x[0-9a-f]+|0)[^\]]*\]: (\S+) (\S+)\s*$")
samples=re.compile(r"^\s*(\d+)/\d+\s+[\d.]+:\s+(?:page-faults|major-faults):\s+([0-9a-f]+) \(([^()]+)\)")
resident={}
current=None
for line in (work/"model-held-out-stdout.txt").read_text().splitlines():
    if line.startswith("@@ residency="):
        trace,soname=line.partition("=")[2].split("/")
        current=trace,names[soname]
    if current and line.startswith("resident_pages="):
        resident[current]={int(n) for n in line.partition("=")[2].split(",") if n}
        current=None

def intersections(a,b):
    return layout.merge_spans((max(lo,x),min(hi,y)) for lo,hi in a for x,y in b if lo<y and x<hi)

def event_pages(arm,trace):
    script=bodies/(trace+".script")
    mapping=defaultdict(list)
    observed=defaultdict(list)
    phases={}
    id_info=(bodies/(trace+".buildids")).read_text()
    ids={path:digest for digest,path in re.findall(r"(?m)^([a-f0-9]{40}) +([^\n]+)$",id_info)}
    prefix=f"/opt/afdo_agent/work/m6-l2-20261202/position-A/U-{arm}/"
    require(all(ids.get(prefix+soname)==art[dso][arm]["build_id"] for soname,dso in names.items()),
            "held-out build ID mismatch")
    for line in script.read_text().splitlines():
        require("PERF_RECORD_LOST" not in line,"held-out perf lost events")
        if item:=maps.search(line):
            pid,addr,length,file_off,perms,filename=item.groups()
            lo=int(addr,16); off=int(file_off,16)
            mapping[pid].append((lo,lo+int(length,16),off,filename))
            if filename.startswith(prefix) and Path(filename).name in names and "x" in perms:
                phases[names[Path(filename).name]]=(lo-off)%65536
        if item:=samples.search(line):
            pid,addr,filename=item.groups()
            dso=names.get(Path(filename).name)
            if dso is None or not filename.startswith(prefix):
                continue
            v=int(addr,16)
            found=next(((begin,off) for begin,end,off,path in reversed(mapping[pid])
                        if begin<=v<end and path==filename),None)
            require(found is not None,"held-out perf event lacks target map")
            begin,off=found
            page=(v-begin+off)//4096
            if page not in observed[dso]:observed[dso].append(page)
    result={}
    for dso in names.values():
        pages=observed[dso]
        bitset=resident[trace,dso]
        if 0 in bitset and 0 not in pages: pages.insert(0,0)
        spans=intersections([(page*4096,(page+1)*4096) for page in pages],ranges[dso,arm])
        result[dso]=dict(first_pages=pages,resident=len(bitset),phase=phases[dso],text_spans=spans,
                         text_pages=layout.count_windows(spans,4096),bytes=layout.interval_bytes(spans))
    return result

def footprints(spans,phase=None):
    moments=[layout.count_windows(spans,65536,p) for p in range(0,65536,4096)]
    return dict(bytes=layout.interval_bytes(spans),pages_4k=layout.count_windows(spans,4096),
                windows_64k_file=layout.count_windows(spans,65536),
                windows_64k_va_expected=statistics.mean(moments),
                windows_64k_actual_phase=layout.count_windows(spans,65536,phase) if phase is not None else None,
                blocks_128k_aligned=layout.count_windows(spans,131072))
def transplant(dso,source,arm):
    left=present[dso]["DEF"]["symbols"]
    right=present[dso][arm]["symbols"]
    parts=[]
    admitted=[]
    lost=0
    for symbol,locations in left.items():
        mapped=right.get(symbol,[])
        for lo,hi in locations:
            intersections_l=intersections([(lo,hi)],source)
            if not intersections_l: continue
            if not mapped:
                lost+=layout.interval_bytes(intersections_l)
                continue
            admitted.extend(intersections_l)
            for start,end in mapped:
                for a,b in intersections_l:
                    x=start+a-lo
                    y=min(start+b-lo,end)
                    if x<y:parts.append((x,y))
    return layout.merge_spans(parts),lost,layout.interval_bytes(source)-layout.interval_bytes(admitted)
def quantify_gates(dso, arm, workset):
    if arm=="DEF":
        return dict(applicable=False)
    text=present[dso][arm]["text"]
    names_ranked=ranking[arm][dso]
    ordered,_,info=layout.named_code(text,names_ranked,roots=arm=="BP")
    symbols=layout.merge_spans((row.address,row.address+row.size) for row in text.functions)
    prefix=[]
    for lo,hi in symbols:
        if not any(left<=lo and hi<=right for left,right in ordered):
            break
        prefix.append((lo,hi))
    work_bytes=layout.interval_bytes(workset)
    front=layout.file_spans(text,prefix)
    ranked=layout.file_spans(text,ordered)
    funcs=layout.file_spans(text,symbols)
    extent=[(ranked[0][0],ranked[-1][1])] if ranked else []
    score=layout.interval_bytes(intersections(front,workset))
    incidental=layout.interval_bytes(intersections(extent,funcs))-layout.interval_bytes(intersections(extent,workset))
    coverage=score/work_bytes if work_bytes else None
    return dict(applicable=True,coverage=coverage,working_set_bytes=work_bytes,
                startup_bytes_in_front=score,incidental_bytes=incidental,
                passes=coverage is not None and coverage>=.70 and incidental<=work_bytes,
                name_entries=info["entries"],name_matches=info["matched"],missing=info["missing"],
                ambiguous=info["ambiguous"],zero_sized=info["zero_sized"])

def quantify(scene,runs,held):
    all_arms={}
    for dso,arms in present.items():
        all_arms[dso]={}
        for arm in arms:
            compact=[]
            spans=[]
            for i,record in enumerate(runs):
                left=record[dso]["text_spans"]
                if arm=="DEF":
                    mapped=left;lost=unlabelled=0
                else:
                    mapped,lost,unlabelled=transplant(dso,left,arm)
                phase=held[arm][i][dso]["phase"] if arm in held else None
                compact.append(dict(**footprints(mapped,phase),missing_symbol_bytes=lost,
                                    base_unlabelled_bytes=unlabelled))
                spans.extend(mapped)
            union=layout.merge_spans(spans)
            all_arms[dso][arm]=dict(by_run=compact,union=footprints(union),research_gate=quantify_gates(dso,arm,union))
    return all_arms
out={}
for scene in ("tos1","tos60","sintel"):
    held={arm:[event_pages(arm,f"{arm}-{scene}-{i:02}") for i in range(1,4)] for arm in ("DEF","OF")}
    out[scene]=dict(observed=held,model=quantify(scene,held["DEF"],held))
train=json_load(root/"f-pages.json")
locked_gates={}
for dso,arms in present.items():
    base_pages=set().union(*map(set,train[dso]))
    source=intersections([(page*4096,(page+1)*4096) for page in base_pages],ranges[dso,"DEF"])
    locked_gates[dso]={}
    for arm in arms:
        mapped=source if arm=="DEF" else transplant(dso,source,arm)[0]
        locked_gates[dso][arm]=quantify_gates(dso,arm,mapped)
out["training_F_research_gates"]=locked_gates
for scene in ("tos1","tos60","sintel"):
    for dso,arms in out[scene]["model"].items():
        ref=arms["DEF"]["union"]
        for arm,detail in arms.items():
            detail["relative_reduction_vs_DEF"]={
               field:1-detail["union"][field]/ref[field] if ref[field] else None
               for field in ("pages_4k","windows_64k_file","windows_64k_va_expected","blocks_128k_aligned")
            }
save(work/"page-model.json",out)
print("Three per-scene held-out F starts for BASE and OF; seven-arm projected footprints completed.")
