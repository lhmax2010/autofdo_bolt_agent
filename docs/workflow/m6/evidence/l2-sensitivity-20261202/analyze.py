"""Recheck sealed U-family timings and A/A receipts using the joint model."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
from math import exp, expm1, log
from pathlib import Path
from random import Random
from statistics import mean

from afdo_wf.common import json_load, require, save, sha256
from afdo_wf.layout_inference import JointFit, position_diagnostics
from afdo_wf.stats import verdict


def load_reference(path):
    spec = spec_from_file_location(path.stem, path)
    result = module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def coverage(evidence):
    prior = evidence/'l1-coverage-correction'
    previous = json_load(prior/'result.json')
    source = evidence/'l1-platform-baseline'
    for name, digest in previous['input_sha256'].items():
        require(sha256(source/name) == digest, 'A/A input SHA differs: '+name)
    reference = prior/'aa_label_swap.py'
    require(sha256(reference) == previous['script_sha256'], 'A/A validation code SHA differs')
    aa = load_reference(reference)
    groups = aa.load_blocks(source)
    plan = previous['plan']
    rng = Random(plan['t_swap_seed'])
    exclusions = []
    observed = fit_aa(groups)
    for _ in range(plan['t_cases']):
        lo, hi = fit_aa(aa.exchange(groups, rng))['log_ci']
        exclusions.append(lo > 0 or hi < 0)
    return dict(method='arm + categorical position + fixed block; independent within-block label exchange',
                counts=aa.summarize(exclusions, plan), observed=observed,
                strata=list(map(len, groups)), seed=plan['t_swap_seed'],
                input_sha256=previous['input_sha256'], aa_validator_sha256=sha256(reference))


def fit_aa(groups):
    # Only within-block differences are needed. A block constant cancels exactly.
    blocks = [[('REF', 0 if x == 1 else 1, 1.0),
               ('CAND', 1 if x == 1 else 0, exp(y))]
              for values in groups for x, y in values]
    return JointFit(blocks).contrast({'CAND': 1, 'REF': -1})


def analyze(evidence, runtime):
    l2 = evidence/'l2-20261202'
    index = json_load(l2/'raw-index.json')
    records = {r['path']:r['sha256'] for r in index['files']}
    sealed = evidence/'l1-coverage-correction/l2-parameters.json'
    require(sha256(sealed) == 'e6980fd5b6216da6ea8ef2980a262c3ccf1b8cc95a1c2aaa01e12cd44d1d160b',
            'L2 parameter seal changed')
    plan = json_load(sealed)['williams']['families']['U']
    allocation = [(r['session'],r['installation_assignment'],row)
                  for r in plan['strata'] for row in r['sequences']]
    blocks = []
    for idx,(session, placement, order) in enumerate(allocation, 1):
        name = f'measure/block-{idx:03d}/result.json'
        require(sha256(runtime/name) == records[name], 'L2 block SHA differs: '+name)
        block = json_load(runtime/name)
        require((block['block'], block['session'], block['stratum'], block['order']) ==
                (idx, session, placement, order), 'L2 Williams plan differs')
        blocks.append(block)
    original = json_load(l2/'timing-analysis.json')
    primary = [
        ('C1 premise', 'U-OF', 'U-DEF'), ('C1 sampling', 'U-SO', 'U-DEF'),
        ('C2', 'U-OF', 'U-TL'), ('C3', 'U-TL', 'U-BP'),
    ]
    descriptive = [(a['candidate']+' / '+a['reference'], a['candidate'], a['reference'])
                   for a in original['descriptive']]
    rows = {}
    for scenario, against_default in original['all_arms_against_def'].items():
        outcomes = []
        for block in blocks:
            runs = {r['arm']:r for r in block['rounds'] if r['scenario'] == scenario}
            require(sorted(runs, key=lambda name:runs[name]['order_index']) == block['order'],
                    'L2 round order differs')
            require(all(r['fault_around_bytes'] == 4096 and r['read_ahead_kb'] == 128
                        for r in runs.values()), 'L2 platform baseline differs')
            outcomes.append(((block['session'],block['stratum']), runs))
        joint = JointFit([[(name,row['order_index'],row['elapsed_ns']/1e9) for name,row in ran.items()]
                         for _,ran in outcomes])
        weights = [(label, {a:1,b:-1}) for label,a,b in [*primary, *descriptive]] if scenario == 'tos1' else []
        if scenario == 'tos1':
            weights.insert(1, ('C1 linear', {'U-DEF':0.2,'U-OF':0.8,'U-SO':-1}))
        weights += [(v['candidate']+' / U-DEF', {v['candidate']:1,'U-DEF':-1}) for v in against_default]
        contrasts = {}
        for label, contrast in weights:
            differences = []
            for key, ran in outcomes:
                pos = round(sum(w*ran[name]['order_index'] for name,w in contrast.items()), 6)
                response = sum(w*log(ran[name]['elapsed_ns']/1e9) for name,w in contrast.items())
                differences.append((key,pos,response))
            paired = position_diagnostics(differences)
            fitted = joint.contrast(contrast)
            if label != 'C1 linear':
                fitted['relative'] = expm1(fitted['estimate'])
                fitted['relative_ci'] = list(map(expm1, fitted['log_ci']))
            contrasts[label] = dict(weights=contrast, paired=paired, joint=fitted)
        rows[scenario] = dict(positions=joint.positions, contrasts=contrasts)
    return dict(blocks=len(blocks), timing_rounds=sum(len(b['rounds']) for b in blocks),
                confidence=1-0.05/6, l2_parameter_sha256=sha256(sealed),
                input_index_sha256=sha256(l2/'raw-index.json'), scenarios=rows)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = dict(coverage=coverage(args.evidence), u_family=analyze(args.evidence,args.runtime))
    save(args.output, result)
    print(result['coverage']['counts'])
