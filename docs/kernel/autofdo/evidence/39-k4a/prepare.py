"""Prepare K4a using frozen GCOV line counts, archived maps and source only."""
from bisect import bisect_right
from collections import Counter, defaultdict
from difflib import unified_diff
from hashlib import file_digest
import json
from pathlib import Path
import re
import runpy
import shlex
import subprocess
import sys

repo, root, out = (Path(s).resolve() for s in sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
kernel = root / "temp/kernel-afdo-k0"
k1 = root / "temp/kernel-afdo-k1"
docs = repo / "docs/kernel/autofdo"
ev = docs / "evidence"
inputs = kernel / "k2b-continue/profiles"
src = kernel / "k2b-continue/source"
k_repo = kernel / "linux-rpi-board"
k = "0fac5de6a63091d141ad1cd3ed9d9e92b8dde708"
profdata = k1 / "profgen-k1b/review/tool-wrappers/llvm-profdata"
helper = runpy.run_path(str(ev / "36-k3a/scripts/hybrid_v2.py"))
ORIGINAL = "23693afab064fa7ebac233346446db7a647627c3c24f3bfb7b84dc3a90c02fa9"
TARGETS = {"kernel/rcu/tree.o", "arch/arm/mm/mmu.o"}
SELECTED = {"kernel/sched", "kernel/locking", "fs", "mm", "lib", "kernel"}
command_log = []


def get(path):
    return json.loads(path.read_text())


def put(name, value):
    (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(*args, **kwargs):
    argv = list(map(str, args))
    command_log.append(shlex.join(argv))
    return subprocess.run(argv, check=True, text=True, capture_output=True, **kwargs).stdout


def gcov_records(path):
    """Read the converter's unscaled, outer-only GCOV line counts."""
    parsed = {}
    for name, group in helper["parse"](path.read_text()).items():
        body = {}
        for line in group[1:]:
            row = helper["BODY"].fullmatch(line)
            assert row and row[1] == " " and not row[3] and not row[5], (name, line)
            offset, hits = int(row[2]), int(row[4])
            assert offset not in body
            body[offset] = hits
        total, head = helper["header"](group)
        parsed[name] = (total, head, body)
    return parsed


def sum_gcov(paths):
    combined = {}
    for path in paths:
        for name, (total, head, body) in gcov_records(path).items():
            totals = combined.setdefault(name, [0, 0, Counter()])
            totals[0] += total
            totals[1] += head
            totals[2].update(body)
    return {n: (v[0], v[1], dict(v[2])) for n, v in combined.items()}


def make_profiles():
    version = run(profdata, "--version").strip()
    assert re.search(r"22\.1\.8\b", version), version
    quality = get(ev / "31-k2b/profiles/gcov-quality.json")
    assert quality == get(inputs / "gcov-quality.json") and quality["gcov_sha256"] == ORIGINAL
    old = ev / "31-k2b/profiles/K-AFDO-GCOV.prof"
    assert digest(old) == ORIGINAL
    full, keep, pipe = [], [], []
    receipts = []
    for row in quality["segments"]:
        relative = f"{row['session']}-{row['workload']}/segment.proftext"
        p = inputs / relative
        assert digest(p) == row["sha256"], relative
        full.append(p)
        (pipe if row["workload"] == "pipe" else keep).append(p)
        receipts.append({"file": str(p.relative_to(root)), "sha256": row["sha256"],
                         "workload": row["workload"], "kept": row["workload"] != "pipe"})
    assert len(full) == 15 and len(keep) == 12 and len(pipe) == 3
    reconstructed = out / "replayed-full.prof"
    run(profdata, "merge", "--sample", "--extbinary", "-o", reconstructed, *full)
    assert reconstructed.read_bytes() == old.read_bytes()
    candidate = out / "K-AFDO-GCOV-LOO.prof"
    run(profdata, "merge", "--sample", "--extbinary", "-o", candidate, *keep)
    summaries = {}
    counts = {}
    for label, binary in (("old", old), ("loo", candidate)):
        text = out / f"{label}.proftext"
        run(profdata, "merge", "--sample", "--text", "-o", text, binary)
        sec_info = run(profdata, "show", "--sample", "--show-sec-info-only", binary)
        (out / f"{label}-sections.txt").write_text(sec_info)
        summaries[label] = helper["read_summary"](binary, sec_info, helper["parse"](text.read_text()))
        assert not summaries[label]["flags"]
        counts[label] = gcov_records(text)
    assert counts["old"] == sum_gcov(full) and counts["loo"] == sum_gcov(keep)
    drop_counts = sum_gcov(pipe)
    for name, (total, head, body) in counts["old"].items():
        retained, removed = (m.get(name, (0, 0, {})) for m in (counts["loo"], drop_counts))
        assert total == retained[0] + removed[0] and head == retained[1] + removed[1]
        assert body == {offset: retained[2].get(offset, 0) + removed[2].get(offset, 0)
                        for offset in retained[2].keys() | removed[2].keys()}
    assert set(counts["old"]) == set(counts["loo"]) | set(drop_counts)
    shown = run(profdata, "show", "--sample", candidate)
    assert shown.strip() and "Function:" in shown
    top = get(ev / "36-k3a/pipe-gap-summary.json")["selected"]
    assert len(top) == 50 and set(top) <= set(drop_counts)
    ordered = sorted(top, key=lambda n: (-drop_counts[n][1], n))

    def classify(count, section):
        hot, cold = summaries[section]["hot"], summaries[section]["cold"]
        return "hot" if count >= hot else "cold" if count <= cold else "warm"

    comparisons = []
    for rank, name in enumerate(ordered, 1):
        row = {"rank": rank, "name": name, "pipe_entry": drop_counts[name][1]}
        for section in ("old", "loo"):
            if record := counts[section].get(name):
                total, head, body = record
                maximum = max(body.values())
                row[section] = {"total": total, "head": head, "entry_class": classify(head + 1, section),
                                "max_line": maximum, "line_class": classify(maximum, section)}
            else:
                row[section] = {"entry_class": "absent", "line_class": "absent"}
        comparisons.append(row)
    receipt = {"version": version, "segments": receipts, "whole_replay_matches_sealed_bytes": True,
               "independent_total_head_body_merge_matches": True, "show_and_text_readback_passed": True,
               "sha256": {"old": ORIGINAL, "loo": digest(candidate)}, "summary": summaries,
               "absent_in_loo": sorted(set(counts["old"]) - set(counts["loo"])),
               "new_in_loo": sorted(set(counts["loo"]) - set(counts["old"])), "top50": comparisons}
    put("loo-receipt.json", receipt)
    (out / "K-AFDO-GCOV-LOO.prof.sha256").write_text(f"{digest(candidate)}  {candidate.name}\n")
    callers = {}
    for name, begin, line in (("__cond_resched", 7245, 7263), ("__kmap_local_pfn_prot", 550, 567)):
        match = get(inputs / "matched-functions.json")[name]
        assert match[2] == begin
        callers[name] = {"source": match[1], "declaration": begin, "call_line": line,
                         "pipe_entry": drop_counts[name][1],
                         "pipe_call_line": drop_counts[name][2].get(line - begin)}
    return callers, sum(sum(m[2].values()) for m in drop_counts.values())


def make_patch():
    targets = {"kernel/rcu/Makefile": ("obj-$(CONFIG_TREE_RCU) += tree.o", "GCOV_PROFILE_tree.o := y"),
               "arch/arm/mm/Makefile": ("KASAN_SANITIZE_mmu.o", "GCOV_PROFILE_mmu.o := y")}
    chunks = []
    head = run("git", "-C", src, "rev-parse", "HEAD").strip()
    assert head.startswith("14d2c5b1435e")
    for path, (needle, line) in targets.items():
        old = run("git", "-C", src, "show", f"HEAD:{path}")
        assert old == run("git", "-C", k_repo, "show", f"{k}:{path}")
        assert old == (src / path).read_text() and old.count(needle) == 1
        lines = old.splitlines(keepends=True)
        index = next(i for i, row in enumerate(lines) if needle in row)
        new = lines[:index + 1] + [line + "\n"] + lines[index + 1:]
        chunks.append(f"diff --git a/{path} b/{path}\n")
        chunks.extend(unified_diff(lines, new, fromfile="a/" + path, tofile="b/" + path))
    path = out / "0001-k4a-extend-selective-gcov.patch"
    path.write_text("".join(chunks))
    run("git", "-C", src, "apply", "--check", path)
    source_files = ["kernel/rcu/tree.c", "kernel/rcu/tree_plugin.h", "arch/arm/mm/mmu.c", "mm/highmem.c",
                    "kernel/sched/core.c", "include/linux/pgtable.h", "include/linux/compiler_types.h",
                    "arch/arm/lib/copy_from_user.S", "arch/arm/lib/uaccess_with_memcpy.c", "scripts/Makefile.lib"]
    lines = {}
    for name in source_files:
        source = run("git", "-C", src, "show", f"HEAD:{name}")
        original = run("git", "-C", k_repo, "show", f"{k}:{name}")
        if name not in ("scripts/Makefile.lib",):
            assert original == source, name
        pattern = r"rcu_all_qs|\bset_ptes\b|arch_kmap_local_set_pte|#define set_pte_at|arm_copy_from_user|noinstr|__no_profile|tree_plugin\.h|__init.*(early|paging)|CONFIG_GCOV_KERNEL"
        lines[name] = [{"line": i, "text": row} for i, row in enumerate(original.splitlines(), 1)
                       if re.search(pattern, row)]
    flags = ["CONFIG_CC_HAS_NO_PROFILE_FN_ATTR", "CONFIG_TREE_RCU", "CONFIG_PREEMPT_RCU",
             "CONFIG_PREEMPT_VOLUNTARY", "CONFIG_MMU", "CONFIG_ARM_LPAE", "CONFIG_UACCESS_WITH_MEMCPY",
             "CONFIG_GCOV_KERNEL", "CONFIG_GCOV_PROFILE_ALL"]
    config = (kernel / "k2b-continue/artifacts/.config").read_text()
    config = {flag: next((line for line in config.splitlines() if line in
                          (flag + "=y", "# " + flag + " is not set")), "absent (n)") for flag in flags}
    assert all(config[flag].endswith("=y") for flag in
               ("CONFIG_CC_HAS_NO_PROFILE_FN_ATTR", "CONFIG_TREE_RCU", "CONFIG_MMU", "CONFIG_ARM_LPAE", "CONFIG_GCOV_KERNEL"))
    assert not config["CONFIG_PREEMPT_RCU"].endswith("=y")
    assert config["CONFIG_GCOV_PROFILE_ALL"] == "# CONFIG_GCOV_PROFILE_ALL is not set"
    compiled = set((kernel / "k2b-continue/artifacts/vmlinux-a-members.txt").read_text().splitlines())
    assert TARGETS <= compiled
    notes = get(kernel / "k2b-continue/artifacts/gcno-map.json")["linked"]
    notes = {Path(row["file"]).with_suffix(".o").as_posix() for row in notes}
    assert not TARGETS & notes
    put("source-receipt.json", {"board_source": k, "patch_base": head, "patch_sha256": digest(path),
                               "unchanged_source_references": lines, "config": config,
                               "targets_linked": sorted(TARGETS), "selected_gcov_TUs": len(notes),
                               "targets_already_instrumented": [], "apply_check": "passed"})
    return notes


def inspect_map():
    linkmap = k1 / "k1e/link-maps/kbase-input-sections.json"
    inputs = get(linkmap)
    compiled = {}
    ranges = []
    object_alloc = defaultdict(Counter)
    for row in inputs:
        object_name = re.fullmatch(r"vmlinux\.a\((.+\.o)\)", row["object"])
        if not (object_name and row["bytes"]):
            continue
        obj = object_name[1]
        output, size = row["output"], row["bytes"]
        if obj in TARGETS and not output.startswith(".debug"):
            object_alloc[obj][output] += size
        if ".text" not in output:
            continue
        kind = compiled.get(obj)
        if kind is None:
            found = [ext for ext in (".c", ".S", ".s") if (src / Path(obj).with_suffix(ext)).is_file()]
            kind = compiled[obj] = found[0] if len(found) == 1 else "unknown"
        if kind != "unknown":
            ranges.append((row["address"], row["address"] + size, obj, kind))
    ranges.sort()
    assert all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])), "C/assembly text ranges overlap"
    return ranges, object_alloc, digest(linkmap)


