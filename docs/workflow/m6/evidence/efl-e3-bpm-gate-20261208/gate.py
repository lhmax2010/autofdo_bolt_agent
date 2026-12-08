from hostlink import *
from config import load
from map_proof import audit
with host():
    expected=published('lists.json');objs=published('linked-object-identities.json')
    original=published('arm-gates-host.json'); targets=load(e2/'host/provider-targets.json');rows={};cache={};inputs={}
    for provider,target in targets.items():
        key=dirkey(provider);src=e2/'host/lists'/key;ref=e2/'host/DEF'/key
        row=expected['providers'][provider];bpm=output/key if 'profile_sha256' in row else ref
        detail={'covered_function_bytes':0}
        if 'profile_sha256' in row:
            names=src/'TLM-ALL.txt'
            assert sha(names)==row['arms']['TLM-ALL']['sha256'] and sha(src/'temporal.profdata')==row['profile_sha256']
            try:detail=audit(bpm/'linked.elf',bpm/'link.map',names.read_text().splitlines(),(bpm/'link.log').read_text())
            except ValueError as err:detail={'audit_problem':str(err)}
            detail['profile_sha256']=sha(src/'temporal.profdata')
        matched={}
        for arm in ('DEF','OF-ALL','TLM-ALL','BPM-ALL'):
            if arm=='BPM-ALL':folder=bpm
            else:
                g=original[arm]['providers'][provider]
                folder=(e2/'host'/arm/key) if g['listed'] else ref
                assert sha(folder/'link.map')==g['map_sha256']
            actual=linked_objects(folder/'link.map',cache)
            matched[arm]=dict(differences=sum(actual.get(o)!=objs[provider].get(o) for o in actual.keys()|objs[provider].keys()),members=len(actual))
        inputs.update(inputs_hash(target))
        rows[provider]=dict(**detail,et_rel=matched,elf_sha256=sha(bpm/'linked.elf'),map_sha256=sha(bpm/'link.map'),of_all_bytes=row['arms']['OF-ALL']['bytes'])
    write(evidence/'providers.json',rows)
    assert set(rows)==set(expected['providers']) and inputs==load(e2/'host/reference-objects.json')
    assert not any('audit_problem' in r for r in rows.values()),[(k,r['audit_problem']) for k,r in rows.items() if 'audit_problem' in r]
    coverage=sum(r['covered_function_bytes'] for r in rows.values());diffs={a:sum(r['et_rel'][a]['differences'] for r in rows.values()) for a in original if a!='OF-1'}
    diffs['BPM-ALL']=sum(r['et_rel']['BPM-ALL']['differences'] for r in rows.values())
    write(evidence/'gate.json',dict(coverage_bytes=coverage,of_all=expected['totals']['OF-ALL'],required=1019817,et_rel_diff=diffs,passed=coverage>=1019817 and not any(diffs.values()),providers=len(rows),relinks=sum('profile_sha256' in r for r in rows.values()),explicit_inputs=len(inputs),mapped_members=sum(len(o) for o in objs.values()),at=now()))
