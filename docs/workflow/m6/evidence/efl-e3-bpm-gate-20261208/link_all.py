from hostlink import *
from config import load,disk
with host():
    expected=published('lists.json')
    for provider,target in load(e2/'host/provider-targets.json').items():
        row=expected['providers'][provider]
        if 'profile_sha256' not in row:continue
        disk();key=dirkey(provider);source=e2/'host/lists'/key;dest=output/key
        write(ROOT/'progress.json',dict(stage='BPM-ALL relink',provider=provider,at=now()))
        assert sha(source/'temporal.profdata')==row['profile_sha256']
        relink(key,target,source,dest,True)
    write(evidence/'links-complete.json',dict(at=now()))
