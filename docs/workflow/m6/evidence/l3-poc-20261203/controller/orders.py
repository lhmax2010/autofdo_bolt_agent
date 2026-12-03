"""OF-C from first-entry sequences and OFH from compiler profile thresholds."""
from collections import defaultdict
import re

from afdo_wf import launch_layout
from chromium_cluster import Clustering


def chromium_order(process_entries):
    # One provider list per captured process and run; callers supply the identity.
    runs = [list(dict.fromkeys(seq)) for seq in process_entries]
    if not runs or not any(runs):
        raise ValueError("no captured first entry sequences")
    return Clustering.ClusteredSymbolLists(runs, size_map=None)


def dso_process_entries(runs, dso):
    return [[alias for provider in row["providers"][dso] for alias in provider["aliases"]] for row in runs]


def profile_threshold(text):
    cutoffs = {}
    for count, percentile in re.findall(r"with count >= (\d+) account for (\d+(?:\.\d+)?)% of the total counts", text):
        cutoffs[percentile] = int(count)
    hot, cold = cutoffs["99"], cutoffs["99.9999"]
    # Match ProfileSummaryInfo::computeThresholds at the equal, zero edge case.
    return hot + int(hot == cold == 0)


def sample_entry(node):
    """LLVM FunctionSamples getHeadSamplesEstimate for context-insensitive samples."""
    body = min(node.get("body", []), key=location, default=None)
    calls = min(node.get("callsites", []), key=location, default=None)
    if body and (not calls or location(body) < location(calls)):
        count = body["samples"]
    else:
        count = sum(sample_entry(child) for child in calls["samples"]) if calls else 0
    return count or int(node["total"] > 0)


def location(row):
    return row["line"], row.get("discriminator", 0)


def profile_counts(nodes):
    counts = {}
    for node in nodes:
        name = node["name"]
        if name in counts:
            raise ValueError(f"ambiguous function counts for {name}")
        counts[name] = sample_entry(node)
    return counts


def drop_hot(order, symbols, counts, hot):
    exact = defaultdict(set)
    canonical = defaultdict(list)
    for symbol in symbols:
        exact[symbol.name].add((symbol.address, symbol.address + symbol.size))
    for name in counts:
        canonical[launch_layout.profile_symbol(name)].append(name)

    kept, removed, ambiguous, intervals = [], [], [], set()
    for name in order:
        matches = [name] if name in counts else canonical[launch_layout.profile_symbol(name)]
        if len(matches) > 1:
            ambiguous.append(name)
        count = counts[matches[0]] if len(matches) == 1 else None
        if count is not None and count > hot:
            removed.append({"symbol": name, "profile_symbol": matches[0], "count": count,
                            "elf_ranges": sorted(exact[name])})
            intervals.update(exact[name])
        else:
            kept.append(name)

    size, end = 0, 0
    for start, stop in sorted(intervals):
        size += max(0, stop - max(end, start))
        end = max(end, stop)
    return kept, dict(removed=removed, removed_names=len(removed), removed_elf_bytes=size,
                      removed_unmatched_elf=sum(not row["elf_ranges"] for row in removed),
                      ambiguous_profile_names=ambiguous, input_names=len(order),
                      output_names=len(kept), threshold=hot)
