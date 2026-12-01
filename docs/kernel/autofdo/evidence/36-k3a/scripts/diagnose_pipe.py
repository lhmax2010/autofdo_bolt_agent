"""Compare per-line and per-instruction evidence for the archived pipe sessions."""

from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import file_digest
from pathlib import Path
import json
import re
import shlex
import statistics
import struct
import subprocess

from hybrid_v2 import BODY, INLINE, ROOT, TOOLS, WORKSPACE, header, parse

OUT = ROOT / "offline"
K1 = WORKSPACE / "temp/kernel-afdo-k1"
KBASE = K1 / "kbase/artifacts/arm-rpi4/vmlinux"
K2B = ROOT.parent / "k2b-continue/profiles"
EXPECTED_ID = "96766cfcbff8c33d83ca38152ad02f6a02dd44d4"
PREFIX = "/home/abuild/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/"
ADDRESS = re.compile(r"IP-ADDRESS (0x[0-9a-f]+) sample_count=(\d+) period_sum=(\d+)")
SYMBOL = re.compile(r"\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+FUNC\s+\w+\s+\w+\s+\d+\s+(\S+)\s*")
ASM = re.compile(r"^\s*([0-9a-fA-F]+):\s+([a-zA-Z][\w.]*)\s*(.*)$")
SYSTEM = re.compile(r"^(?:cps|msr|mrs|mcr|mrc|dmb|dsb|isb|svc|udf|bkpt|wfi|wfe|sev|yield|nop|clrex|setend)")
MEMORY = re.compile(r"^(?:ld|st|vld|vst|push|pop|vpush|vpop|pld|pli|swp)")
MULDIV = re.compile(r"^(?:mul|mla|mls|sml|smul|uma|umul|sdiv|udiv|vmul|vmla|vmls|vdiv|vnmul|vnmla|vnmls|vfma|vfms)")
KINDS = ("load_store", "multiply_divide", "branch", "other_alu", "system_excluded")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def tool(argv, **kwargs):
    command = [str(TOOLS / argv[0]), *map(str, argv[1:])]
    with (OUT / "diagnostic-commands.log").open("a") as log:
        print(shlex.join(command), file=log)
    result = subprocess.run(command, text=True, capture_output=True, check=True, **kwargs)
    if result.stderr:
        with (OUT / "diagnostic-stderr.log").open("a") as log:
            log.write(result.stderr)
    return result.stdout


def direct_body(group):
    """Use the GCOV outer body's line offsets and preserve explicit zero counts."""
    lines = {}
    for line in group[1:]:
        body = BODY.fullmatch(line)
        if not body or body[1] != " " or body[3]:
            raise ValueError(f"unexpected GCOV outer record: {line}")
        offset = int(body[2])
        if offset in lines:
            raise ValueError(f"duplicate GCOV line: {line}")
        lines[offset] = int(body[4])
    return lines


def leaf_body(path):
    """Collapse discriminator and inline context into each leaf function's line."""
    totals = defaultdict(Counter)
    for name, group in parse(path.read_text()).items():
        contexts = [name]
        for line in group[1:]:
            if inline := INLINE.fullmatch(line):
                depth = len(inline[1])
                assert depth <= len(contexts)
                contexts = contexts[:depth] + [inline[4]]
            else:
                body = BODY.fullmatch(line)
                depth = len(body[1])
                assert depth <= len(contexts)
                totals[contexts[depth - 1]][int(body[2])] += int(body[4])
    return totals


def average_ranks(values):
    by_value = sorted(range(len(values)), key=values.__getitem__)
    rank = [0.0] * len(values)
    i = 0
    while i < len(values):
        j = i + 1
        while j < len(values) and values[by_value[j]] == values[by_value[i]]:
            j += 1
        for position in by_value[i:j]:
            rank[position] = (i + 1 + j) / 2
        i = j
    return rank


def spearman(left, right):
    if len(left) < 2 or len(set(left)) < 2 or len(set(right)) < 2:
        return None
    return statistics.correlation(average_ranks(left), average_ranks(right))


def normalize(values):
    total = sum(values)
    return [value / total if total else 0.0 for value in values]


def describe(data):
    vals = [v for v in data if v is not None]
    if not vals:
        return dict(valid=0, undefined=len(data))
    quartiles = statistics.quantiles(vals, n=4, method="inclusive") if len(vals) > 1 else vals * 3
    bounds = [-1, -0.5, 0, 0.25, 0.5, 0.75, 1]
    histogram = [sum(low <= v < high or (high == 1 and v == 1) for v in vals)
                 for low, high in zip(bounds, bounds[1:])]
    return dict(valid=len(vals), undefined=len(data) - len(vals), minimum=min(vals),
                q1=quartiles[0], median=quartiles[1], q3=quartiles[2], maximum=max(vals),
                bin_edges=bounds, bin_counts=histogram)


