"""K3c bounded offline analysis of archived ARM32 profiles, maps and pipe stacks."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import file_digest
from itertools import chain
import json
from pathlib import Path
import re
import subprocess

FUNC = re.compile(r"^\s*\d+:\s+([\da-f]+)\s+(\d+)\s+FUNC\s+\S+\s+\S+\s+(\d+)\s+(\S+)\s*$")
HEADER = re.compile(r"^(.*?)\s+(-?\d+)/(-?\d+)\s+\[003\]\s+cycles:\s*$")
FRAME = re.compile(r"^\s+([\da-f]+)\s+\(\[kernel\.kallsyms\]\+0x([\da-f]+)\)\s*$")
PROFILE_HEADER = re.compile(r"^([^ ].*):(\d+):(\d+)$")
BODY = re.compile(r"^( +)\d+(?:\.\d+)?: (\d+)(?: .*)?$")
MAP_INPUT = re.compile(r"^\s*([\da-f]+)\s+([\da-f]+)\s+([\da-f]+)\s+\d+\s+(vmlinux\.a\(([^)]+)\)):\(([^)]+)\)\s*$")
SECTION = re.compile(r"\[\s*(\d+)\]\s+(\S+)\s+\S+\s+([\da-f]+)\s+[\da-f]+\s+([\da-f]+)\s+\S+\s+(\S+)")
NOTE = re.compile(r"Build ID: ([\da-f]+)")
PIPE_COMM = "sched-pipe"
PIPE_ANCHORS = {"pipe_read", "pipe_write"}
IMAGES = {
    "base": ("temp/kernel-afdo-k1/kbase/artifacts/arm-rpi4", "96766cfcbff8c33d83ca38152ad02f6a02dd44d4"),
    "gcov": ("temp/kernel-afdo-k0/k2c/gcov/artifacts/arm-rpi4", "f620ed046dcec1b10f2733ce10db9f715379433c"),
    "hyb_v2": ("temp/kernel-afdo-k0/k3/hyb-v2/artifacts/arm-rpi4", "c6a4060259308a0c8b5841ce323406ea6286aa49"),
    "selective": ("temp/kernel-afdo-k0/k2b-continue/artifacts", "3d6e80182e504736cb06d14a62aed6845fef6c4d"),
}
SAFE_HOLDOUTS = {"init/main.o", "lib/test_bitmap.o", "kernel/gcov/base.o", "kernel/gcov/fs.o", "kernel/gcov/clang.o"}
TRAIN = Path("temp/kernel-afdo-k1/k1e")


@dataclass(frozen=True)
class Function:
    name: str
    address: int
    size: int
    section: str

    @property
    def end(self):
        return self.address + self.size


def sha(path):
    with path.open("rb") as inp:
        return file_digest(inp, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def cmd(*args, **kwargs):
    return subprocess.check_output(list(map(str, args)), text=True, **kwargs)


def section_table(path):
    return {int(i): (name, int(address, 16), int(size, 16), flags)
            for i, name, address, size, flags in SECTION.findall(cmd("readelf", "-SW", path))}


def functions(path):
    sections = section_table(path)
    by_addr = defaultdict(set)
    by_name = defaultdict(set)
    with subprocess.Popen(["readelf", "-Ws", path], stdout=subprocess.PIPE, text=True) as run:
        for line in run.stdout:
            m = FUNC.fullmatch(line)
            if not m:
                continue
            address, size, index, name = m.groups()
            section, _, _, flags = sections[int(index)]
            if "X" not in flags or not int(size):
                continue
            function = Function(name, int(address, 16) & ~1, int(size), section)
            by_addr[function.address].add(function)
            by_name[name].add(function)
        assert run.wait() == 0
    return by_addr, by_name


def map_intervals(path):
    rows = []
    with path.open() as inp:
        for line in inp:
            m = MAP_INPUT.fullmatch(line)
            if m and int(m[3], 16):
                start = int(m[1], 16)
                rows.append((start, start + int(m[3], 16), m[5], m[6]))
    rows.sort()
    return rows, [r[0] for r in rows]


def code_region(function, intervals, layout):
    first, end = function.address, function.end
    rows, starts = intervals
    index = bisect_right(starts, first) - 1
    # Section VMAs for discarded-init vectors and ordinary text do not overlap.
    chosen = rows[index] if index >= 0 and rows[index][0] <= first < rows[index][1] else None
    if function.section == ".text":
        region = "ordinary .text"
        for kind in ("hot", "unlikely"):
            if layout[f"__{kind}_text_start"] <= first < layout[f"__{kind}_text_end"]:
                assert end <= layout[f"__{kind}_text_end"], function
                region = f".text.{kind}"
    else:
        region = function.section
    if chosen and region in (".text.hot", ".text.unlikely"):
        assert chosen[3].startswith(region), (function, chosen, region)
    return {"address": first, "size": function.size, "output": function.section, "region": region,
            "object": chosen[2] if chosen else None, "input": chosen[3] if chosen else None}


def profiles(path):
    roots = {}
    current = None
    for line in path.read_text().splitlines():
        if match := PROFILE_HEADER.fullmatch(line):
            name, total, head = match.groups()
            assert name not in roots, (path, name)
            current = dict(total=int(total), head=int(head), own_line_max=0, line_max=0, line_sum=0)
            roots[name] = current
        elif match := BODY.fullmatch(line):
            value = int(match[2])
            current["line_max"] = max(current["line_max"], value)
            current["line_sum"] += value
            if match[1] == " ":
                current["own_line_max"] = max(current["own_line_max"], value)
    return roots


def classify(weight, hot, cold):
    return "hot" if weight >= hot else "cold" if weight <= cold else "warm"


def profile_weights(row, hot, cold):
    return {**row, "entry": row["head"] + 1, "entry_class": classify(row["head"] + 1, hot, cold),
            "own_line_class": classify(row["own_line_max"], hot, cold),
            "line_class_including_inlines": classify(row["line_max"], hot, cold)}


def callchains(root, by_addr, top, r1):
    max_end = {start: max(f.end for f in found) for start, found in by_addr.items()}
    starts = sorted(by_addr)
    unique = {a: next(iter(names)) for a, fs in by_addr.items()
              if len(names := {f.name for f in fs}) == 1}

    def frame_name(pc):
        i = bisect_right(starts, pc) - 1
        if i >= 0 and pc < max_end[starts[i]]:
            return unique.get(starts[i])
        return None

    def observe(edges, names, index, rank):
        if rank == index:
            return
        name, anchor = names[index], names[rank]
        direction = "caller" if index > rank else "callee"
        edges[name][(anchor, direction, abs(index - rank) == 1)] += 1

    workload = set()
    broad = defaultdict(Counter)
    pipe = defaultdict(Counter)
    session_records = []
    for i in range(1, 4):
        directory = root / TRAIN / f"session-{i:02d}/pipe"
        path = directory / "perf.data"
        q = read(directory / "quality.json")
        assert q["verdict"]["identity"] == "verified"
        assert q["identity"]["binary_build_id"] == IMAGES["base"][1]
        archive_sha = (directory / "perf.sha256").read_text().split()[0]
        assert sha(path) == archive_sha
        notes = cmd("perf", "buildid-list", "-i", path)
        assert re.search(r"^" + IMAGES["base"][1] + r" \[kernel\.kallsyms\]", notes, re.M), notes
        argv = ["perf", "script", "-i", str(path), "-C", "3", "-F", "comm,pid,tid,cpu,event,ip,dsoff"]
        counts = Counter()
        anchored_tasks = Counter()
        with subprocess.Popen(argv, stdout=subprocess.PIPE, text=True) as proc:
            task = None
            frames = []
            # perf separates records by an empty line. Flush the final record as well.
            for line in chain(proc.stdout, ["\n"]):
                if match := HEADER.fullmatch(line.strip()):
                    assert task is None, line
                    task = match.groups()
                    continue
                if task is None:
                    continue
                if not line.strip():
                    comm, pid, tid = task
                    counts["cpu3_cycles"] += 1
                    counts["sched_pipe_comm_cycles"] += comm == PIPE_COMM
                    if comm == PIPE_COMM and frames and frames[0] is not None:
                        # Parent return PCs are mapped at the preceding ARM-mode instruction.
                        names = [frame_name(pc - (4 if index else 0)) if pc is not None else None
                                 for index, pc in enumerate(frames)]
                        ranks = [rank for rank, name in enumerate(names) if name in top]
                        anchored = bool(PIPE_ANCHORS.intersection(names))
                        if anchored:
                            counts["sched_pipe_with_pipe_read_or_write"] += 1
                            anchored_tasks[(pid, tid)] += 1
                        if ranks:
                            counts["sched_pipe_with_top50"] += 1
                        if anchored and ranks:
                            counts["sched_pipe_with_pipe_and_top50"] += 1
                            workload.update(name for name in names if name)
                        for index, name in enumerate(names):
                            if name not in r1:
                                continue
                            for rank in ranks:
                                observe(broad, names, index, rank)
                                if anchored:
                                    observe(pipe, names, index, rank)
                    task, frames = None, []
                elif line.startswith("\t") and not line.endswith(" (inlined)\n"):
                    m = FRAME.fullmatch(line.rstrip())
                    if m:
                        assert m[1].lower() == m[2].lower(), line
                    frames.append(int(m[1], 16) if m else None)
            assert proc.wait() == 0
        assert counts["sched_pipe_with_pipe_and_top50"] > 0
        session_records.append({"file": str(path.relative_to(root)), "sha256": archive_sha, "counts": dict(counts),
                                "anchored_tasks": [[pid, tid, n] for (pid, tid), n in anchored_tasks.most_common()]})
    def details(group):
        return {name: [{"top50": anchor, "r1_is": direction, "adjacent": adjacent, "count": count}
                       for (anchor, direction, adjacent), count in hits.most_common()]
                for name, hits in sorted(group.items())}
    return {"sessions": session_records, "workload_symbols": sorted(workload),
            "pipe_anchored_edges": details(pipe), "all_sched_pipe_cpu3_edges": details(broad)}


def inline_sites(tool, path, bodies, targets):
    addresses = {}
    for outer, rows in bodies.items():
        for row in rows:
            start = row["address"]
            for address in range(start, start + row["size"], 4):
                addresses[address] = outer
    query = "".join(f"0x{address:x}\n" for address in sorted(addresses))
    out = cmd(tool, f"--obj={path}", "--output-style=JSON", "--functions=linkage", "--inlines", input=query)
    instances = defaultdict(dict)
    for line in out.splitlines():
        row = json.loads(line)
        if not isinstance(row, dict) or "Symbol" not in row:
            continue
        address = int(row["Address"], 16)
        for frame in row["Symbol"][:-1]:
            name = frame["FunctionName"]
            if name not in targets:
                continue
            outer = addresses[address]
            parent = row["Symbol"][-1]
            call_site = (parent["FileName"], parent["Line"], frame["StartFileName"], frame["StartLine"], outer)
            # Preserve representative PC and concrete coverage per outer/callsite.
            interval = instances[name].setdefault(call_site, {"outer": outer, "at": address, "pcs": []})
            interval["pcs"].append(address)
    return {name: sorted(sites.values(), key=lambda site: site["at"]) for name, sites in instances.items()}, len(addresses)


def footprint(bodies, inlines, names):
    result = {}
    for size in (64, 4096, 65536):
        pages = {address // size for n in names for row in bodies.get(n, [])
                 for address in range(row["address"] // size * size, row["address"] + row["size"], size)}
        inline_pages = {pc // size for n in names for site in inlines.get(n, []) for pc in site["pcs"]}
        result[str(size)] = {"out_of_line_count": len(pages), "with_observed_inlines_count": len(pages | inline_pages),
                             "out_of_line_bases": [p * size for p in sorted(pages)],
                             "with_observed_inlines_bases": [p * size for p in sorted(pages | inline_pages)]}
    return result


def coverage(root, docs, source, base, selected):
    cfg = base / ".config"
    flags = dict(line.rstrip().split("=", 1) for line in cfg.open() if line.startswith("CONFIG_"))
    assert all(flags[k] == "y" for k in ("CONFIG_CC_IS_CLANG", "CONFIG_CC_HAS_NO_PROFILE_FN_ATTR", "CONFIG_DEBUG_FS"))
    layouts = read(root / TRAIN / "link-maps/kbase-input-sections.json")
    gcno = read(selected / "gcno-map.json")["linked"]
    gcno_objects = {Path(row["file"]).with_suffix(".o").as_posix() for row in gcno}
    reasons = Counter()
    objects = defaultdict(Counter)
    executable = {name for name, _, _, flags in section_table(base / "vmlinux").values() if "X" in flags}
    for entry in layouts:
        if entry["output"] not in executable or not entry["bytes"]:
            continue
        object_name = re.fullmatch(r"vmlinux\.a\((.+)\)", entry["object"])
        if not object_name:
            reasons["other_link_inputs_bytes"] += entry["bytes"]
            continue
        obj = object_name[1]
        kind = [ext for ext in (".c", ".S", ".s") if (source / Path(obj).with_suffix(ext)).is_file()]
        if kind != [".c"]:
            reasons["assembly_bytes" if kind in ([".S"], [".s"]) else "unclassified_bytes"] += entry["bytes"]
            continue
        row = objects[obj]
        row["c_bytes"] += entry["bytes"]
        if entry["input_section"].startswith((".noinstr.text", ".cpuidle.text")) or obj in SAFE_HOLDOUTS:
            row["withheld_bytes"] += entry["bytes"]
        if obj in gcno_objects:
            row["selective_gcno_bytes"] += entry["bytes"]
    totals = sum((Counter(row) for row in objects.values()), Counter())
    additional = sum(row["c_bytes"] - row["withheld_bytes"] for obj,row in objects.items() if obj not in gcno_objects)
    selection = read(docs / "docs/kernel/autofdo/evidence/30-k2b/selection.json")
    dynamic = {"selected": selection["covered"], "known_c": selection["total"]["C"],
               "ambiguous_directory": selection["total"]["ambiguous_C_directory"], "remainder": selection["total"]["C"] - selection["covered"]}
    eligible_tu = sum(row["c_bytes"] > row["withheld_bytes"] for row in objects.values())
    modeled = {"c_text_total": totals["c_bytes"], "eligible_c_text_bytes": totals["c_bytes"] - totals["withheld_bytes"],
               "linked_c_TUs": len(objects), "eligible_c_TUs": eligible_tu, "selected_gcno_total": len(gcno_objects),
               "selected_c_text_bytes": totals["selective_gcno_bytes"], "excluded_c_text_bytes": totals["withheld_bytes"],
               "additional_c_text_bytes": additional, "other_code_bytes": dict(reasons),
               "selective_gcno_TUs_with_c_text": len(set(objects) & gcno_objects)}
    return {"static": modeled, "dynamic": dynamic, "object_proxy": objects,
            "configured_holdouts": sorted(SAFE_HOLDOUTS), "config_sha256": sha(cfg)}


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n")


def main():
    args = argparse.ArgumentParser()
    for name in ("root", "repo", "out"):
        args.add_argument("--" + name, type=Path, required=True)
    args = args.parse_args()
    root, docs, out = args.root.resolve(), args.repo.resolve(), args.out.resolve()
    kernel = root / "temp/kernel-afdo-k0"
    offline = kernel / "k3/offline"
    tools = root / "temp/kernel-afdo-k1/profgen-k1b/review/tool-wrappers"
    records = {}
    for label, (relative, build_id) in IMAGES.items():
        path = root / relative / "vmlinux"
        assert NOTE.search(cmd("readelf", "-nW", path))[1] == build_id
        records[label] = {"path": str(path.relative_to(root)), "build_id": build_id, "bytes": path.stat().st_size}
    gcov, hyb_v2 = (profiles(offline / name) for name in ("gcov.proftext", "hyb-v2.readback.proftext"))
    r1 = set(hyb_v2) - set(gcov)
    assert (len(gcov), len(r1), len(hyb_v2)) == (2151, 846, 2997)
    assert all(gcov[name] == hyb_v2[name] for name in gcov)
    gate = read(offline / "hyb-v2-gate.json")
    details = read(offline / "pipe-gap-functions.json")
    top = set(read(offline / "pipe-gap-summary.json")["selected"])
    assert set(details) == top and len(top) == 50
    thresholds = tuple((gate["summaries"][k]["hot"], gate["summaries"][k]["cold"]) for k in ("gcov", "v2"))
    assert thresholds == ((267764, 54), (220564, 60))
    weights = {label: {name: profile_weights(values, *threshold) for name, values in profile.items()}
               for label, profile, threshold in zip(("gcov", "hyb_v2"), (gcov, hyb_v2), thresholds, strict=True)}
    by_addr, _ = functions(root / records["base"]["path"])
    stacks = callchains(root, by_addr, top, r1)
    out.mkdir(exist_ok=True)
    write(out / "stacks.json", stacks)
    domains = ("entry_class", "own_line_class", "line_class_including_inlines")
    changes = {domain: {name: [weights["gcov"][name][domain], weights["hyb_v2"][name][domain]]
                        for name in sorted(gcov) if weights["gcov"][name][domain] != weights["hyb_v2"][name][domain]}
               for domain in domains}
    paths = set(stacks["workload_symbols"])
    r1_pipe = set(stacks["pipe_anchored_edges"])
    r1_broad = set(stacks["all_sched_pipe_cpu3_edges"])
    assert r1_pipe <= r1_broad
    relevant = paths | top | PIPE_ANCHORS | r1_pipe
    for label in ("gcov", "hyb_v2"):
        folder = (root / records[label]["path"]).parent
        intervals = map_intervals(folder / "link.map")
        markers = read(folder / "layout.json")["candidate"]
        _, syms = functions(folder / "vmlinux")
        bodies = {}
        matched_clones = defaultdict(set)
        for actual in syms:
            if clone := re.fullmatch(r"(.+)\.(?:isra|constprop|part|cold|llvm)(?:\.[\w.]+)?", actual):
                if clone[1] in relevant:
                    matched_clones[clone[1]].add(actual)
        for name in relevant:
            variants = {name} | matched_clones[name]
            functions_found = sorted({f for variant in variants for f in syms.get(variant, [])},
                                     key=lambda sym: (sym.address, sym.size, sym.name))
            rows = [{"symbol": f.name, **code_region(f, intervals, markers)} for f in functions_found]
            if name in details and Path(details[name]["source"]).suffix == ".c":
                obj = Path(details[name]["source"]).with_suffix(".o").as_posix()
                rows = [row for row in rows if row["object"] == obj]
            if rows:
                bodies[name] = rows
        inline, searched = inline_sites(tools / "llvm-symbolizer", folder / "vmlinux", bodies,
                                        set(relevant))
        records[label]["inline_instruction_probes"] = searched
        records[label]["functions"] = {n: {"out_of_line": bodies.get(n, []),
                                          "inlined_into": [{"outer": site["outer"], "address": site["at"],
                                                            "probe_count": len(site["pcs"])} for site in inline.get(n, [])]}
                                      for n in sorted(relevant)}
        records[label]["footprint"] = {domain: footprint(bodies, inline, group) for domain, group in
                                       (("top50", top), ("pipe_path", paths),
                                        ("top50_on_pipe_stack", paths & top), ("pipe_r1", r1_pipe))}
        records[label]["map_sha256"] = sha(folder / "link.map")
    sources = kernel / "k1f-2/source"
    base = (root / records["base"]["path"]).parent
    selected = (root / records["selective"]["path"]).parent
    feasibility = coverage(root, docs, sources, base, selected)
    for label in ("base", "selective"):
        path = root / records[label]["path"]
        records[label]["sections"] = {name: length for name, _, length, _ in section_table(path).values()
                                      if name in (".text", ".init.text", ".data", ".rodata", ".bss")}
        records[label]["linker_span"] = {}
        with (path.parent / "System.map").open() as inp:
            for line in inp:
                fields = line.split()
                if len(fields) == 3 and fields[2] in ("_text", "_stext", "_etext", "_end"):
                    records[label]["linker_span"][fields[2]] = int(fields[0], 16)
    for label, name in (("gcov", "gcov.proftext"), ("hyb_v2", "hyb-v2.readback.proftext")):
        records[label]["profile_text_sha256"] = sha(offline / name)
    write(out / "layout.json", {"images": records, "coverage": feasibility,
                                "pipe_top50": sorted(top, key=lambda n: (-details[n]["gcov_entry"], n)),
                                "rank_counts": {name: details[name]["gcov_entry"] for name in sorted(top)},
                                "scope": {"pipe_top50_in_observed_path": sorted(top & paths)}})
    write(out / "weights.json", {"factor": gate["factor"], "thresholds": dict(zip(weights, thresholds)),
                                 "common_changes": changes, "common_weights": {n: {label: p[n] for label,p in weights.items()}
                                                                              for n in sorted(top | set().union(*changes.values()))},
                                 "r1_pipe_anchored": {n: weights["hyb_v2"][n] for n in sorted(r1_pipe)},
                                 "r1_all_cpu3_sched_pipe": {n: weights["hyb_v2"][n] for n in sorted(r1_broad)},
                                 "r1_added_roots": {n: weights["hyb_v2"][n] for n in sorted(r1)},
                                 "r1_partition": {d: dict(Counter(weights["hyb_v2"][n][d] for n in r1)) for d in domains}})
    print("top50", len(top), "pipe anchors", len(paths), "R1", len(r1_pipe), "R1 broad", len(r1_broad),
          "common changes", {d: len(v) for d, v in changes.items()}, "coverage", feasibility["static"])


if __name__ == "__main__":
    main()
