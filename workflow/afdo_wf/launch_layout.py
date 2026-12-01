"""First-entry symbolization and static ELF launch-layout metrics."""

import bisect
from collections import Counter, defaultdict
from dataclasses import dataclass
import math
import os
from pathlib import Path
import re
import subprocess

from .common import require


@dataclass(frozen=True)
class Function:
    name: str
    address: int
    size: int


@dataclass(frozen=True)
class Text:
    build_id: str
    address: int
    size: int
    thumb: bool
    functions: tuple


def inspect_elf(path, symbols=None):
    """Use the allocated .text layout; use same-build debuginfo when stripped."""
    def read(*args):
        return subprocess.check_output(['readelf', '-W', *args], text=True,
                                       env={**os.environ, 'LC_ALL': 'C'})

    def identity(file):
        ids = re.findall(r'Build ID:\s+([0-9a-f]+)', read('-n', str(file)))
        require(len(ids) == 1, 'exactly one ELF build ID required: '+str(file))
        return ids[0]

    ident = identity(path)
    symbols = Path(symbols or path)
    require(ident == identity(symbols), 'ELF/debug build ID mismatch')
    section = re.compile(r'^\s*\[\s*(\d+)\]\s+\.text\s+\S+\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)', re.M)
    count = re.findall(section, read('-S', str(path)))
    sym_count = re.findall(section, read('-S', str(symbols)))
    require(len(count) == len(sym_count) == 1 and count[0][1:] == sym_count[0][1:],
            'different allocated ELF and symbol-table .text')
    _, address, size = count[0]
    lo, length = int(address, 16), int(size, 16)
    thumb = bool(re.search(r'^\s*Machine:\s+ARM\s*$', read('-h', str(path)), re.M))
    pattern = re.compile(r'^\s*\d+:\s+([0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+|\d+)\s+FUNC\s+\S+\s+\S+\s+(\d+)\s+(\S+)', re.M)
    rows = set()
    for value, extent, index, name in pattern.findall(read('-s', str(symbols))):
        if index != sym_count[0][0]:
            continue
        address = int(value, 16)
        address = address & ~1 if thumb else address
        extent = int(extent, 16 if extent.startswith('0x') else 10)
        name = name.partition('@')[0]
        require(lo <= address < lo + length and address + extent <= lo + length,
                'function outside .text: '+name)
        rows.add(Function(name, address, extent))
    require(rows, '.text defined function symbols absent')
    return Text(ident, lo, length, thumb, tuple(sorted(rows, key=lambda f: (f.address, f.name, f.size))))


def parse_trace(path):
    rows = Path(path).read_text().splitlines()
    require(len(rows) >= 2, 'entry trace is incomplete')
    header, expected, dropped = rows[0].split('\t')
    require(header == 'M6-entry-v1' and int(dropped) == 0, 'entry trace overflow or bad header')
    require(rows[-1] == 'END\t0', 'entry trace unresolved or incomplete')
    require(len(rows)-2 == int(expected), 'entry trace row count mismatch')
    result = []
    for line_no, line in enumerate(rows[1:-1]):
        index, build_id, pc = line.split('\t')
        require(int(index) == line_no and re.fullmatch(r'(?:[0-9a-f]{2})+', build_id)
                and re.fullmatch(r'[0-9a-f]+', pc),
                'entry trace identity or sequence mismatch')
        result.append((build_id, int(pc, 16)))
    return result


