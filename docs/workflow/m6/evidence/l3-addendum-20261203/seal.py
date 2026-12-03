"""Seal A2 and P additive Williams schedules against the accepted L3 inputs."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys

from afdo_wf.common import json_load, require, save, sha256
from afdo_wf.layout_inference import launch_power

evidence = Path(sys.argv[1])
output = Path(sys.argv[2])
reference = evidence / "l1-coverage-correction/seal_williams.py"
spec = spec_from_file_location("williams_reference", reference)
williams = module_from_spec(spec)
spec.loader.exec_module(williams)
prior = evidence / "l2-sensitivity-20261202/l3-parameters.json"
accepted = json_load(prior)
require(sha256(prior) == "5f0bda3fd6e3d901513778d530b616da2a0cda140047ea2f99a6fab4e7f09015",
        "prior L3 seal differs")
sigma = accepted["power"]["log_pair_residual_sd"]
seed = 2026120301
rng = Random(seed)
arms = {
    "A2": ["A-DEF", "A-OF", "A-OF-C", "A-OFH"],
    "P": ["P-DEF", "P-NOCG", "P-OF", "P-OF-C", "P-OFH", "P-TL", "P-TL-NOCG", "P-BP", "P-FT"],
}
caps = {"A2": 70, "P": 72}
families = {}
for family, names in arms.items():
    rng.shuffle(names)
    cycle = williams.williams(len(names))
    stride = len(cycle) * len(williams.STRATA)
    choices = [dict(n=n, **launch_power(n, len(names), sigma)) for n in range(stride, caps[family]+1, stride)]
    chosen = next(row["n"] for row in choices if min(row["superiority"], row["equivalence"]) >= .8)
    strata = []
    for session, placement in williams.STRATA:
        rows = cycle * (chosen // stride)
        rng.shuffle(rows)
        williams.validate(rows, len(names))
        strata.append(dict(session=session, installation_assignment=placement,
                           sequence_numbers=rows, sequences=[[names[i] for i in row] for row in rows]))
    families[family] = dict(n=chosen, cycle=len(cycle), max_blocks=caps[family],
                            arm_by_number=names, power_choices=choices, strata=strata)
steady = {}
for comparison in ("C5", "P-OF", "P-OF-C", "P-OFH", "A-OF", "A-OF-C", "A-OFH"):
    steady[comparison] = dict(order_seed=rng.getrandbits(64), bootstrap_seed=rng.getrandbits(64))
steady["C5"] = dict(order_seed=accepted["steady"]["order_seeds"]["C5"],
                    bootstrap_seed=accepted["steady"]["bootstrap_seeds"]["C5"])
require(not output.exists(), "addendum parameters already exist")
save(output, dict(prior_sha256=sha256(prior), seed=seed, residual_log_sd=sigma,
                  alpha=.05/6, confidence=1-.05/6, epsilon_launch=.03, epsilon_steady=.01,
                  model=accepted["primary_model"], platform=accepted["platform"], pressure=accepted["pressure"],
                  williams=dict(families=families), steady=steady,
                  cap_note="PM 2026-12-03: P only, 72 blocks are required for four complete 18-sequence cycles",
                  chromium=dict(commit="37a4eaa13593ee0aa0228e8bc0a6113de6aac9bb",
                                source="tools/cygprofile/cluster.py",
                                blob="2103d387329214fc1e42548bff477bc8283abb07")))
print({family: row["n"] for family, row in families.items()}, sha256(output))