def gcov_pipe():
    segments = [K2B / f"session-{session}-pipe" / "segment.proftext"
                for session in ("01-resume", "02", "03")]
    combined = OUT / "gcov-pipe.proftext"
    tool(["llvm-profdata", "merge", "--sample", "--text", "-o", combined, *segments])
    g = parse(combined.read_text())
    return {name: (header(group)[1], direct_body(group)) for name, group in g.items()}, segments


def address_samples():
    collections = {"ip": Counter(), "r1": Counter()}
    inputs = []
    for label, path in (("ip", K1 / "k1e"), ("r1", ROOT.parent / "k2a/r1/replay")):
        for session in range(1, 4):
            segment = path / f"session-{session:02d}/pipe"
            quality = json.loads((segment / "quality.json").read_text())
            assert quality["verdict"]["identity"] == "verified"
            assert quality["identity"]["binary_build_id"] == EXPECTED_ID
            addresses = segment / "profgen-addresses.txt"
            samples = {}
            for line in addresses.read_text().splitlines():
                if line.startswith(('IP-STATS ', 'IP-IDENTITY ', 'IP-GENERATION ', 'IP-EVENT ')):
                    continue
                match = ADDRESS.fullmatch(line)
                if match is None:
                    raise ValueError(f"invalid address receipt row: {line!r}")
                ip, count, period = int(match[1], 16), int(match[2]), int(match[3])
                assert ip not in samples and period == count * 1000003
                samples[ip] = count
            independently_reported = quality["samples"]["kernel_ip"]["target"]["sample_count"]
            assert sum(samples.values()) == independently_reported
            collections[label].update(samples)
            inputs.append(dict(method=label, path=str(addresses.relative_to(WORKSPACE)),
                               sha256=sha(addresses), distinct_addresses=len(samples),
                               verified_target_samples=independently_reported))
    return collections, inputs


def intervals(selected, output):
    matches = defaultdict(set)
    for line in output.splitlines():
        if (s := SYMBOL.fullmatch(line)) and s[3] in selected and int(s[2]):
            matches[s[3]].add((int(s[1], 16), int(s[2])))
    if missing := [name for name in selected if len(matches[name]) != 1]:
        raise ValueError(f"selected functions lacking unique STT_FUNC: {missing}")
    return {name: next(iter(values)) for name, values in matches.items()}


def disassemble(selected, ranges):
    text = tool(["llvm-objdump", "--disassemble-symbols=" + ",".join(selected),
                 "--no-show-raw-insn", "--mattr=+v7,+hwdiv-arm", KBASE])
    (OUT / "pipe-selected-a32.dis").write_text(text)
    code = {}
    for line in text.splitlines():
        if match := ASM.match(line):
            addr = int(match[1], 16)
            value = (match[2], match[3])
            assert code.get(addr, value) == value
            code[addr] = value
    by_function = {name: {addr: code[addr] for addr in range(start, start + size, 4) if addr in code}
                   for name, (start, size) in ranges.items()}
    assert all(body for body in by_function.values()), [name for name, body in by_function.items() if not body]
    return by_function


def symbolize(code):
    addresses = sorted({addr for function in code.values() for addr in function})
    output = tool(["llvm-symbolizer", "--inlines", "--functions=linkage", "--output-style=JSON",
                   "--obj=" + str(KBASE)], input="".join(f"0x{ip:x}\n" for ip in addresses))
    (OUT / "pipe-selected-dwarf.jsonl").write_text(output)
    rows = [json.loads(line) for line in output.splitlines()]
    assert [int(row["Address"], 16) for row in rows] == addresses
    return {address: row["Symbol"][0] for address, row in zip(addresses, rows, strict=True)}


def read_words(addresses):
    image = struct.Struct("<16sHHIIIIIHHHHHH")
    program = struct.Struct("<IIIIIIII")
    with KBASE.open("rb") as stream:
        fields = image.unpack(stream.read(image.size))
        assert fields[0][:6] == b"\x7fELF\x01\x01" and fields[2] == 40 and fields[9] == program.size
        stream.seek(fields[5])
        segments = [program.unpack(stream.read(program.size)) for _ in range(fields[10])]
        segments = [(vaddr, vaddr + size, file_off) for typ, file_off, vaddr, _, size, _, flags, _ in segments
                    if typ == 1 and flags & 1]
        words = {}
        for addr in sorted(addresses):
            offsets = [start + addr - vaddr for vaddr, end, start in segments if vaddr <= addr and addr + 4 <= end]
            assert len(offsets) == 1 and addr % 4 == 0
            stream.seek(offsets[0])
            words[addr] = struct.unpack("<I", stream.read(4))[0]
    return words