def symbolize(records, targets):
    """Resolve the call site before the return PC, including Thumb LR bit."""
    indices = {}
    names = {}
    for name, target in targets.items():
        require(target.build_id not in indices, 'duplicate target build ID')
        offsets = [f.address for f in target.functions]
        indices[target.build_id] = target, offsets
        names[target.build_id] = name

    results = {name: [] for name in targets}
    emitted = {name: set() for name in targets}
    for build_id, pc in records:
        if build_id not in indices:
            continue
        target, offsets = indices[build_id]
        call_site = (pc & ~1 if target.thumb else pc) - 1
        i = bisect.bisect_right(offsets, call_site) - 1
        require(i >= 0, 'entry point before .text: '+hex(pc))
        covering = []
        while i >= 0 and not covering:
            address = offsets[i]
            start = bisect.bisect_left(offsets, address)
            covering = [row for row in target.functions[start:i+1] if call_site < row.address + row.size]
            i = start - 1
        require(covering, 'entry point is outside a sized function: '+hex(pc))
        dso = names[build_id]
        aliases = tuple(sorted({row.name for row in covering}))
        key = (address, aliases)
        if key not in emitted[dso]:
            emitted[dso].add(key)
            results[dso].append(dict(address=address, aliases=aliases))
    return results


def merge_spans(spans):
    result = []
    for start, end in sorted(spans):
        if end <= start:
            continue
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(end, result[-1][1]))
        else:
            result.append((start, end))
    return result


def interval_bytes(spans):
    return sum(end - start for start, end in merge_spans(spans))


