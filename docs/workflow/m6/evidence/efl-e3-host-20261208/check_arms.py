"""Audit the four actual linker maps using E2's frozen extracted-member identities."""
from relink import *
from config import load
from collections import Counter

with host():
    frozen=published('linked-object-identities.json')
    recorded=published('arm-gates-host.json')
    rows=load(evidence/'providers.json')
    assert set(frozen)==set(rows)
    summary={}
    cache={}
    for arm in ('DEF','OF-ALL','TLM-ALL','BPM-ALL'):
        matched=0
        for provider,expected in frozen.items():
            key=dirkey(provider)
            if arm=='BPM-ALL':
                folder=output/key if 'profile_sha256' in rows[provider] else e2/'host/DEF'/key
                expected_map=rows[provider]['map_sha256']
            else:
                row=recorded[arm]['providers'][provider]
                folder=e2/'host'/(arm if row['listed'] else 'DEF')/key
                expected_map=row['map_sha256']
            mapfile=folder/'link.map'
            if sha(mapfile)!=expected_map or linked_objects(mapfile,cache)!=expected:
                raise ValueError('ET_REL / sealed Map identity '+arm+' '+provider)
            matched+=len(expected)
        summary[arm]=dict(maps=len(frozen),matched_provider_members=matched,differences=0)
    write(evidence/'arm-identities.json',dict(arms=summary,distinct_link_input_labels=len(cache)))