def pipe_ip_coverage(ranges, notes):
    addresses = [row[0] for row in ranges]
    by_position, by_context, by_root = (defaultdict(set) for _ in range(3))
    input_rows = []
    for session in (1, 2, 3):
        path = k1 / f"k1e/session-{session:02d}/pipe/symbolized-accepted.jsonl"
        input_rows.append({"file": str(path.relative_to(root)), "sha256": digest(path)})
        with path.open() as data:
            for line in data:
                raw = json.loads(line)
                frames = raw["Symbol"][::-1]
                if not frames or not all(f["Line"] and f["FunctionName"] not in ("", "<invalid>") for f in frames):
                    continue
                ip = int(raw["Address"], 16)
                i = bisect_right(addresses, ip) - 1
                if i < 0 or ip >= ranges[i][1]:
                    continue
                _, _, obj, ext = ranges[i]
                by_root[frames[0]["FunctionName"]].add((obj, ext))
                context = (frames[0]["FunctionName"],)
                for frame, callee in zip(frames, frames[1:]):
                    loc = ((frame["Line"] - frame["StartLine"]) & 0xffff, frame["Discriminator"])
                    context += (loc, callee["FunctionName"])
                    by_context[context].add((obj, ext))
                leaf = frames[-1]
                key = context + (((leaf["Line"] - leaf["StartLine"]) & 0xffff, leaf["Discriminator"]),)
                by_position[key].add((obj, ext))

    profile = inputs / "ip-pipe.proftext"
    mass, dirs, targets, on_method = (Counter() for _ in range(4))
    for name, group in helper["parse"](profile.read_text()).items():
        frames = [(name,)]
        for line in group[1:]:
            if m := helper["INLINE"].fullmatch(line):
                depth = len(m[1])
                frames = frames[:depth] + [frames[depth - 1] + ((int(m[2]), int(m[3] or 0)), m[4])]
                continue
            m = helper["BODY"].fullmatch(line)
            depth = len(m[1])
            loc = (int(m[2]), int(m[3] or 0))
            count = int(m[4])
            context = frames[depth - 1]
            opts = None
            for method, table, key in (("line", by_position, context + (loc,)),
                                       ("context", by_context, context), ("root", by_root, name)):
                opts = table.get(key)
                if opts:
                    break
            kinds = {ext for _, ext in opts or ()}
            if kinds == {".c"}:
                mass["known_c"] += count
                on_method[method] += count
                if len(opts) != 1:
                    mass["ambiguous_c_object"] += count
                    continue
                obj = next(iter(opts))[0]
                dirs[str(Path(obj).parent)] += count
                if obj in notes:
                    mass["old_selection_actual_gcno"] += count
                if str(Path(obj).parent) in SELECTED:
                    mass["old_selection_six_directories"] += count
                if obj in TARGETS:
                    targets[obj] += count
            elif kinds and kinds <= {".S", ".s"}:
                mass["assembly"] += count
            else:
                mass["unknown_or_mixed"] += count
    return {"profile": {"file": str(profile.relative_to(root)), "sha256": digest(profile)},
            "input_symbolization": input_rows, "body_counts": dict(mass), "attribution": dict(on_method),
            "by_target": dict(targets), "by_directory": dict(dirs),
            "increment_of_known_c_pct": 100 * sum(targets.values()) / mass["known_c"]}


