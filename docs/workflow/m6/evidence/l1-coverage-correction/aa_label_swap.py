"""A/A null coverage check using independent within-block label exchanges."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from math import isclose, log, sqrt
from pathlib import Path
from random import Random
from statistics import NormalDist

from afdo_wf.stats import ibeta, percentile


PLATFORM = {"fault_around_bytes": 4096, "read_ahead_kb": 128}
NORMAL = NormalDist()
ALPHA = 0.05 / 6


def load_blocks(source):
    existing = json.loads((source / "aa-result.json").read_text())
    plans = json.loads((source / "aa-plan.json").read_text())["sessions"]
    receipts = json.loads((source / "aa-round-receipts.json").read_text())
    old = {(row["session"], row["position"], row["block"]): row for row in existing["blocks"]}
    by_round = {(row["session"], row["round_id"]): row for row in receipts}
    if len(receipts) != 64 or len(by_round) != 64 or len(old) != 32:
        raise ValueError("expected 64 unique timings and 32 unique blocks")
    groups = {}
    used = set()
    for session, rows in plans.items():
        for row in rows:
            position, block = row["position"], row["block"]
            key = (session, position, block)
            if key in used:
                raise ValueError(f"duplicate planned block: {key}")
            used.add(key)
            prefix = f"{position}.{block:02d}"
            pair = [by_round[session, prefix + suffix] for suffix in (".first", ".second")]
            for item in pair:
                if (item["exit_status"] or item["elapsed_ns"] <= 0
                        or not item["platform_baseline_matched"]
                        or any(item[k] != PLATFORM for k in ("platform_before", "platform_after"))):
                    raise ValueError(f"invalid timing receipt: {key}")
            placements = [item["base_placement"] for item in pair]
            if placements != row["physical_order"] or placements != old[key]["order"]:
                raise ValueError(f"receipt order mismatch: {key}")
            forward = placements[0] == position[0].upper()
            reference, candidate = pair if forward else pair[::-1]
            for name, item in (("reference", reference), ("candidate", candidate)):
                historical = old[key][name]
                if (item["elapsed_ns"] / 1e9 != historical["seconds"]
                        or historical["telemetry"]["classification"] != "clean"):
                    raise ValueError(f"receipt time or telemetry mismatch: {key}, {name}")
            log_ratio = log(candidate["elapsed_ns"] / reference["elapsed_ns"])
            groups.setdefault((session, position), []).append((1 if forward else -1, log_ratio))
    if (used != old.keys() or len(groups) != 4 or any(len(g) != 8 for g in groups.values())
            or any(sum(x for x, _ in g) != 0 for g in groups.values())):
        raise ValueError("unexpected A/A strata or order imbalance")
    for key, group in groups.items():
        historical = existing["groups"][str(key)]
        if any(x != a or not isclose(y, b, rel_tol=0, abs_tol=1e-14)
               for (x, y), (a, b) in zip(group, historical, strict=True)):
            raise ValueError(f"historical coefficient mismatch: {key}")
    return list(groups.values())


def fit(groups, inference=False):
    """Fit a stratum intercept and common within-block order coefficient."""
    k = len(groups)
    sum_x = sum_y = within_xx = within_xy = within_yy = inv_n = 0.0
    n_total = 0
    for group in groups:
        n = len(group)
        sx = sy = sxy = syy = 0.0
        for x, y in group:
            sx += x
            sy += y
            sxy += x * y
            if inference:
                syy += y * y
        sum_x += sx / n
        sum_y += sy / n
        within_xx += n - sx * sx / n
        within_xy += sxy - sx * sy / n
        if inference:
            within_yy += syy - sy * sy / n
            n_total += n
            inv_n += 1 / n
    if within_xx <= 0:
        return None
    slope = within_xy / within_xx
    mean_x = sum_x / k
    estimate = sum_y / k - slope * mean_x
    if not inference:
        return estimate
    df = n_total - k - 1
    variance = max(0.0, within_yy - slope * within_xy) / df
    se = sqrt(variance * (inv_n / (k * k) + mean_x * mean_x / within_xx))
    return estimate, se, df


def exchange(groups, rng):
    result = []
    for group in groups:
        replaced = []
        for x, y in group:
            sign = -1 if rng.getrandbits(1) else 1
            replaced.append((sign * x, sign * y))
        result.append(replaced)
    return result


def invert_increasing(function, probability, high=1.0):
    low = 0.0
    for _ in range(64):
        mid = (low + high) / 2
        if function(mid) < probability:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def t_critical(df):
    def cdf(value):
        return 1 - 0.5 * ibeta(df / 2, 0.5, df / (df + value * value))
    return invert_increasing(cdf, 1 - ALPHA / 2, 100.0)


def bca_interval(groups, rng, draws):
    estimate = fit(groups)
    if estimate is None:
        raise ValueError("nonidentifiable BCa null data")
    replicates = []
    singular = 0
    while len(replicates) < draws:
        sampled = [rng.choices(group, k=len(group)) for group in groups]
        value = fit(sampled)
        if value is None:
            singular += 1
        else:
            replicates.append(value)
    replicates.sort()
    under = sum(value < estimate for value in replicates)
    ties = sum(value == estimate for value in replicates)
    bias = NORMAL.inv_cdf((under + ties * 0.5 + 0.5) / (draws + 1))
    jackknife = []
    for i, group in enumerate(groups):
        for j in range(len(group)):
            reduced = list(groups)
            reduced[i] = group[:j] + group[j+1:]
            value = fit(reduced)
            if value is None:
                raise ValueError("nonidentifiable BCa leave-one-block-out fit")
            jackknife.append(value)
    center = sum(jackknife) / len(jackknife)
    influence = [center - value for value in jackknife]
    squares = sum(value**2 for value in influence)
    acceleration = sum(value**3 for value in influence) / (6 * squares**1.5) if squares else 0.0
    bounds = []
    for tail in (ALPHA / 2, 1 - ALPHA / 2):
        z = bias + NORMAL.inv_cdf(tail)
        denominator = 1 - acceleration * z
        if denominator <= 0:
            raise ValueError("nonmonotone BCa quantile")
        bounds.append(percentile(replicates, NORMAL.cdf(bias + z / denominator)))
    return bounds, singular


def summarize(exclusions, plan, singular=0):
    total = len(exclusions)
    failures = sum(exclusions)
    # Exact one-sided 95% Clopper–Pearson lower bound.
    lower = (invert_increasing(lambda p: ibeta(failures, total - failures + 1, p),
                               1 - plan["lower_bound_confidence"]) if failures else 0.0)
    return dict(cases=total, excludes_zero=failures, proportion=failures / total,
                exact_binomial_lower_bound=lower,
                passed=lower <= plan["maximum_one_sided_lower_bound"],
                exclusion_vector_sha256=sha256(bytes(exclusions)).hexdigest(),
                singular_inner_draws=singular)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("plan", type=Path)
    parser.add_argument("result", type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    groups = load_blocks(args.source)
    observed, se, df = fit(groups, True)
    critical = t_critical(df)
    t_swap = Random(plan["t_swap_seed"])
    t_outcomes = []
    for _ in range(plan["t_cases"]):
        estimate, error, _ = fit(exchange(groups, t_swap), True)
        t_outcomes.append(abs(estimate) > critical * error)
    t = summarize(t_outcomes, plan)
    print("t", json.dumps(t), flush=True)

    bca_swap = Random(plan["bca_swap_seed"])
    bca_inner = Random(plan["bca_inner_seed"])
    bca_outcomes = []
    singular = 0
    for _ in range(plan["bca_cases"]):
        (lo, hi), discarded = bca_interval(exchange(groups, bca_swap), bca_inner, plan["bca_inner_draws"])
        bca_outcomes.append(lo > 0 or hi < 0)
        singular += discarded
    bca = summarize(bca_outcomes, plan, singular)
    print("BCa", json.dumps(bca), flush=True)
    result = dict(plan=plan,
                  input_sha256={name: sha256((args.source / name).read_bytes()).hexdigest()
                                for name in ("aa-plan.json", "aa-result.json", "aa-round-receipts.json")},
                  plan_sha256=sha256(args.plan.read_bytes()).hexdigest(),
                  script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  strata=list(map(len, groups)), observed_log_effect=observed,
                  observed_t_log_interval=[observed-critical*se, observed+critical*se],
                  t=t, bca=bca, primary="t" if t["passed"] else "BCa" if bca["passed"] else None)
    args.result.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
