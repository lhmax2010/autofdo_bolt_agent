"""Reproduce K2b's hybrid partition and change only its scaling direction."""

from collections import Counter
from fractions import Fraction
from pathlib import Path
import difflib
import hashlib
import json
import re
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[2]
TOOLS = WORKSPACE / "temp/kernel-afdo-k1/profgen-k1b/review/tool-wrappers"
EVIDENCE = Path(sys.argv[1]) / "docs/kernel/autofdo/evidence"
DEST = ROOT / "offline"
INPUTS = {
    "gcov": ("31-k2b/profiles/K-AFDO-GCOV.prof", "23693afab064fa7ebac233346446db7a647627c3c24f3bfb7b84dc3a90c02fa9"),
    "v1": ("31-k2b/profiles/K-AFDO-HYB.prof", "f66c39f3772765d5c5f618c5d1c29f334873fbfba31b9b4efe0e12e759e745f3"),
    "r1": ("29-k2a/r1/K-AFDO-R1.prof", "91ea9b27da0fa9ed5bb1c3ff1ecf463d9d8fe7c7ec1f9b026cc4e8a047646418"),
}
HEADER = re.compile(r"([^:\s]+):(\d+):(\d+)")
BODY = re.compile(r"( +)(\d+)(?:\.(\d+))?: (\d+)((?: [^ :]+:\d+)*)")
INLINE = re.compile(r"( +)(\d+)(?:\.(\d+))?: ([^ :]+):(\d+)")
LIMIT = (1 << 64) - 1
HOT, COLD = 990000, 999999


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def tool(args, output=None):
    cmd = [str(TOOLS / "llvm-profdata"), *map(str, args)]
    with (DEST / "profile-commands.log").open("a") as stream:
        print(shlex.join(cmd), file=stream)
    result = subprocess.run(cmd, text=True, capture_output=True, check=True)
    if result.stderr:
        with (DEST / "profile-stderr.log").open("a") as stream:
            stream.write(result.stderr)
    if output:
        output.write_text(result.stdout)
    return result.stdout


def parse(text):
    """Keep the full record bytes, including locations, contexts, and targets."""
    groups = {}
    group = None
    for line in text.splitlines():
        if head := HEADER.fullmatch(line):
            name = head[1]
            if name in groups:
                raise ValueError(f"duplicate outer function {name}")
            groups[name] = group = [line]
        else:
            if group is None or not (BODY.fullmatch(line) or INLINE.fullmatch(line)):
                raise ValueError(f"unexpected LLVM sample profile line {line!r}")
            group.append(line)
    return groups


def header(group):
    match = HEADER.fullmatch(group[0])
    return int(match[2]), int(match[3])


def body_counts(group):
    return [int(body[4]) for line in group[1:] if (body := BODY.fullmatch(line))]


def scale_group(group, factor):
    """Scale only count fields, leaving location/discriminator numbers intact."""
    largest = 0

    def scale(value):
        nonlocal largest
        scaled = int(value) * factor
        if not 0 <= scaled <= LIMIT:
            raise OverflowError(f"{group[0]}: {value} * {factor} overflows uint64")
        largest = max(largest, scaled)
        return str(scaled)

    name, total, head = group[0].rsplit(":", 2)
    result = [f"{name}:{scale(total)}:{scale(head)}"]
    for line in group[1:]:
        prefix, _, value = line.partition(": ")
        if BODY.fullmatch(line):
            hits, *targets = value.split(" ")
            fields = [scale(hits)]
            for target in targets:
                name, count = target.rsplit(":", 1)
                fields.append(f"{name}:{scale(count)}")
            result.append(f"{prefix}: {' '.join(fields)}")
        else:
            assert INLINE.fullmatch(line)
            callee, count = value.rsplit(":", 1)
            result.append(f"{prefix}: {callee}:{scale(count)}")
    return result, largest


def flatten(groups):
    return "".join("\n".join(lines) + "\n" for _, lines in sorted(groups.items()))


def compare(name, expected, actual):
    lines = list(difflib.unified_diff(flatten(expected).splitlines(True),
                                      flatten(actual).splitlines(True)))
    (DEST / f"{name}.diff").write_text("".join(lines))
    if lines:
        raise ValueError(f"LLVM profile read-back differs in {name}: {len(lines)} diff lines")


def uleb(data):
    value = shift = 0
    for byte in data:
        value |= (byte & 127) << shift
        if byte & 128:
            shift += 7
            if shift >= 70:
                raise OverflowError("invalid uint64 ULEB128")
        else:
            if value > LIMIT:
                raise OverflowError("uint64 ULEB128 overflow")
            yield value
            value = shift = 0
    if shift:
        raise ValueError("truncated ULEB128")


