from relink import ROOT, output, host, compile_or_link, sha, write, evidence, e2
from config import load
import subprocess

with host():
    folder=output/'steady'
    folder.mkdir(exist_ok=True)
    args=load(e2/'host/steady-build.json')['argv'][1:]
    args[args.index('/mnt/steady.c')]='/mnt/steady_pmu.c'
    args[-1]='/var/tmp/steady/steady_pmu'
    args.insert(0,'-fuse-ld=lld')
    args.insert(0,'-fintegrated-as')
    compile_or_link(ROOT/'code','clang',args,folder)
    elf=folder/'steady_pmu'
    header=subprocess.check_output(['readelf','-hW',elf],text=True)
    assert 'ARM' in header and 'ELF32' in header
    write(evidence/'steady-build.json',dict(source_sha256=sha(ROOT/'code/steady_pmu.c'),elf_sha256=sha(elf),elf_header=header,argv=args))