def estimate_size(objects):
    history = get(ev / "29-k2a/r2/size-estimate.json")["objects"]
    xz_select = get(kernel / "k2b-continue/artifacts/image-identity.json")["zimage_bytes"]
    cap = get(ev / "38-k3c/gcov-all-estimates.json")["scenario"]["boot_a_payload_limit_after_replacing_HYB_v2"]
    layout = get(ev / "38-k3c/layout.json")["images"]["selective"]
    slack = layout["linker_span"]["_etext"] - layout["linker_span"]["_stext"] - layout["sections"][".text"]
    base_init = sum(sum(v for s, v in sections.items() if s != ".bss") for sections in objects.values())
    base_code = sum(sections[".text"] for sections in objects.values())
    ratios = [o["gcov"]["initialized"] / o["base"]["initialized"] for o in history.values()]
    code_ratios = [o["gcov"]["code"] / o["base"]["code"] for o in history.values()]
    growth = [round(base_init * (ratio - 1)) for ratio in (min(ratios), max(ratios))]
    text_growth = round(base_code * (max(code_ratios) - 1))
    ceiling_proxy = xz_select + growth[1]
    return {"kbase_object_alloc_sections": objects, "base_initialized_link_bytes": base_init,
            "base_ordinary_text_bytes": base_code, "trial_init_ratio_bound": [min(ratios), max(ratios)],
            "trial_code_ratio_max": max(code_ratios), "added_initialized_bytes_scenarios": growth,
            "text_delta_high_proxy": text_growth, "selective_text_alignment_slack": slack,
            "xz_selective_actual": xz_select, "xz_high_proxy_no_compression_credit_for_added_bytes": ceiling_proxy,
            "xz_conservative_sensitivity_with_extra_2MiB": ceiling_proxy + 2 * 1024**2,
            "boot_a_limit": cap, "historical_gzip_selective": 17378248,
            "estimated_margin_at_high_proxy": cap - ceiling_proxy}


callers, mass = make_profiles()
notes = make_patch()
ranges, objects, map_sha = inspect_map()
coverage = pipe_ip_coverage(ranges, notes)
coverage.update({"k2b_call_sites": callers, "k2b_pipe_gcov_body_mass": mass, "kbase_input_map_sha256": map_sha,
                 "added_gcda_present_in_k2b": False})
put("coverage-and-size.json", {"coverage": coverage, "size": estimate_size(objects)})
(out / "commands.log").write_text("\n".join(command_log) + "\n")
print("K4a complete", json.dumps({"coverage": coverage["by_target"], "C_total": coverage["body_counts"]["known_c"],
                                 "source_and_apply": "passed", "full_profile_replay": "byte identical"}))