def direct_branch(address, word):
    # A32 B (not BL/BLX), with a sign-extended imm24 and the architected PC+8.
    condition = word >> 28
    if word & 0x0F000000 != 0x0A000000 or condition == 15:
        return None
    displacement = word & 0xFFFFFF
    if displacement & 0x800000:
        displacement -= 1 << 24
    return address + 8 + displacement * 4, condition != 14


def indirect_transfer(op, operands):
    return (op.startswith("bx") and not op.startswith("blx")) or (
        op.startswith(("mov", "ldr", "add", "sub")) and operands.strip().startswith("pc,")) or (
        op.startswith(("pop", "ldm")) and re.search(r"\bpc\b", operands) is not None)


def instr_kind(op, operands, branch):
    if branch or indirect_transfer(op, operands) or re.fullmatch(r"blx?(?:eq|ne|hs|lo|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)?", op):
        return "branch"
    if MEMORY.match(op):
        return "load_store"
    if MULDIV.match(op):
        return "multiply_divide"
    if SYSTEM.match(op):
        return "system_excluded"
    return "other_alu"


def basic_blocks(body, words):
    leaders = {min(body)}
    branches = {}
    branches_skipped = Counter()
    for address, (op, operands) in body.items():
        branch = direct_branch(address, words[address])
        if address - 4 not in body:
            leaders.add(address)
        if branch or indirect_transfer(op, operands):
            if address + 4 in body:
                leaders.add(address + 4)
        if branch:
            target, conditional = branch
            if target in body:
                leaders.add(target)
            if conditional:
                if target in body and address + 4 in body and target != address + 4:
                    branches[address] = (target, address + 4)
                else:
                    branches_skipped["nonlocal_or_degenerate_conditional_target"] += 1
    ordered = sorted(leaders)
    blocks = defaultdict(list)
    for address in sorted(body):
        blocks[ordered[bisect_right(ordered, address) - 1]].append(address)
    return blocks, branches, branches_skipped


def source_offset(name, declaration, frame):
    path, line = declaration
    if (frame["FunctionName"] != name or frame["FileName"].removeprefix(PREFIX) != path or
            frame["StartFileName"].removeprefix(PREFIX) != path or frame["StartLine"] != line or frame["Line"] < line):
        return None
    return frame["Line"] - line


def compare_one(name, g, sampled, body, words, locations, raw, declaration):
    starts = {addr: source_offset(name, declaration, locations[addr]) for addr in body}
    known_offsets = {offset for offset in starts.values() if offset in g}
    all_lines = sorted(g)
    line_sets = {"gcov_source_lines": all_lines, "mapped_kbase_instructions": sorted(known_offsets)}
    rho = {method: {kind: spearman(normalize([g[i] for i in lines]),
                                   normalize([values[name][i] for i in lines]))
                    for kind, lines in line_sets.items()} for method, values in sampled.items()}
    blocks, branches, skipped = basic_blocks(body, words)
    by_block = {block: {starts[addr] for addr in members if starts[addr] in g}
                for block, members in blocks.items()}
    edges = []
    for branch, successors in branches.items():
        target, fallthrough = (by_block[ip] for ip in successors)
        if not target or not fallthrough:
            skipped["missing_gcov_lines_in_successor"] += 1
            continue
        vectors = {"gcov": g, **{method: values[name] for method, values in sampled.items()}}
        weights = {method: [max(vector[line] for line in lines) for lines in (target, fallthrough)]
                   for method, vector in vectors.items()}
        edges.append(dict(branch=f"0x{branch:x}", successors=[f"0x{ip:x}" for ip in successors],
                          target_lines=sorted(target), fallthrough_lines=sorted(fallthrough), weights=weights))

    classes = {kind: Counter() for kind in KINDS}
    omitted = Counter()
    for address, (op, operands) in body.items():
        offset = starts[address]
        if offset not in g or not g[offset]:
            omit = "no_positive_gcov_line"
            if offset is None:
                omit = "other_inline_or_unmapped_source"
            omitted[omit + "_instructions"] += 1
            for method in raw:
                omitted[omit + "_" + method + "_samples"] += raw[method][address]
            continue
        kind = instr_kind(op, operands, direct_branch(address, words[address]))
        classes[kind]["static_instructions"] += 1
        classes[kind]["line_execution_proxy"] += g[offset]
        for method in raw:
            classes[kind][method + "_samples"] += raw[method][address]
    return dict(spearman=rho, ranks_lines={k: len(v) for k, v in line_sets.items()},
                matched_offsets=sorted(known_offsets), gcov_nonzero_lines=sum(bool(x) for x in g.values()),
                gcov_positive_line_mass=sum(g.values()),
                sample_lines={method: sum(bool(values[name][i]) for i in g) for method, values in sampled.items()},
                blocks=len(blocks), conditional_branches=len(branches), skipped_branches=skipped,
                edges=edges, classes=classes, omitted=omitted)


