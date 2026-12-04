"""Build LLVM temporal text profiles from preserved C_A process sequences."""
from collections import defaultdict
import re

def normalized(name):
    return re.sub(r'\.__uniq\.\d+(?=\.|$)', '', name)

def sequences(rows, release_names, provider):
    choices = defaultdict(set)
    for name in release_names:
        choices[normalized(name)].add(name)
    runs, missing = {}, defaultdict(int)
    for row in rows:
        if row['provider'] != provider:
            continue
        sequence = runs.setdefault((row['run'], row['process_ref']), {})
        address = (row['return_pc_elf_relative'] & ~1) - 1
        if address != row['callsite_elf_vaddr']:
            raise ValueError('Thumb call-site formula differs from frozen trace')
        original = row['symbol']
        if row['binding'] != 'EXACT' or not original:
            missing[row['binding']] += 1
            continue
        candidates = {original} if original in release_names else choices[normalized(original)]
        if len(candidates) != 1:
            missing[original] += 1
            continue
        (name,) = candidates
        sequence[name] = None
    if not runs or any(not values for values in runs.values()):
        raise ValueError('missing or empty provider sequence')
    return [list(row) for row in runs.values()], dict(sorted(missing.items()))

def proftext(traces):
    if not traces or any(not run for run in traces):
        raise ValueError('empty temporal sequence')
    names = sorted({name for trace in traces for name in trace})
    if any(not re.fullmatch(r'[A-Za-z0-9_.$@-]+', name) for name in names):
        raise ValueError('name cannot be encoded in LLVM temporal text')
    lines = [':ir', ':temporal_prof_traces', str(len(traces)), str(len(traces))]
    for trace in traces:
        lines.extend(['1', ', '.join(trace)])
    for name in names:
        # The record interns the symbol for LLVM's temporal-name hash table.
        # Counter zero is a placeholder. No measured PGO counts are synthesized.
        lines.extend(['', name, '0', '1', '0'])
    return '\n'.join(lines) + '\n'
