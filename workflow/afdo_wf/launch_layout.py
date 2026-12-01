"""First-entry symbolization and static ELF launch-layout metrics."""

import bisect
from collections import Counter, defaultdict
from dataclasses import dataclass
import math
import os
from pathlib import Path
import re
import subprocess

from .common import require, sha256


@dataclass(frozen=True)
class Function:
    name: str
    address: int
    size: int


@dataclass(frozen=True)
class Load:
    address: int
    offset: int
    file_size: int
    flags: str


@dataclass(frozen=True)
class Text:
    build_id: str
    address: int
    size: int
    thumb: bool
    functions: tuple
    loads: tuple = ()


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
    loads = []
    for line in read('-l', str(path)).splitlines():
        fields = line.split()
        if fields and fields[0] == 'LOAD':
            offset, address, _, file_size = map(lambda value: int(value, 16), fields[1:5])
            loads.append(Load(address, offset, file_size, ''.join(fields[6:-1])))
    require(any('E' in row.flags and row.address <= lo <= lo+length <= row.address+row.file_size for row in loads),
            '.text not fully covered by an executable PT_LOAD')
    return Text(ident, lo, length, thumb, tuple(sorted(rows, key=lambda f: (f.address, f.name, f.size))), tuple(loads))


def entry_trace(path):
    """Read both historical and v0.2 traces, including late callback counts."""
    rows = Path(path).read_text().splitlines()
    require(len(rows) >= 2, 'entry trace is incomplete')
    header, expected, dropped = rows[0].split('\t')
    require(header in ('M6-entry-v1', 'M6-entry-v2') and int(dropped) == 0,
            'entry trace overflow or bad header')
    footer = rows[-1].split('\t')
    version = int(header[-1])
    require(footer[:2] == ['END', '0'] and len(footer) == version+1
            and (version == 1 or footer[2].isdecimal()), 'entry trace unresolved or incomplete')
    late = int(footer[2]) if version == 2 else None
    require(len(rows)-2 == int(expected), 'entry trace row count mismatch')
    result = []
    load_bias = {}
    for line_no, line in enumerate(rows[1:-1]):
        columns = line.split('\t')
        require(len(columns) == version+2, 'entry trace column count mismatch')
        index, build_id, pc = columns[:3]
        if version == 2:
            require(re.fullmatch(r'[0-9a-f]+', columns[3]), 'invalid ELF load bias')
            bias = int(columns[3], 16)
            require(load_bias.setdefault(build_id, bias) == bias, 'inconsistent ELF load bias')
        require(int(index) == line_no and re.fullmatch(r'(?:[0-9a-f]{2})+', build_id)
                and re.fullmatch(r'[0-9a-f]+', pc),
                'entry trace identity or sequence mismatch')
        result.append((build_id, int(pc, 16)))
    return dict(records=result, version=version, late=late, load_bias=load_bias)


def parse_trace(path):
    return entry_trace(path)['records']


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


def file_spans(text, virtual_spans):
    """Map exact virtual byte ranges through the file-backed executable loads."""
    result = []
    for begin, end in merge_spans(virtual_spans):
        regions = []
        for load in text.loads:
            if 'E' not in load.flags:
                continue
            first = max(begin,load.address)
            last = min(end,load.address+load.file_size)
            if first < last:
                regions.append((first,last))
                result.append((load.offset+first-load.address,load.offset+last-load.address))
        require(interval_bytes(regions) == end-begin, 'function range not covered by an executable file-backed PT_LOAD')
    return merge_spans(result)