def read_summary(profile, section_header, records):
    match = re.search(r"^ProfileSummarySection - Offset: (\d+), Size: (\d+), Flags: \{([^}]*)\}$",
                      section_header, re.M)
    if not match:
        raise ValueError(f"missing profile summary: {profile}")
    start, size = map(int, match.groups()[:2])
    with profile.open("rb") as stream:
        stream.seek(start)
        values = list(uleb(stream.read(size)))
    total, max_block, max_entry, blocks, functions, count, *values = values
    entries = dict((cutoff, (threshold, n)) for cutoff, threshold, n in
                   zip(values[::3], values[1::3], values[2::3], strict=True))
    if len(entries) != count or list(entries) != sorted(entries):
        raise ValueError(f"invalid summary cutoff table: {profile}")
    freq = Counter(c for group in records.values() for c in body_counts(group))
    assert 0 < total <= LIMIT
    assert (total, max_block, max_entry, blocks, functions) == (
        sum(c * n for c, n in freq.items()), max(freq),
        max(header(group)[1] for group in records.values()), sum(freq.values()), len(records),
    )
    order = iter(sorted(freq.items(), reverse=True))
    running = consumed = threshold = 0
    for cutoff, result in entries.items():
        while running < total * cutoff // 1_000_000:
            threshold, matches = next(order)
            running += threshold * matches
            consumed += matches
        assert result == (threshold, consumed), (profile, cutoff, result, threshold, consumed)
    hot, cold = entries[HOT][0], entries[COLD][0]
    if hot == cold:
        hot, cold = (hot, cold - 1) if cold else (hot + 1, cold)
    return dict(total=total, max_block=max_block, max_entry=max_entry, blocks=blocks,
                outer_functions=functions, hot=hot, cold=cold, cutoffs=entries,
                flags=match[3])


def main():
    profiles = {}
    records = {}
    sections = {}
    for key, (relative, sha) in INPUTS.items():
        path = EVIDENCE / relative
        if digest(path) != sha:
            raise ValueError(f"sealed profile SHA mismatch: {path}")
        profiles[key] = path
        txt = DEST / f"{key}.proftext"
        tool(["merge", "--sample", "--text", "-o", txt, path])
        records[key] = parse(txt.read_text())
        if key != "r1":
            sections[key] = tool(["show", "--sample", "--show-sec-info-only", path],
                                 DEST / f"{key}-sections.txt")

    g, v1, r = (records[name] for name in ("gcov", "v1", "r1"))
    keep = set(v1) - set(g)
    zero_replaced = set(r) - keep - g.keys()
    assert len(g) == 2151 and len(keep) == 846 and len(zero_replaced) == 10
    assert set(g) <= v1.keys() and keep <= r.keys()
    assert all(v1[name] == r[name] for name in keep)
    full_gcov = sum(sum(body_counts(group)) for group in g.values())
    replaced_r1 = sum(sum(body_counts(r[name])) for name in set(r) - keep)
    assert (full_gcov, replaced_r1) == (62571612853, 632013)
    factor = round(Fraction(full_gcov, replaced_r1))
    scaled_groups, maxima = {}, []
    for name in sorted(keep):
        scaled_groups[name], largest = scale_group(r[name], factor)
        maxima.append(largest)
    for group in g.values():
        scale_group(group, 1)
    candidate = g | scaled_groups
    total_mass = sum(sum(body_counts(group)) for group in candidate.values())
    assert total_mass <= LIMIT
    text = DEST / "hyb-v2.input.proftext"
    text.write_text(flatten(candidate))
    profile = DEST / "K-AFDO-HYB-v2.prof"
    tool(["merge", "--sample", "--extbinary", "--profile-isfs", "-o", profile, text])
    profiles["v2"] = profile
    sections["v2"] = tool(["show", "--sample", "--show-sec-info-only", profile], DEST / "v2-sections.txt")
    assert "fs-discriminator" in sections["v2"]
    assert "fs-discriminator" not in sections["gcov"]
    tool(["show", "--sample", profile], DEST / "v2-show.txt")
    output = DEST / "hyb-v2.readback.proftext"
    tool(["merge", "--sample", "--text", "-o", output, profile])
    obtained = records["v2"] = parse(output.read_text())
    assert obtained.keys() == candidate.keys()
    compare("gcov-v2", g, {name: obtained[name] for name in g})
    compare("r1-times-factor-v2", scaled_groups, {name: obtained[name] for name in keep})

    summaries = {key: read_summary(profiles[key], sections[key], records[key])
                 for key in ("gcov", "v1", "v2")}
    rank = {
        "entry": lambda name: header(g[name])[1],
        "total": lambda name: header(g[name])[0],
        "max_line": lambda name: max(body_counts(g[name]), default=0),
    }
    top200 = {}
    for method, metric in rank.items():
        top = sorted(g, key=lambda name: (-metric(name), name))[:200]
        results = {}
        for key, summary in summaries.items():
            hot = summary["hot"]
            results[key] = dict(
                nonhot_entry=[name for name in top if header(records[key][name])[1] + 1 < hot],
                no_hot_line=[name for name in top if max(body_counts(records[key][name]), default=0) < hot],
            )
        top200[method] = dict(ranking=top, results=results)
    nonhot = len(top200["entry"]["results"]["v2"]["nonhot_entry"])
    result = dict(profile_sha256=digest(profile), factor=factor, gcov_roots=len(g), r1_roots=len(keep),
                  r1_zero_replaced=sorted(zero_replaced), gcov_body_mass=full_gcov,
                  replaced_r1_body_mass=replaced_r1, max_scaled_r1_field=max(maxima),
                  max_gcov_field=max(scale_group(group, 1)[1] for group in g.values()),
                  uint64_limit=LIMIT, body_mass=total_mass, source_profiles=INPUTS,
                  summaries=summaries, top200=top200, entry_nonhot=nonhot,
                  entry_nonhot_limit=20, gate_passed=nonhot <= 20)
    (DEST / "hyb-v2-gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: result[key] for key in ("profile_sha256", "factor", "gcov_roots", "r1_roots",
                                                    "entry_nonhot", "gate_passed")}), flush=True)
    return 0 if result["gate_passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
