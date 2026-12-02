"""Pre-register complete Williams cycles and the L3 analysis after the coverage gate."""
from argparse import ArgumentParser
from math import isfinite
from pathlib import Path
from random import Random

from afdo_wf.common import json_load, require, save, sha256
from afdo_wf.layout_inference import launch_power
from analyze import load_reference


def seal(evidence, analysis, output, seed):
    require(not output.exists(), 'L3 parameter seal already exists')
    coverage = json_load(analysis)['coverage']['counts']
    require(coverage['cases'] == 10000 and coverage['passed'] and
            coverage['exact_binomial_lower_bound'] <= 0.008333,
            'joint-model coverage failed; retain the registered paired method')
    l1 = evidence/'l1-coverage-correction/l2-parameters.json'
    original = json_load(l1)
    require(sha256(l1) == 'e6980fd5b6216da6ea8ef2980a262c3ccf1b8cc95a1c2aaa01e12cd44d1d160b',
            'L1 seal differs')
    aa = evidence/'l1-platform-baseline/aa-result.json'
    sigma = json_load(aa)['residual_log_sd']
    require(isfinite(sigma) and sigma > 0, 'unavailable A/A pair variance')
    williams = load_reference(l1.with_name('seal_williams.py'))
    rng = Random(seed)
    selected = {}
    for family in ('A', 'P', 'P1'):
        previous = original['williams']['families'][family]
        arms = sorted(previous['arm_by_number'] + ([family+'-FT'] if family != 'P1' else []))
        rng.shuffle(arms)
        cycle = williams.williams(len(arms))
        williams.validate(cycle, len(arms))
        stride = len(cycle)*len(williams.STRATA)
        options = [dict(n=n, **launch_power(n, len(arms), sigma)) for n in range(stride, 71, stride)
                   if n >= previous['n']]
        require(bool(options), 'no eligible complete-cycle design within 70 blocks')
        candidates = [row for row in options if min(row['superiority'], row['equivalence']) >= 0.8]
        require(bool(candidates), 'L3 launch power is insufficient under the 70-block cap')
        choice = candidates[0]
        groups = []
        for session, placement in williams.STRATA:
            allocation = list(cycle)*(choice['n']//stride)
            rng.shuffle(allocation)
            williams.validate(allocation, len(arms))
            groups.append(dict(session=session, installation_assignment=placement,
                               sequence_numbers=allocation,
                               sequences=[[arms[number] for number in row] for row in allocation]))
        selected[family] = dict(n=choice['n'], original_n=previous['n'], arm_by_number=arms,
                                cycle=len(cycle), power_choices=options, strata=groups)
    plan = dict(primary_interval='t', confidence_level='1 - 0.05/6',
                primary_model='ln(t) ~ arm + within-block categorical position + block fixed effects',
                sensitivity_model='registered per-pair stratified position-adjusted model',
                bca='coverage check failed (59/1000); note only, never used to decide',
                epsilon_launch=original['epsilon_launch'], pressure=original['pressure'],
                platform=original['platform'],
                collection=dict(startup_runs=10, A_F='A-DEF', P_F='P-DEF',
                                F_diagnostic_runs_per_selected_arm=3,
                                F_analysis='native target-code pages; mechanism evidence only',
                                page_model='failed as predictor; not used', research_byte_gate='not calculated'),
                steady=dict(comparisons={'C4':['A-OF','A-DEF'],'C5':['P-TL','P-DEF']},
                            epsilon_noninferiority=0.01, power=0.8, planning='M1 pretrial rule before formal steady rounds',
                            confidence_level='1 - 0.05/6',
                            rule='upper relative-time limit below +1%; startup faster also required',
                            order_seeds={'C4':rng.getrandbits(64),'C5':rng.getrandbits(64)},
                            bootstrap_seeds={'C4':rng.getrandbits(64),'C5':rng.getrandbits(64)}),
                conditional_P=dict(required=['M2b RPi4 S5 accepted and sealed', 'source and spec agree under §6.2',
                                             'target-unit out-of-date profile warnings equal zero'],
                                   otherwise='skip P; C5 and C6 not run; A and P1 continue'),
                power=dict(log_pair_residual_sd=sigma, max_blocks=70, minimum_probability=0.8,
                           superiority_truth=-0.05, equivalence_truth=0.0,
                           quadrature='2400 midpoint terms over joint-model residual chi-square'),
                williams=dict(seed=seed, arm_numbering='zero-based', families=selected),
                evidence_sha256=dict(l1=sha256(l1), aa_power_inputs=sha256(aa), coverage_analysis=sha256(analysis),
                                     design=sha256(evidence.parent/'00_design_v0.2.2.md'),
                                     williams_reference=sha256(l1.with_name('seal_williams.py')),
                                     analysis_script=sha256(analysis.with_name('analyze.py')),
                                     sealing_script=sha256(Path(__file__))))
    save(output, plan)
    print(sha256(output))
    print({name:(item['n'],item['power_choices']) for name,item in selected.items()})


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('analysis', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--seed', type=int, required=True)
    args = parser.parse_args()
    seal(args.evidence, args.analysis, args.output, args.seed)
