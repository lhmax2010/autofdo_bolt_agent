"""Compare frozen K4b builds, symbol placement and local diagnostic replays."""
from bisect import bisect_right
from difflib import SequenceMatcher
from collections import Counter, defaultdict
from pathlib import Path
import re
import shlex
import subprocess
import sys

import yaml

from supervise import (BASE_SHA, BUILDS, FROZEN, HERE, NAME, OLD_NAME, OLD_SHA, PREVIOUS, REL_TREE,
                       ROOT, SANDBOX_TREE, SHA, STATE, VARIANTS, bwrap, digest, json_read, read_text, save)

sys.path.insert(0, str(HERE.parent/"k1f-2"))
from trace_build import compile_parts, trace

K1 = ROOT/"temp/kernel-afdo-k1"
KBASE = K1/"kbase/artifacts/arm-rpi4/vmlinux"
TOOLS = K1/"profgen-k1b/review/tool-wrappers"
ARM32 = VARIANTS[0]
CAP = 15880192
SECTION = re.compile(r"\[\s*\d+\]\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+")
FUNCTION = re.compile(r"^\s*\d+:\s+([0-9a-f]+)\s+(\d+)\s+FUNC\s+\S+\s+\S+\s+\d+\s+(\S+)\s*$")
LINKAGE = re.compile(r"^Function: ([^:]+):", re.M)
WARN = re.compile(r"warning:.*(?<![/\w])(?:profile|profiling|samples?)(?![/.\w])",re.I)
MISMATCH = re.compile(r"(?:out of date|out-of-date|mismatch|unmatched|cannot match|does not match|failed to (?:load|match)|no profile|not found|invalid)",re.I)
PLACEMENT_SYMBOLS = ("__hot_text_start","__hot_text_end","__unlikely_text_start","__unlikely_text_end")
FULL_META = HERE.parent / "k2b-continue/profiles/matched-functions.json"


def variants_path(run, variant):
    return run / REL_TREE / "build" / variant


def normalize(argv):
    return [arg.replace("/" + NAME, "/" + OLD_NAME) if arg.startswith("-fprofile-sample-use=")
            else arg for arg in argv]


def warning_lines(path):
    profile = Counter()
    mismatched = Counter()
    with path.open(errors="replace") as stream:
        for line in stream:
            m = WARN.search(line)
            if not m:
                continue
            message = line[m.start():].rstrip()
            profile[message] += 1
            if MISMATCH.search(message):
                mismatched[message] += 1
    return dict(profile_count=sum(profile.values()), stale_or_mismatch_count=sum(mismatched.values()),
                profile=dict(profile), stale_or_mismatch=dict(mismatched))


def table_diff(old, new, transform=lambda v:v):
    changed = []
    for key in sorted(set(old)&set(new)):
        left, right = old[key], transform(new[key])
        if left != right:
            delta = [dict(old_position=a, old=left[a:b], candidate_position=c, candidate=right[c:d])
                     for op,a,b,c,d in SequenceMatcher(None,left,right,autojunk=False).get_opcodes() if op!="equal"]
            changed.append(dict(object=key,differences=delta))
    return {"old":len(old),"new":len(new),"missing":sorted(set(old)-set(new)),
            "extra":sorted(set(new)-set(old)),"changed":changed}


def no_diff(row):
    return not (row["missing"] or row["extra"] or row["changed"])


def elf_sections(path):
    return {name:dict(type=kind,address=int(addr,16),offset=int(offset,16),bytes=int(size,16))
            for name,kind,addr,offset,size in SECTION.findall(read_text(["readelf","-SW",path]))}


def elf_id(path):
    match = re.search(r"Build ID:\s+([0-9a-f]+)", read_text(["readelf","-nW",path]))
    if match is None:
        raise ValueError(f"Missing build-id: {path}")
    return match[1]


def values(path, names):
    result = {}
    with path.open() as stream:
        for line in stream:
            row = line.split()
            if len(row) == 3 and row[2] in names:
                result[row[2]] = int(row[0],16)
    assert set(result) == set(names)
    return result


