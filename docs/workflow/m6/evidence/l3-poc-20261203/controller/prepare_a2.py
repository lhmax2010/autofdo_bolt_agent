"""Reuse frozen A inputs for the two new A2 orderfile links."""
from pathlib import Path
import shutil
import sys

from afdo_wf import host_build, launch_layout, layout_relink
from afdo_wf.common import json_load, require, save, sha256
from layouts_l3 import execute, inspections
from orders import chromium_order, drop_hot, dso_process_entries, profile_counts, profile_threshold

workspace, run, prior, formats = map(Path, sys.argv[1:])
job = json_load(run/'job.json')
sealed = Path(job['parameters']['path'])
require(sha256(sealed) == job['parameters']['sha256'], 'A2 seal changed')
require(sha256(job['afdo']['path']) == job['afdo']['sha256'], 'A compile profile differs')
raw = json_load(prior/'sources/entry-providers.json')
pull = json_load(prior/'collect-l3-verified-pull.json')['members']
require(len(raw) == 10, 'A2 requires ten C_A entry processes')
for i, row in enumerate(raw, 1):
    name = f'C_A-{i:02}.entry'
    require(sha256(prior/'collect-l3'/name) == row['source_sha256'] == pull[name],
            'C_A entry capture or provider record differs')

previous = json_load(prior/'a-run/layouts/manifest.json')
entries = {arm: previous[arm] for arm in ('A-DEF', 'A-OF')}
for dsos in entries.values():
    for row in dsos.values():
        require(sha256(row['runtime']) == row['sha256'], 'accepted A arm runtime changed')
stage = run/'attempt/A_DEF'
identities = json_load(stage/'elf-manifest.json')
afs = inspections(identities)
counts = profile_counts(json_load(formats/'a-profile.json'))
threshold = profile_threshold((formats/'a-profile-show.txt').read_text())
out = run/'layouts'
out.mkdir()
orders = {}
receipt = dict(threshold=threshold, counts='LLVM context-insensitive entry sample estimates',
               cutoffs=[990000,999999], profile_sha256=job['afdo']['sha256'],
               C_A_captures=[row['source_sha256'] for row in raw], dsos={})
for dso in afs:
    old = prior/'a-run/layouts/A'/dso/'OF.order'
    original = old.read_text().splitlines()
    ofc = chromium_order(dso_process_entries(raw, dso))
    ofh, stats = drop_hot(original, afs[dso].functions, counts, threshold)
    require(ofc and ofh, 'A2 orderfile empty')
    location = out/dso
    location.mkdir()
    orders[dso] = {}
    for mode, rows in (('OF-C', ofc), ('OFH', ofh)):
        orderfile = location/(mode+'.order')
        orderfile.write_text(''.join(row+'\n' for row in rows))
        orders[dso][mode] = orderfile
    receipt['dsos'][dso] = dict(OF_sha256=sha256(old), OFC_names=len(ofc),
        OFC_sha256=sha256(orders[dso]['OF-C']), OFH_sha256=sha256(orders[dso]['OFH']), OFH=stats)
save(out/'order-seal.json', receipt)
loader_root = workspace/'temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0'
loader = [loader_root/'lib64/ld-linux-x86-64.so.2', '--library-path',
          f'{loader_root}/usr/lib64:{loader_root}/lib64']
tool = workspace/'temp/m6-launch-layout-20261201/tool/usr/bin/ld.lld'
strip = loader_root/'usr/bin/llvm-strip'
lock = host_build.BuildCoordination(host_build.lock_path(workspace), out/'host-lock.json',
                                    'M6', 'A2-relink', 'OF-C-OFH', shared=True)
try:
    lock.acquire()
    lock.ready(lambda:{}, lambda _:True)
    for dso, modes in orders.items():
        frozen = stage/'relink'/dso/'inputs'
        require(json_load(frozen/'sealed.json')['compile_profile_sha256'] == job['afdo']['sha256'],
                'A2 frozen object compile profile differs')
        for mode, orderfile in modes.items():
            symbols = orderfile.with_suffix('.linked.so')
            runtime = orderfile.with_suffix('.runtime.so')
            proof = layout_relink.replay(frozen, tool, symbols, launcher=loader, orderfile=orderfile)
            execute([*loader, strip, '--strip-unneeded', '-o', runtime, symbols], orderfile.with_suffix('.strip.json'))
            text = launch_layout.inspect_elf(runtime, symbols)
            entries.setdefault('A-'+mode, {})[dso] = dict(runtime=str(runtime), symbols=str(symbols),
                soname=identities[dso]['soname'], sha256=sha256(runtime), build_id=text.build_id,
                link_receipt_sha256=sha256(symbols.with_suffix('.so.json')))
finally:
    lock.finish(sys.exc_info()[1])
save(out/'manifest.json', entries)