def count_windows(spans, size, phase=0):
    return interval_bytes(((begin+phase)//size,(end-1+phase)//size+1) for begin,end in spans)


def intersection_bytes(left, right):
    # Both sets are disjoint and sorted after merging. Walk each at most once.
    a, b = merge_spans(left), merge_spans(right)
    i = j = total = 0
    while i < len(a) and j < len(b):
        total += max(0,min(a[i][1],b[j][1])-max(a[i][0],b[j][0]))
        if a[i][1] <= b[j][1]:
            i += 1
        else:
            j += 1
    return total


def named_code(text, names, *, roots=False):
    """Apply the exact-list or all-root-replicas lookup to one provider only."""
    index = defaultdict(list)
    for function in text.functions:
        key = profile_symbol(function.name) if roots else function.name
        index[key].append(function)
    names = tuple(names)
    found = [index.get(name, ()) for name in names]
    locations = [{row.address for row in group} for group in found]
    locations_with_aliases = Counter(row.address for row in text.functions)
    coordinates = [next(iter(rows)) for rows in locations if len(rows) == 1]
    functions = {row for group in found for row in group}
    spans = merge_spans((row.address,row.address+row.size) for row in functions)
    evidence = dict(entries=len(names), matched=sum(map(bool,found)),
                    missing=[name for name,group in zip(names,found) if not group],
                    ambiguous={name:sorted(rows) for name,rows in zip(names,locations) if len(rows)>1},
                    alias_or_icf_addresses=sorted({row.address for row in functions if locations_with_aliases[row.address]>1}),
                    zero_sized=sorted({row.name for row in functions if not row.size}))
    return spans, coordinates, evidence


def provider_metrics(text, startup, ranked=(), *, bp=False, page_size=4096, trace_observed=()):
    """Report one startup set and one linker ranking, with gaps and coverage in bytes."""
    require(page_size > 0 and 65536 % page_size == 0, 'invalid page size for 64 KiB phase model')
    working, _, work_names = named_code(text,startup)
    ordered, addresses, rank_names = named_code(text,ranked,roots=bp)
    known, _, _ = named_code(text,trace_observed)
    mapped = file_spans(text,working)
    phases = [count_windows(mapped,65536,p) for p in range(0,65536,page_size)] if text.thumb else [
        count_windows(mapped,65536)]
    all_functions = merge_spans((f.address,f.address+f.size) for f in text.functions)
    # Ignore alignment padding when checking front contiguity. Any unranked
    # function bytes stop the prefix, even when followed by more ranked items.
    prefix = []
    for begin, end in all_functions:
        for rank_begin, rank_end in ordered:
            if rank_begin <= begin < rank_end:
                prefix.append((begin,min(end,rank_end)))
                break
        if not prefix or prefix[-1][1] != end:
            break
    footprint = interval_bytes(working)
    rank_span = (ordered[0][0],ordered[-1][1]) if ordered else None
    ranked_work = intersection_bytes(ordered,working)
    range_functions = intersection_bytes(all_functions,[rank_span]) if rank_span else 0
    inside_rank = intersection_bytes(working,[rank_span]) if rank_span else 0
    return dict(workset=work_names, ranking=rank_names,
                name_existence_rate=rank_names['matched']/rank_names['entries'] if rank_names['entries'] else None,
                windows={str(page_size):count_windows(mapped,page_size),'65536':sum(phases)/len(phases),
                         '131072':count_windows(mapped,131072)},
                phase_64k=phases, block_128k_assumed_aligned=True,
                working_bytes=footprint, excluded_text_bytes=text.size-interval_bytes(known),
                address_span=working[-1][1]-working[0][0] if working else 0,
                sorted_address_range=rank_span, ranked_bytes=interval_bytes(ordered),
                startup_bytes_in_front=intersection_bytes(prefix,working),
                startup_byte_coverage=intersection_bytes(prefix,working)/footprint if footprint else None,
                incidental_bytes=interval_bytes(ordered)-ranked_work,
                non_working_function_bytes_in_sorted_span=range_functions-inside_rank,
                alignment_padding_in_sorted_span=(rank_span[1]-rank_span[0]-range_functions) if rank_span else 0,
                unranked_function_bytes_in_sorted_span=range_functions-interval_bytes(ordered),
                prefix_offset=rank_span[0]-text.address if rank_span else None,
                front_sorted_bytes=interval_bytes(prefix),
                kendall_tau=kendall_address_tau(addresses) if not bp else None,
                file_ranges=mapped)


def run_footprints(text, startup_runs, ranked=(), *, bp=False, prefix_entries=None, page_size=4096):
    """Keep each held-out startup and its union separate, including prefix scope."""
    runs = [tuple(names) for names in startup_runs]
    require(runs, 'no held-out startup runs')
    require(prefix_entries is None or prefix_entries > 0, 'starting prefix must contain positive entries')
    union = tuple(dict.fromkeys(name for run in runs for name in run))
    def summarize(names):
        return provider_metrics(text,names,ranked,bp=bp,page_size=page_size,trace_observed=union)
    result = dict(runs=[summarize(names) for names in runs],union=summarize(union))
    if prefix_entries is not None:
        starts = [names[:prefix_entries] for names in runs]
        result['prefix_entries'] = prefix_entries
        result['prefix_runs'] = [summarize(names) for names in starts]
        result['prefix_union'] = summarize(dict.fromkeys(name for run in starts for name in run))
    return result


QEMU_CPU_CANDIDATES = ('cortex-a15', 'max')


def rpi4_ffmpeg_cpu_mask(cpuinfo, configuration):
    """Derive FFmpeg's ARM32 mask from the archived RPi4 and target configure."""
    parts = re.findall(r'^CPU part[ \t]*:[ \t]*(0x[0-9a-f]+)[ \t]*$',cpuinfo,re.M)
    feature_rows = [set(row.split()) for row in re.findall(r'^Features[ \t]*:[ \t]*([^\n]+)',cpuinfo,re.M)]
    require(len(parts) == len(feature_rows) == 4 and set(parts) == {'0xd08'},
            'archive does not identify four Raspberry Pi 4 cores')
    features = feature_rows[0]
    require(all(row == features for row in feature_rows), 'RPi4 CPU feature rows differ')
    names = ('ARMV5TE','ARMV6','ARMV6T2','VFP','VFPV3','NEON')
    detected = {'ARMV5TE':'edsp','ARMV6':'tls','ARMV6T2':'thumbee',
                'VFP':'vfp','VFPV3':'vfpv3','NEON':'neon'}
    compile_flags = dict(re.findall(r'^#define HAVE_(\w+) ([01])$',configuration,re.M))
    flags = {}
    for name in names:
        variants = [compile_flags.get(name+'_'+kind) for kind in ('INLINE','EXTERNAL')]
        require(None not in variants, 'missing FFmpeg configuration for '+name)
        flags[name] = '1' in variants or detected[name] in features
    args = {name:1<<bit for bit,name in enumerate(names)}
    flags['SETEND'] = not (flags['VFPV3'] or flags['NEON']) and (flags['ARMV6'] or flags['ARMV6T2'])
    flags['VFP_VM'] = flags['VFP'] and not (flags['VFPV3'] or flags['NEON'])
    if flags['NEON'] or flags['VFPV3']:
        flags['ARMV6T2'] = True
    if flags['ARMV6T2']:
        flags['ARMV6'] = True
    args.update(SETEND=1<<16,VFP_VM=1<<7)
    return dict(mask=sum(args[name] for name,enabled in flags.items() if enabled),
                enabled=[name for name,enabled in flags.items() if enabled],features=sorted(features))


def eligible_qemu_cpu(expected, snapshots):
    return next((cpu for cpu in QEMU_CPU_CANDIDATES
                 if snapshots.get(cpu, {}).get('av_get_cpu_flags') == expected), None)


def qemu_startup_command(qemu, sysroot, ffmpeg, libraries, cpu_log, workload, *, cpu,
                         entry_log=None, profile_pattern=None, preload=None):
    """Use the same explicit CPU and one-thread limits for every estimate."""
    workload = list(map(str, workload))
    require(not any(arg == '-threads' or arg.startswith(('-threads:', '-threads=')) for arg in workload),
            'workload must not override the QEMU estimate thread setting')
    require(cpu in QEMU_CPU_CANDIDATES, 'QEMU CPU outside the registered candidates')
    command = [str(qemu), '-cpu', cpu, '-L', str(sysroot),
               '-E', 'LD_LIBRARY_PATH='+str(libraries),
               '-E', 'AFDO_M6_CPU_LOG='+str(cpu_log)]
    variables = [('AFDO_M6_ENTRY_LOG',entry_log),('LLVM_PROFILE_FILE',profile_pattern),('LD_PRELOAD',preload)]
    for key, value in variables:
        if value is not None:
            command.extend(['-E', key+'='+str(value)])
    return [*command,str(ffmpeg),'-threads','1',*workload]


def qemu_cpu_snapshot(path):
    """Require CPU feature evidence from the guest process which ran FFmpeg."""
    rows = Path(path).read_text().splitlines()
    keys = ('av_get_cpu_flags', 'HWCAP', 'HWCAP2')
    require(len(rows) == len(keys), 'incomplete QEMU CPU snapshot')
    values = {}
    for key, row in zip(keys, rows):
        name, _, value = row.partition('=')
        require(name == key and re.fullmatch(r'0x[0-9a-f]+',value), 'invalid QEMU CPU snapshot: '+key)
        values[key] = int(value,16)
    return values



def freeze_temporal_providers(raw_runs, collectors, read_binary_ids):
    """Bind profraw input to its producing DSO before choosing per-DSO order."""
    providers = {text.build_id:dso for dso,text in collectors.items()}
    require(len(providers) == len(collectors), 'duplicate temporal collector build ID')
    runs = []
    recorded = set()
    for raw_run in raw_runs:
        inputs = {dso:None for dso in collectors}
        ignored = []
        for path in map(Path,raw_run):
            source = path.resolve(strict=True)
            require(source not in recorded, 'temporal profile reused across runs')
            recorded.add(source)
            ids = tuple(read_binary_ids(source))
            if not any(build_id in providers for build_id in ids):
                require(ids, 'temporal profraw has no binary identity')
                ignored.append(dict(path=str(source),build_ids=ids,sha256=sha256(source)))
                continue
            require(len(ids) == 1, 'temporal profraw spans multiple providers')
            build_id, = ids
            dso = providers[build_id]
            require(inputs[dso] is None, 'duplicate temporal provider in one startup: '+dso)
            inputs[dso] = dict(path=str(source),build_id=build_id,sha256=sha256(source))
        require(all(inputs.values()), 'temporal provider missing from a startup')
        runs.append(dict(providers=inputs,other=ignored))
    require(runs, 'no temporal startup runs')
    return runs


def freeze_entry_providers(paths, collectors):
    """Preserve the actual provider and load bias of each observed entry."""
    results = []
    for path in paths:
        trace = entry_trace(path)
        results.append(dict(source_sha256=sha256(path), late=trace['late'],
                            load_bias={dso:trace['load_bias'].get(text.build_id) for dso,text in collectors.items()},
                            providers=symbolize(trace['records'],collectors)))
    require(results, 'no entry startup runs')
    return results