def compare_build(run, previous):
    old = trace(previous/"logs/build.log")
    new = trace(run/"build.log")
    checks = {}
    for variant in VARIANTS:
        adj = lambda row:normalize(row)
        cc = table_diff(old[0][variant],new[0][variant],adj)
        gcc_path_count = sum(any(arg.endswith("/" + NAME) and arg.startswith("-fprofile-sample-use=")
                                 for arg in row) for row in new[0][variant].values())
        ld = table_diff(old[1][variant],new[1][variant])
        ko = table_diff(old[2][variant],new[2][variant])
        base = previous/"artifacts"/variant
        built = variants_path(run, variant)
        modules_sha = (built/"Module.symvers").read_text().splitlines()
        mod_old = (base/"Module.symvers").read_text().splitlines()
        object_vermagic = json_read(base/"module-vermagic.json")
        objects = {p.relative_to(built).as_posix():read_text(["modinfo","-F","vermagic",p]).strip()
                   for p in sorted(built.rglob("*.ko"))}
        cfg = (built/".config").read_bytes()
        version = (built/"include/generated/utsrelease.h").read_text()
        checks[variant] = dict(compile=cc, link=ld, module_link=ko,
                               config_equal=cfg==(base/".config").read_bytes(),
                               config_sha256=digest(built/".config"),
                               compression_gzip=b"CONFIG_KERNEL_GZIP=y\n" in cfg,
                               modversions_equal=sorted(modules_sha)==sorted(mod_old),
                               module_count=len(objects), module_vermagic_equal=objects==object_vermagic,
                               profile_object_compiles=gcc_path_count, release=version.split('"')[1],
                               vmlinux_build_id=elf_id(built/"vmlinux"))
        assert gcc_path_count
    oldw,neww = warning_lines(previous/"logs/build.log"), warning_lines(run/"build.log")
    ordinary = variants_path(run,ARM32)
    zimg = ordinary/"arch/arm/boot/zImage"
    result = dict(variants=checks, zImage_bytes=zimg.stat().st_size, zImage_limit=CAP,
                  warnings={"original":oldw,"candidate":neww},
                  conflicts={"original":{str(k):sorted(v) for k,v in old[3].items()},
                             "candidate":{str(k):sorted(v) for k,v in new[3].items()}})
    save(run/"build-check.json", result)
    if not all(no_diff(c["compile"]) and no_diff(c["link"]) and no_diff(c["module_link"])
               and c["config_equal"] and c["compression_gzip"] and c["modversions_equal"]
               and c["module_vermagic_equal"] for c in checks.values()):
        raise RuntimeError(f"{run.name}: compile/link/config/ABI verification disagreed")
    if zimg.stat().st_size > CAP:
        raise RuntimeError(f"{run.name}: zImage {zimg.stat().st_size} > {CAP}")
    return result


def function_table(path, names):
    result = defaultdict(set)
    with subprocess.Popen(["readelf","-Ws",path],stdout=subprocess.PIPE,text=True) as child:
        for line in child.stdout:
            m = FUNCTION.fullmatch(line)
            if m and m[3] in names and int(m[2]):
                result[m[3]].add((int(m[1],16)&~1,int(m[2])))
        assert child.wait() == 0
    return result


def top_locations(elf, symbols, top, matches):
    syms = function_table(elf,set(top))
    ips = {addr for items in syms.values() for addr,_ in items}
    answer = read_text([TOOLS/"llvm-symbolizer",f"--obj={elf}","--output-style=JSON",
                        "--functions=linkage","--no-inlines"], input="".join(f"0x{x:x}\n" for x in sorted(ips)))
    import json
    dwarf = {int(row["Address"],16):row["Symbol"][0] for row in map(json.loads,answer.splitlines())}
    bounds = values(symbols,PLACEMENT_SYMBOLS)
    sections = elf_sections(elf)
    rows = {}
    for name in top:
        rows[name] = []
        expected_name, expected_file, expected_line = matches[name]
        assert expected_name == name
        for addr,size in sorted(syms[name]):
            f = dwarf[addr]
            if (not f["StartFileName"].endswith("/"+expected_file)
                or f["StartLine"] != expected_line):
                continue
            output = next((k for k,s in sections.items() if s["address"] and
                           s["address"]<=addr<s["address"]+s["bytes"]),None)
            position = output
            for key in ("hot","unlikely"):
                a,b = bounds[f"__{key}_text_start"],bounds[f"__{key}_text_end"]
                if a<=addr<b:
                    assert addr+size<=b and output==".text"
                    position = ".text."+key
            rows[name].append(dict(address=f"0x{addr:08x}",bytes=size,placement=position,output=output))
    return rows


def locate_tus(names):
    symbols = function_table(KBASE,names)
    source = json_read(K1/"k1e/link-maps/kbase-input-sections.json")
    intervals = []
    for row in source:
        if not row["bytes"] or ".text" not in row["output"]:
            continue
        match = re.fullmatch(r"vmlinux\.a\((.+\.o)\)",row["object"])
        if match:
            start = row["address"]
            intervals.append((start,start+row["bytes"],match[1]))
    intervals.sort()
    start_addresses = [x[0] for x in intervals]
    ret, unresolved = defaultdict(set), {}
    for name in sorted(names):
        actual = symbols[name]
        if len(actual) != 1:
            unresolved[name] = "baseline machine symbol address not unique"
            continue
        pc,_ = next(iter(actual))
        idx = bisect_right(start_addresses,pc)-1
        if idx<0 or not intervals[idx][0]<=pc<intervals[idx][1]:
            unresolved[name] = "no baseline linked object interval"
            continue
        ret[intervals[idx][2]].add(name)
    return ret, unresolved


