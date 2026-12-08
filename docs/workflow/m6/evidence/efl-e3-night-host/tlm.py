from hostlink import *
from config import load,E0,E1
from arms import bundle,audit_map,build_id
import shutil
with host():
    summ=load(evidence/'corrected.json')
    target=load(e2/'host/provider-targets.json');objs=published('linked-object-identities.json')
    cached={};report={};tree=ROOT/'bundles/TLM-ALL'
    sys.path.insert(0,str(next((E0/'materialized4/usr/lib').glob('python*/site-packages/mesonbuild')).parent))
    from mesonbuild.scripts.depfixer import fix_elf
    shutil.copytree(e2/'host/bundles/TLM-ALL',tree,symlinks=True,dirs_exist_ok=True)
    old=published('arm-gates-host.json');explicit={}
    for provider,t in target.items():
        explicit.update(inputs_hash(t));key=dirkey(provider);d=output/key;dest=tree/provider.removeprefix('/usr/')
        r=summ.get(provider,{});seq=(d/'TLM-ALL.txt').read_text().splitlines() if r else []
        frozen=e2/'host'/('TLM-ALL' if seq else 'DEF')/key
        tlm=frozen
        if r.get('changed_ranks'):
            comp,flags,objects,ld=link_recipe(t);tlm=output/'tlm'/key;tlm.mkdir(parents=True,exist_ok=True)
            base='/var/tmp/tlm/'+key
            args=[*flags,'-o',base+'/linked.elf',*objects,*ld,'-Wl,--symbol-ordering-file=/mnt/TLM-ALL.txt','-Wl,-Map,'+base+'/link.map']
            (tlm/'args.rsp').write_text(''.join('"'+x.replace('\\','\\\\').replace('"','\\"')+'"\n' for x in args))
            compile_or_link(d,comp,['@'+base+'/args.rsp'],tlm)
            def install(raw,destination):
                shutil.copyfile(raw,destination)
                rp=re.search(r'\((?:RUNPATH|RPATH)\).*?\[([^\]]*)\]',subprocess.check_output(['readelf','-dW',raw],text=True))
                if rp:fix_elf(str(destination),set(x.encode() for x in rp[1].split(':')),b'',False)
            ctl=output/'tmp/control.elf';install(frozen/'linked.elf',ctl);assert sha(ctl)==old['TLM-ALL']['providers'][provider]['sha256']
            install(tlm/'linked.elf',dest)
        matches={}
        for arm,m in [('DEF',e2/'host/DEF'/key),('OF-ALL',e2/'host'/('OF-ALL' if old['OF-ALL']['providers'][provider]['listed'] else 'DEF')/key),('TLM-ALL',tlm),('BPM-ALL',d if r else e2/'host/DEF'/key)]:
            obj=linked_objects(m/'link.map',cached)
            assert obj==objs[provider],(arm,provider)
            matches[arm]=sha(m/'link.map')
        report[provider]=dict(**audit_map(dest,tlm/'link.map',seq),file_bytes=dest.stat().st_size,build_id=build_id(dest),sha256=sha(dest),matched_et_rel=len(objs[provider]),maps=matches)
    assert explicit==load(e2/'host/reference-objects.json')
    total=sum(r['coverage_bytes'] for r in report.values())
    assert total>=1019817,total
    bundle('TLM-ALL',tree,report)
    write(evidence/'arm-check.json',dict(members=report,tlm_bytes=total,bpm_bytes=sum(r['covered_function_bytes'] for r in summ.values()),et_rel_diff=0,explicit=len(explicit)))