def kendall_address_tau(addresses):
    """τ-b for the ordered list positions versus possibly tied ELF addresses."""
    n = len(addresses)
    if n < 2:
        return None
    ranks = {value: index for index, value in enumerate(sorted(set(addresses)), 1)}
    bit = [0] * (len(ranks) + 1)
    discordant = 0
    for i, address in enumerate(addresses):
        j = ranks[address]
        before = 0
        while j:
            before += bit[j]
            j &= j - 1
        discordant += i - before
        j = ranks[address]
        while j < len(bit):
            bit[j] += 1
            j += j & -j
    pairs = n * (n - 1) // 2
    tied = sum(c * (c - 1) // 2 for c in Counter(addresses).values())
    denominator = math.sqrt(pairs * (pairs - tied))
    return (pairs - tied - 2 * discordant) / denominator if denominator else None


def measure(text, names, *, ordered=False):
    """Match entries and model the windows spanned by their full code ranges."""
    names = tuple(names)
    by_name = defaultdict(set)
    for function in text.functions:
        by_name[function.name].add((function.address, function.size))

    hits = [by_name[name] for name in names if name in by_name]
    ambiguities = sorted({name for name in names if len(by_name.get(name, ())) > 1})
    code = {(address, size) for matches in hits for address, size in matches}
    zero_size = sorted({name for name in names if any(size == 0 for _, size in by_name.get(name, ()))})
    result = dict(total=len(names), matched=len(hits), match_rate=len(hits)/len(names) if names else None,
                  ambiguous_names=ambiguities, zero_sized=zero_size, span=None, non_target_bytes=None,
                  contiguous_at_front=None, kendall_tau=None, windows=None)
    if not code or ambiguities or zero_size:
        return result
    lo = min(addr for addr, size in code)
    hi = max(addr+size for addr, size in code)
    target_spans = [(addr, addr+length) for addr, length in code]
    all_function_spans = [(max(lo, row.address), min(hi, row.address+row.size)) for row in text.functions]
    # A differently sized alias can share selected machine code.
    other = interval_bytes(all_function_spans) - interval_bytes(target_spans)
    first = min(row.address for row in text.functions)
    windows = {}
    for size in (4096, 65536, 131072):
        group_spans = ((addr//size, (addr+length-1)//size+1) for addr, length in code)
        windows[str(size)] = interval_bytes(group_spans)
    result.update(span=[lo, hi], address_span=hi-lo, text_address=text.address,
                  text_prefix_bytes=lo-text.address, non_target_bytes=other,
                  contiguous_at_front=lo == first and other == 0, windows=windows,
                  kendall_tau=kendall_address_tau([next(iter(hit))[0] for hit in hits]) if ordered else None)
    return result


def profile_counts(output):
    """Compare complete vectors within each (IRPGO name, CFG hash)."""
    pattern = re.compile(
        r'^  (\S[^\n]*):\n    Hash: (0x[0-9a-f]+)\n    Counters: (\d+)\n'
        r'(?:    Function count: (\d+)\n)?    Block counts: \[([^\n]*)\]$', re.M)
    records = {}
    for name, digest, n, entry, blocks in pattern.findall(output):
        values = tuple(int(s) for s in blocks.split(', ') if s)
        if entry:
            values = (int(entry), *values)
        require(len(values) == int(n), 'profile count vector length mismatch: '+name)
        require((name, digest) not in records, 'duplicate function/hash: '+name)
        records[name, digest] = values
    shown = re.search(r'^Functions shown: (\d+)$', output, re.M)
    require(shown and int(shown[1]) == len(records) and records, 'incomplete per-function profile count output')
    return records


def count_differences(plain, temporal):
    left, right = profile_counts(plain), profile_counts(temporal)
    differences = [
        dict(function=name, cfg_hash=digest, plain=left.get((name, digest)),
             temporal=right.get((name, digest)))
        for name, digest in sorted(left.keys() | right.keys())
        if left.get((name, digest)) != right.get((name, digest))
    ]
    return dict(equal=not differences, plain=len(left), temporal=len(right), differences=differences)


def profile_symbol(name):
    """Match ELF BP's parsed IRPGO name and root-symbol normalization."""
    prefix, delim, symbol = name.partition(';')
    if delim and symbol:
        name = symbol
    name = name.removesuffix('.Tgm')
    return name.rsplit('.llvm.', 1)[0].rsplit('.__uniq.', 1)[0]


def temporal_names(output):
    marker = re.search(r'^Temporal Profile Traces \(samples=(\d+) seen=(\d+)\):$', output, re.M)
    require(marker and int(marker[1]) > 0, 'no startup temporal traces')
    traces = re.findall(r'^  Temporal Profile Trace \d+ \(weight=\d+ count=(\d+)\):\n((?:    [^\n]+\n)+)',
                        output[marker.end():], re.M)
    require(len(traces) == int(marker[1]), 'incomplete startup trace output')
    names = set()
    for count, lines in traces:
        events = [line.strip() for line in lines.splitlines()]
        require(len(events) == int(count), 'temporal profile event count mismatch')
        names.update(map(profile_symbol, events))
    return sorted(names)


def parse_function_order(output):
    """Read llvm-profdata order's function rows, excluding its metadata comments."""
    header = re.match(r'^# Ordered (\d+) functions$', output.split('\n', 1)[0])
    names = [row for row in output.splitlines() if row and not row.startswith('# ')]
    require(header and int(header[1]) == len(names) and names, 'incomplete llvm-profdata order output')
    return names


def partition_function_order(names, instrumented, baseline):
    """Use instrumented DSO membership and keep relative order in each linker list."""
    require(instrumented.keys() == baseline.keys(), 'temporal-order DSO set differs')
    references = {dso: {profile_symbol(f.name) for f in text.functions} for dso, text in instrumented.items()}
    baseline_names = {}
    for dso, text in baseline.items():
        roots = defaultdict(set)
        for function in text.functions:
            roots[profile_symbol(function.name)].add(function.name)
        baseline_names[dso] = roots

    lists = {dso: {} for dso in references}
    assignments = []
    for name in names:
        root = profile_symbol(name)
        targets = {}
        for dso, symbols in references.items():
            if root not in symbols:
                continue
            aliases = baseline_names[dso].get(root, set())
            # Prefer the original spelling. Rename only when the base symbol
            # is unique. Otherwise submit the original name and let LLD warn.
            entry = next(iter(aliases)) if len(aliases) == 1 and name not in aliases else name
            targets[dso] = dict(entry=entry, duplicate=entry in lists[dso],
                                baseline_match=entry in aliases, baseline_aliases=sorted(aliases))
            lists[dso][entry] = None
        assignments.append(dict(name=name, targets=targets))
    return {dso: list(entries) for dso, entries in lists.items()}, assignments