class RemarkLoader(getattr(yaml,"CSafeLoader",yaml.SafeLoader)):
    pass


RemarkLoader.add_multi_constructor("!",lambda loader,_,node:loader.construct_mapping(node,deep=True))


def audit_profiles(repo, first, chosen):
    old = repo/"docs/kernel/autofdo/evidence/31-k2b/profiles"/OLD_NAME
    new = repo/"docs/kernel/autofdo/evidence/39-k4a"/NAME
    assert digest(old)==OLD_SHA and digest(new)==SHA
    roots = {label:set(LINKAGE.findall(read_text([TOOLS/"llvm-profdata","show","--sample",p])))
             for label,p in (("gcov",old),("loo",new))}
    assert (len(roots["gcov"]),len(roots["loo"])) == (2151,2063)
    objects, unresolved = locate_tus(roots["gcov"] | roots["loo"])
    directory = first/"tmp/consumption-audit"
    directory.mkdir()
    import shutil
    shutil.copy2(old,directory/OLD_NAME)
    host_obj = variants_path(first,ARM32)
    sandbox_obj = str(SANDBOX_TREE/"build"/ARM32)
    order = []
    for obj,names in sorted(objects.items()):
        target = Path(obj)
        p = host_obj/target.parent/f".{target.name}.cmd"
        if not p.is_file():
            unresolved.update((name,f"saved command missing for {obj}") for name in names)
            continue
        args = compile_parts(p.open().readline().split(" := ",1)[1])
        if not args or not any(arg.startswith("-fprofile-sample-use=") for arg in args):
            unresolved.update((name,f"no profiled C command saved for {obj}") for name in names)
            continue
        order.append((obj,names,args))
    assert order
    script = directory/"replay.sh"
    with script.open("w") as f:
        f.write("set -eu\n")
        for i,(obj,names,argv) in enumerate(order):
            print(f"printf '%s\\n' {shlex.quote(f'object {i}: {obj}')}",file=f)
            for label in roots:
                args = [x for x in argv if not x.startswith("-Wp,-MMD,")]
                if label=="gcov":
                    args = [f"-fprofile-sample-use=/tmp/consumption-audit/{OLD_NAME}"
                            if x.startswith("-fprofile-sample-use=") else x for x in args]
                prefix = f"/tmp/consumption-audit/{i:04d}-{label}"
                args[args.index("-o")+1] = prefix+".o"
                args += ["-fsave-optimization-record=yaml", "-foptimization-record-passes=sample-profile",
                         f"-foptimization-record-file={prefix}.yaml"]
                print(f"{shlex.join(args)} > {prefix}.log 2>&1",file=f)
    subprocess.run([*bwrap(first,chdir=sandbox_obj),"/bin/bash","/tmp/consumption-audit/replay.sh"],check=True)
    coverage = {label:{} for label in roots}
    warnings = {}
    for label in roots:
        stale, all_warnings, count = Counter(), Counter(), 0
        for i,(obj,names,_) in enumerate(order):
            prefix = directory/f"{i:04d}-{label}"
            receipt = warning_lines(prefix.with_suffix(".log"))
            stale.update(receipt["stale_or_mismatch"])
            all_warnings.update(receipt["profile"])
            count += receipt["profile_count"]
            remarks = prefix.with_suffix(".yaml")
            if not remarks.is_file():
                continue
            with remarks.open() as stream:
                for row in yaml.load_all(stream,Loader=RemarkLoader):
                    if not row or row.get("Name")!="AppliedSamples" or row.get("Pass") not in {"sample-profile","sample-profile-impl"}:
                        continue
                    name = row["Function"]
                    if name not in names:
                        continue
                    for arg in row.get("Args",()):
                        hits = int(arg.get("NumSamples",0))
                        if hits>0:
                            total = coverage[label].setdefault(name,dict(positive_remarks=0,weighted_samples=0,object=obj))
                            total["positive_remarks"] += 1
                            total["weighted_samples"] += hits
        warnings[label] = dict(profile_count=count,stale_or_mismatch_count=sum(stale.values()),
                               profile=dict(all_warnings),stale_or_mismatch=dict(stale))
    dropped = sorted(set(coverage["gcov"])-set(coverage["loo"]))
    gained = sorted(set(coverage["loo"])-set(coverage["gcov"]))
    def detail(name):
        return {"name":name, "gcov":coverage["gcov"].get(name),
                "loo":coverage["loo"].get(name), "kept_in_loo":name in roots["loo"],
                "unresolved":unresolved.get(name)}
    result = {"complete":True,"replayed_objects":len(order),"root_names":{label:len(v) for label,v in roots.items()},
              "unresolved_objects":unresolved,"warnings":warnings,"applied":coverage,
              "gcov_only":[detail(n) for n in dropped],"loo_only":[detail(n) for n in gained],
              "top50":[detail(n) for n in chosen]}
    result["complete"] = bool(coverage["gcov"] and coverage["loo"])
    save(STATE/"consumption.json",result)
    if not result["complete"]:
        raise RuntimeError("diagnostic replay did not produce positive AppliedSamples for both profiles")
    return result