def main():
    notes = tool(["llvm-readelf", "-n", KBASE])
    assert re.findall(r"Build ID: ([0-9a-f]+)", notes) == [EXPECTED_ID]
    base_sha = sha(KBASE)
    declarations = json.loads((K2B / "matched-functions.json").read_text())
    counts, gcov_sources = gcov_pipe()
    assert counts.keys() <= declarations.keys()
    sample_profiles = {method: K2B / f"{method}-pipe.proftext" for method in ("ip", "r1")}
    sampled = {method: leaf_body(path) for method, path in sample_profiles.items()}
    selected = [name for name in sorted(counts, key=lambda n: (-counts[n][0], n))
                if counts[name][0] and declarations[name][1].endswith((".c", ".h"))][:50]
    assert len(selected) == 50
    ranges = intervals(selected, tool(["llvm-readelf", "--symbols", "--wide", KBASE]))
    code = disassemble(selected, ranges)
    locations = symbolize(code)
    words = read_words(locations)
    raw, receipts = address_samples()

    rows = {}
    summary = {"classes": {kind: Counter() for kind in KINDS}, "skipped_branches": Counter(),
               "omitted_instructions": Counter()}
    branch_summary = {method: Counter() for method in sampled}
    summary["branch"] = branch_summary
    for name in selected:
        identity = declarations[name]
        assert identity[0] == name
        row = compare_one(name, counts[name][1], sampled, code[name], words, locations, raw, identity[1:])
        rows[name] = row | {"rank": len(rows) + 1, "gcov_entry": counts[name][0], "source": identity[1],
                            "declaration": identity[2], "start": hex(ranges[name][0]), "size": ranges[name][1]}
        summary["skipped_branches"].update(row["skipped_branches"])
        summary["omitted_instructions"].update(row["omitted"])
        for kind in KINDS:
            summary["classes"][kind].update(row["classes"][kind])
        for edge in row["edges"]:
            weights = edge["weights"]
            gt, gf = weights["gcov"]
            for method, counter in branch_summary.items():
                at, aft = weights[method]
                outcome = "gcov_tied" if gt == gf else (
                    "sample_tied" if at == aft else ("agree" if (at > aft) == (gt > gf) else "disagree"))
                counter[outcome] += 1
    summary["branch_agreement"] = {
        method: dict(decisive_agreement=stat["agree"] / max(1, stat["agree"] + stat["disagree"]),
                     all_gcov_decisive_agreement=stat["agree"] / max(1, stat["agree"] + stat["disagree"] + stat["sample_tied"]))
        for method, stat in branch_summary.items()
    }
    summary["rho"] = {method: {scope: describe([row["spearman"][method][scope] for row in rows.values()])
                                for scope in ("gcov_source_lines", "mapped_kbase_instructions")}
                      for method in sampled}
    summary["inter_function_rho"] = {method: {scope: spearman([counts[n][0] for n in names],
                                                               [sum(weights[n].values()) for n in names])
                                               for scope, names in (("all_gcov", sorted(counts)), ("top50", selected))}
                                     for method, weights in sampled.items()}
    summary["classes"] = {kind: dict(totals) | {
        method + "_samples_per_million_exec_proxy": totals[method + "_samples"] * 1e6 / totals["line_execution_proxy"]
        if totals["line_execution_proxy"] else None for method in raw}
        for kind, totals in summary["classes"].items()}
    summary["inputs"] = dict(kbase_build_id=EXPECTED_ID, kbase_sha256=base_sha,
                             gcov_pipe_segments={str(path.relative_to(WORKSPACE)): sha(path) for path in gcov_sources},
                             sampled_pipe_profiles={str(path.relative_to(WORKSPACE)): sha(path) for path in sample_profiles.values()},
                             profgen_address_receipts=receipts,
                             total_address_samples={key: sum(value.values()) for key, value in raw.items()})
    summary["selected"] = selected
    summary["gcov_pipe_outer_functions"] = len(counts)
    for path, data in (("pipe-gap-summary.json", summary), ("pipe-gap-functions.json", rows)):
        (OUT / path).write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: summary[key] for key in ("rho", "inter_function_rho", "branch", "classes")}))


if __name__ == "__main__":
    main()
