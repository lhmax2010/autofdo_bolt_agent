"""Verify the coverage decision, then generate the four locked Williams schedules."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from secrets import randbits


ARMS = {
    "U": ["DEF", "OF", "TL", "TF", "BP", "SO", "FT"],
    "A": ["DEF", "NOCG", "OF", "OF-X", "TL", "TL-NOCG", "BP"],
    "P": ["DEF", "NOCG", "OF", "TL", "TL-NOCG", "BP"],
    "P1": ["DEF", "BP", "TL"],
}
N = {"U": 56, "A": 56, "P": 24, "P1": 24}
STRATA = [("one", "ab"), ("one", "ba"), ("two", "ab"), ("two", "ba")]


def williams(size):
    first = [0]
    for i in range(1, size):
        first.append((i + 1) // 2 if i % 2 else size - i // 2)
    rows = [[(value + i) % size for value in first] for i in range(size)]
    return rows + [row[::-1] for row in rows] if size % 2 else rows


def validate(rows, size):
    every_arm = set(range(size))
    if any(set(row) != every_arm or len(row) != size for row in rows):
        raise ValueError("incomplete arm permutation")
    positions = [Counter(row[i] for row in rows) for i in range(size)]
    expected = {arm: len(rows) // size for arm in every_arm}
    if any(column != expected for column in positions):
        raise ValueError("unbalanced ordinal positions")
    precedences = Counter((a, b) for row in rows for a, b in zip(row, row[1:]))
    if any(precedences.get((a, b)) != len(rows) // size for a in every_arm
           for b in every_arm if a != b):
        raise ValueError("unbalanced first-order carryover")


def build(seed):
    rng = Random(seed)
    families = {}
    for family, names in ARMS.items():
        arms = [f"{family}-{arm}" for arm in names]
        order = williams(len(arms))
        validate(order, len(arms))
        rng.shuffle(arms)
        groups = []
        for session, assignment in STRATA:
            allocation = list(order)
            rng.shuffle(allocation)
            validate(allocation, len(arms))
            groups.append(dict(session=session, installation_assignment=assignment,
                               sequence_numbers=allocation,
                               sequences=[[arms[arm] for arm in row] for row in allocation]))
        if sum(len(layer["sequences"]) for layer in groups) != N[family]:
            raise ValueError(f"unexpected total N for {family}")
        families[family] = dict(n=N[family], cycle=len(order), arm_by_number=arms, strata=groups)
    return families


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("design_dir", type=Path)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    design = args.design_dir
    parent = design / "evidence" / "l1-platform-baseline"
    work = design / "evidence" / "l1-coverage-correction"
    result = json.loads((work / "result.json").read_text())
    if result["primary"] not in ("t", "BCa") or not result[result["primary"].lower()]["passed"]:
        raise ValueError("coverage gate failed")
    design_file = design / "00_design_v0.2.2.md"
    if digest(design_file) != "ad4cc81c5dfbbbe184135f6277251388bcb3b59c442c662b0d7934dc3505ab30":
        raise ValueError("unexpected baseline design")
    for filename, expected in result["input_sha256"].items():
        if digest(parent / filename) != expected:
            raise ValueError(f"A/A input SHA mismatch: {filename}")
    if not all(result[key] == digest(work / filename) for key, filename in
               (("plan_sha256", "plan.json"), ("script_sha256", "aa_label_swap.py"))):
        raise ValueError("coverage calculation provenance mismatch")
    seed = args.seed if args.seed is not None else randbits(64)
    packages = {
        "primary_interval": result["primary"],
        "confidence_level": "1 - 0.05/6",
        "epsilon_launch": 0.03,
        "pressure": {"selected_mib": None, "primary": "cold private target DSOs; ToS 720p; one frame",
                     "warm_non_targets_and_input": True, "report_same_cgroup_restart": False,
                     "limits_mib_tested": [256, 128, 96, 64, 48, 32],
                     "single_launch_memory_pressure_jitter": "outside this milestone"},
        "collection": {"k": 10, "working_set": "F first-fault target-DSO code pages",
                       "u_ft_enabled": True, "u_of": "C_E", "a_of_x": "C_E", "t": "C_U"},
        "research_gates_per_dso": {"min_startup_byte_coverage": 0.70,
                                  "max_incidental_bytes_over_working_set_bytes": 1.0,
                                  "action": "measure the arm, flag the failed gate"},
        "platform": {"fault_around_bytes": 4096, "read_ahead_kb": 128,
                     "timing_mismatch": "invalidate round", "mechanism_read_ahead_kb": 0},
        "williams": {"seed": seed, "arm_numbering": "zero-based", "families": build(seed)},
        "evidence_sha256": {
            path.relative_to(design).as_posix(): digest(path)
            for path in (design_file, work / "result.json", work / "plan.json", work / "aa_label_swap.py",
                         Path(__file__), parent / "pressure-result.json", parent / "ffmpeg-f.json",
                         parent / "entry-summary.json", parent / "platform.json")
        },
    }
    output = work / "l2-parameters.json"
    with output.open("x") as file:
        file.write(json.dumps(packages, indent=2) + "\n")
    (work / "l2-parameters.sha256").write_text(f"{digest(output)}  {output.name}\n")
    print(seed, digest(output))


if __name__ == "__main__":
    main()