def payload_differences(left,right,left_sections,right_sections):
    def section_sha(file,section):
        from hashlib import sha256
        remaining = section["bytes"]
        if section["type"] == "NOBITS":
            return "NOBITS"
        checksum = sha256()
        file.seek(section["offset"])
        while remaining:
            data = file.read(min(remaining,1024**2))
            assert data
            checksum.update(data)
            remaining -= len(data)
        return checksum.hexdigest()
    differ = {}
    with left.open("rb") as l, right.open("rb") as r:
        for name in sorted(left_sections.keys()|right_sections.keys()):
            record = [sections.get(name) for sections in (left_sections,right_sections)]
            if None in record:
                differ[name] = record
                continue
            hashes = [section_sha(f,d) for f,d in zip((l,r),record,strict=True)]
            if hashes[0]!=hashes[1] or record[0]["bytes"]!=record[1]["bytes"]:
                differ[name] = dict(first=record[0],repeat=record[1],sha256=hashes)
    return differ


def compare_repeat(first, repeat, variant):
    dirs = [variants_path(n,variant) for n in (first,repeat)]
    checks = {"files":{}, "equal":True}
    for relative in ("vmlinux","arch/arm/boot/zImage"):
        paths = [dir/relative for dir in dirs]
        hashes = [digest(path) for path in paths]
        equal = subprocess.run(["cmp","-s",*paths],check=False).returncode==0
        checks["files"][relative] = {"paths":[str(p.relative_to(ROOT)) for p in paths],"sha256":hashes,
                                     "bytes":[p.stat().st_size for p in paths],"cmp":equal}
        checks["equal"] &= equal
    if not checks["files"]["vmlinux"]["cmp"]:
        sections = [elf_sections(d/"vmlinux") for d in dirs]
        checks["vmlinux_differences"] = payload_differences(dirs[0]/"vmlinux",dirs[1]/"vmlinux",*sections)
        checks["auxiliary_equal"] = {name: digest(dirs[0]/name)==digest(dirs[1]/name) for name in
                                     ("System.map",".config","include/generated/compile.h","Module.symvers")}
    checks["first_build_id"],checks["repeat_build_id"] = [elf_id(d/"vmlinux") for d in dirs]
    return checks


def audit(repo):
    first,repeat = (BUILDS/name for name in ("first","repeat"))
    ordinary = variants_path(first,ARM32)
    all_variants = {variant:compare_repeat(first,repeat,variant) for variant in VARIANTS}
    checks = dict(variants=all_variants,equal=all(record["equal"] for record in all_variants.values()))
    save(STATE/"reproducibility.json",checks)
    first_sections = elf_sections(ordinary/"vmlinux")
    frozen = PREVIOUS/"artifacts"/ARM32
    legacy = elf_sections(frozen/"vmlinux")
    assert elf_id(frozen/"vmlinux") == "f620ed046dcec1b10f2733ce10db9f715379433c"
    top = json_read(repo/"docs/kernel/autofdo/evidence/39-k4a/loo-receipt.json")["top50"]
    match = json_read(FULL_META)
    names = [r["name"] for r in top]
    earlier = top_locations(frozen/"vmlinux",frozen/"System.map",names,match)
    located = top_locations(ordinary/"vmlinux",ordinary/"System.map",names,match)
    placement = [{"rank":r["rank"],"name":r["name"],"profile_old_class":r["old"]["entry_class"],
                  "profile_loo_class":r["loo"]["entry_class"],"old":earlier[r["name"]],
                  "loo":located[r["name"]]} for r in top]
    sizes = {s:{"gcov":legacy.get(s,{}).get("bytes",0),"loo":first_sections.get(s,{}).get("bytes",0)}
             for s in sorted(legacy.keys()|first_sections.keys())}
    layout = dict(top50=placement,sections=sizes)
    save(STATE/"placement.json",layout)
    if not checks["equal"]:
        raise RuntimeError("vmlinux or zImage differs across independent build repeats")
    consumption = audit_profiles(repo,first,names)
    save(STATE/"audit.json",dict(reproducibility=checks,placement=layout,consumption=consumption))


if __name__=="__main__":
    audit(Path(sys.argv[1]).resolve())
