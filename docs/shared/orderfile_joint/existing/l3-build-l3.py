"""Workstation launch-layout experiment. Inputs and receipt outputs stay in WORKDIR."""

import argparse
from contextlib import nullcontext
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from statistics import median
import time
import tomllib

from afdo_wf import build, build_retention, buildlock, host_build, launch_layout as layout, layout_relink, layout_link_provenance, pgo, profile_guard
from afdo_wf.common import require, save, sha256
from afdo_wf.live import locate_build_source

DSOS = ('avcodec', 'avformat', 'avutil')
VARIANTS = {
    'BASE': ('base', False), 'E': ('entry', False), 'T': ('temporal', True),
    'P': ('base', True), 'L-OF': ('orderfile', False), 'L-BP': ('bp', False),
    'L-TL': ('orderfile', False), 'C_U': ('combined', True), 'C_P': ('entry', True), 'C_E': ('entry', False),
    'A_DEF': ('base', False), 'C_A': ('entry', False),
    'P1_PGOGEN': ('temporal', True), 'P1_DEF': ('base', False),
    'P_DEF': ('base', False), 'P_E': ('entry', False), 'T_PGOGEN': ('temporal', True),
}
FRAME_LIMIT = 60
RUNTIME_SHA = 'f8228b43c73a2e0b94cff958525f0d0b4a14631bc1b933345388c01ed2a4e625'
RUNTIME_EVR = '22.1.8-1.6'
SOURCE_COMMIT = '5fe76358596f66e955f005094e6f34ca525ab23d'
MEDIA = {
    'train': 'bbb_720p_h264_60s.mp4',
    'test': 'tos_720p_h264_60s.mp4',
    'untrained': 'sintel_1080p_h264_60s.mp4',
}
# Hashes for all three inputs come from the frozen package input manifest.


def invoke(argv, cwd, log, *, env=None, timeout=None):
    args = list(map(str, argv))
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env, timeout=timeout)
    log.with_suffix('.stdout').write_text(result.stdout)
    log.with_suffix('.stderr').write_text(result.stderr)
    save(log.with_suffix('.json'), dict(argv=args, cwd=str(cwd), exit_code=result.returncode))
    require(result.returncode == 0, f'command failed with code {result.returncode}: {log}')
    return result.stdout


def versions(path):
    return subprocess.check_output(['readelf', '-p', '.GCC.command.line', str(path)], text=True)


class Experiment:
    def __init__(self, root, directory, code, gate):
        self.root = root.resolve()
        self.out = directory.resolve()
        self.code = code.resolve()
        self.gate = gate.resolve()
        for path in (self.out, self.code, self.gate):
            require(path.is_relative_to(self.root), 'experiment path outside WORKDIR')
        old_job = self.root/'temp/m1-ffmpeg-rpi4-thumb-01/attempt-11/job.json'
        self.base = json.loads(old_job.read_text())
        self.package = self.code/'packages/ffmpeg'
        self.patch_dir = self.package/'build'
        self.source = self.out/'ffmpeg'
        self.repo = self.out/'repo'
        self.rt = self.root/'temp/m2b-runtime-source-20261125/compiler-rt-22.1.8-1.6.armv7l.rpm'
        self.m1 = Path(self.base['repo'])
        self.rpm_counts = list(self.base['frozen_packages'])
        self.results = {}
        self.admission = json.loads((self.gate.parent/'job.json').read_text())
        self.host = self.admission['host']
        require(build.startup_floor(self.host) == 10*build.GIB, 'L3 job admission floor differs')

    def wait(self):
        gate = json.loads(self.gate.read_text())
        started = gate['samples'][0]['time']
        deadline = started + 7200
        while True:
            if gate['status'] == 'ready' and time.time() < deadline:
                return
            require(gate['status'] == 'waiting', 'initial host resource wait expired')
            due = min(gate['samples'][-1]['time'] + 600, deadline)
            pause = due - time.time()
            if pause > 0:
                self.status('waiting', deadline=deadline, next_check=due)
                time.sleep(min(pause, 60))
                continue
            sample = build.resources(self.root, shared_host_recovery=True)
            sample['other_builds'] = host_build.active_builds()
            ready = build.can_start(sample, self.host) and not sample['other_builds']
            now = time.time()
            gate['wait_seconds'] = now - started
            gate['samples'].append(sample)
            gate['status'] = 'timed_out' if now >= deadline else 'ready' if ready else 'waiting'
            save(self.gate, gate)

    def prepare(self, reuse=False):
        if not reuse:
            self.out.mkdir(parents=True, exist_ok=False)
            self.status('freeze')
            self.repo.mkdir()
        manifest = self.m1.parent/'repo-manifest.json'
        require(sha256(manifest) == self.base['repo_id'], 'M1 frozen manifest mismatch')
        old_rpms = json.loads(manifest.read_text())
        require(len(old_rpms) == len(self.rpm_counts) == 108, 'M1 dependency set size differs')
        require(sha256(self.rt) == RUNTIME_SHA, 'pinned ARM compiler-rt differs')
        for row in [*old_rpms, {'path': self.rt.name, 'sha256': RUNTIME_SHA}]:
            path = self.rt if row['path'] == self.rt.name else self.m1/row['path']
            require(path.resolve().is_relative_to(self.root) and sha256(path) == row['sha256'],
                    'frozen RPM mismatch: '+str(path))
            if reuse:
                require(sha256(self.repo/path.name) == row['sha256'], 'prepared RPM mismatch: '+path.name)
            else:
                os.link(path, self.repo/path.name)
        if not reuse:
            invoke(['createrepo_c','--workers','1', self.repo], self.root, self.out/'createrepo', timeout=900)
        header = subprocess.check_output(
            ['rpm','-qp','--qf','%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH} %{SHA256HEADER}', str(self.rt)], text=True)
        self.rpm_counts.append(header)
        self.freeze = [*old_rpms, dict(path=self.rt.name, sha256=RUNTIME_SHA)]
        manifest = self.out/'frozen.json'
        if reuse:
            require(json.loads(manifest.read_text()) == self.freeze, 'prepared RPM manifest differs')
            require((self.repo/'repodata/repomd.xml').is_file(), 'prepared RPM metadata missing')
            require(subprocess.check_output(['git','rev-parse','HEAD'],cwd=self.source,text=True).strip()
                    == SOURCE_COMMIT, 'prepared source differs')
            require(sha256(self.source/'packaging/ffmpeg.spec') == json.loads(
                (self.gate.parent/'handover.json').read_text())['prepared_spec_sha256'], 'prepared spec differs')
            require(sha256(self.patch_dir/'m6_entry_runtime.c')
                    == sha256(self.source/'packaging/m6_entry_runtime.c'), 'prepared entry runtime differs')
        else:
            save(manifest, self.freeze)
            self.repo_sha = sha256(manifest)
            invoke(['git','-C',self.root/'src/ffmpeg','worktree','add','--detach',self.source,SOURCE_COMMIT],
                   self.root, self.out/'source', timeout=240)
            for name in ('profiling-pgo.patch','launch-layout.patch'):
                invoke(['git','apply',self.patch_dir/name], self.source, self.out/name, timeout=60)
            for name in ('m6_entry_runtime.c','m6_capture_link.sh'):
                shutil.copy2(self.patch_dir/name, self.source/'packaging'/name)
        self.repo_sha = sha256(manifest)
        self.patch_sha = sha256(self.patch_dir/'launch-layout.patch')
        self.spec_sha = sha256(self.source/'packaging/ffmpeg.spec')
        self.link_capture_sha = sha256(self.source/'packaging/m6_capture_link.sh')
        self.config = Path(self.base['config'])
        self.buildconf = Path(self.base['buildconf'])
        # Keep a private build home and scratch while keeping the previously
        # authorized GBS authentication mechanism.
        self.env = {**os.environ, **self.base['build_environment']}
        for key in ('HOME','TEMP','TMP','TMPDIR','XDG_CACHE_HOME','XDG_CONFIG_HOME','XDG_STATE_HOME','CCACHE_DIR'):
            folder = self.out/'host'/key.lower()
            folder.mkdir(parents=True, exist_ok=True)
            self.env[key] = str(folder)
        self.media = {}
        inputs = tomllib.loads((self.package/'inputs.toml').read_text())['inputs']
        pointers = {Path(row['path']).name: row['sha256'] for row in inputs}
        prepared = json.loads((self.out/'plan.json').read_text()) if reuse else None
        for role, name in MEDIA.items():
            if prepared is not None:
                candidate = Path(prepared['media'][role]['path'])
                require(candidate.name == name and candidate.resolve().is_relative_to(self.root),
                        'prepared media path differs: '+role)
            else:
                candidate = self.root/'media'/name
                if not candidate.is_file():
                    dest = self.out/'media'/name
                    dest.parent.mkdir(exist_ok=True)
                    with dest.open('xb') as stream:
                        subprocess.run(['git','show',f'origin/media:{name}'],cwd=self.root,stdout=stream,check=True)
                    candidate = dest
            require(sha256(candidate) == pointers[name], 'media mismatch: '+name)
            self.media[role] = dict(path=str(candidate), sha256=pointers[name])
        self.plan = dict(frames=FRAME_LIMIT, repeats=3, media=self.media,
                         untrained='Sintel video stream-copy to null. It exercises packet handling without the trained H.264 decode pipeline.')
        if reuse:
            require(json.loads((self.out/'plan.json').read_text()) == self.plan, 'prepared plan differs')
        else:
            save(self.out/'plan.json', self.plan)

    def status(self, phase, **values):
        save(self.gate.parent/'experiment-status.json', dict(phase=phase, time=time.time(), **values))

    def one_build(self, variant):
        mode, generating = VARIANTS[variant]
        self.status('build', variant=variant)
        out = self.out/variant
        out.mkdir()
        root = self.out/'roots'/variant
        macros = dict(m6_layout=mode, profile_isa='thumb', with_pgo_deps='1', pgo_runtime_evr=RUNTIME_EVR)
        if generating:
            macros['with_pgogen'] = '1'
        if variant in ('BASE','C_U','C_E','A_DEF','C_A','P1_DEF','P_DEF','P_E','P1_PGOGEN','T_PGOGEN'):
            macros['m6_capture_links'] = '1'
        if variant in ('A_DEF','C_A','P1_DEF','P_DEF','P_E'):
            profile = self.admission['afdo'] if variant in ('A_DEF','C_A') else self.admission['P1' if variant=='P1_DEF' else 'P']
            require(sha256(profile['path']) == profile['sha256'], 'L3 compile profile SHA mismatch')
            use = 'with_autofdo' if variant in ('A_DEF','C_A') else 'with_pgo'
            name = 'autofdo.extbinary' if use == 'with_autofdo' else 'pgo.profdata'
            shutil.copy2(profile['path'], self.source/'packaging'/name)
            macros[use] = '1'
        args = build.command(self.config,self.source,root,dict(arch='armv7l',spec='packaging/ffmpeg.spec'),
                             macros,self.repo,self.buildconf)
        guard = nullcontext()
        if any(macros.get(name) == '1' for name in ('with_pgo','with_autofdo','with_pgogen')):
            policy = 'repair' if variant in ('P1_DEF','P_DEF','P_E') else 'check'
            guard = profile_guard.staged(self.source, self.patch_dir/'profile-link-guard.sh', policy)
        with guard as guarded:
            outcome = build.execute(args,self.source,self.root,out/'execution',self.env,workflow='m6-launch-layout',
                                    invocation=variant,host=self.host,resource_wait_seconds=7200)
        disk_after = shutil.disk_usage(self.root).free
        scratch = root/'local/BUILD-ROOTS/scratch.armv7l.0'
        tree = scratch/'home/abuild/rpmbuild/BUILD'
        usage = subprocess.run(['du','-sx','-B1','--',str(tree)],text=True,capture_output=True)
        bytes_used = int(usage.stdout.split()[0]) if usage.returncode == 0 else None
        save(out/'disk.json', dict(
            launch_disk_available_bytes=outcome.get('start_resources',{}).get('disk_free'),
            end_disk_available_bytes=disk_after,build_tree_bytes=bytes_used,
            build_tree=str(tree),du_exit=usage.returncode,du_stderr=usage.stderr,
            gbs_end=outcome['ended'],sampled_at=time.time()))
        require(outcome['status'] == 'success', 'GBS did not succeed: '+str(out/'execution/result.json'))
        packages = build.rpm_manifest(scratch)
        require(packages == sorted(self.rpm_counts), 'frozen RPM header list differs: '+variant)
        src = locate_build_source(scratch,(out/'execution/build.log').read_text(errors='replace'))
        require(sha256(src/'m6_capture_link.sh') == self.link_capture_sha, 'link capture script SHA mismatch')
        settings_file = src/'ffbuild/config.mak'
        config_text = settings_file.read_text()
        settings = buildlock.make_settings(config_text)
        configured_order = dict(re.findall(r'^M6_LDFLAGS_(av\w+)=(\S+)$', config_text, re.M))
        if variant in ('L-OF','L-TL'):
            expected = {dso: f'-Wl,--symbol-ordering-file=/home/abuild/rpmbuild/SOURCES/m6-{dso}.order'
                        for dso in DSOS}
        elif variant == 'L-BP':
            expected = {dso: ('-Wl,--irpgo-profile=/home/abuild/rpmbuild/SOURCES/m6-startup.profdata,'
                              '--bp-startup-sort=function,--verbose-bp-section-orderer') for dso in DSOS}
        else:
            expected = {}
        require(configured_order == expected, 'unexpected generated per-DSO linker options')
        (out/'config/ffbuild').mkdir(parents=True)
        shutil.copy2(settings_file, out/'config/ffbuild/config.mak')
        shutil.copy2(src/'config.h', out/'config/config.h')
        archive = sorted(root.glob('local/repos/*/*/RPMS/*.rpm'))
        require(archive,'GBS RPM outputs absent')
        artifacts = build.extract_packages(archive,out/'rpm')
        runtimes, symbols, commands = {}, {}, {}
        for name in DSOS:
            found = sorted(x for x in (out/'rpm/usr/lib').glob(f'lib{name}.so.*') if not x.is_symlink())
            require(len(found)==1, 'ambiguous package DSO: '+name)
            runtime = found[0]
            debug = out/'rpm/usr/lib/debug/usr/lib'/(runtime.name+'.debug')
            runtimes[name] = build.elf_manifest(runtime,debug,'thumb')
            symbols[name] = layout.inspect_elf(runtime,debug)
            commands[name] = buildlock.recorded_switches(versions(debug))
            dyn = subprocess.check_output(['readelf','-Wd',str(runtime)], text=True)
            require(('libm6entry.so' in dyn) == (mode in ('entry', 'combined')), 'entry runtime dependency mismatch: '+name)
            if generating:
                symbols_text = subprocess.check_output(['readelf','-Ws',str(debug)], text=True)
                require(pgo.runtime_symbols(symbols_text), 'LLVM profile runtime missing: '+name)
        record = dict(source_commit=SOURCE_COMMIT,patch_sha=self.patch_sha,spec_sha=self.spec_sha,
                      source_layout='/'+str(src.relative_to(scratch)),frozen_repo_id=self.repo_sha,
                      resolved_buildconf_sha=sha256(self.buildconf),
                      gbs_version=subprocess.check_output(['gbs','--version'],text=True).strip(),
                      packages=packages,capture_method='recorded-switches',commands=commands,
                      settings=settings,macros=macros,gbs_config_sha=sha256(self.config))
        record['link_capture_sha256'] = self.link_capture_sha
        if guarded:
            record['profile_link_guard'] = profile_guard.receipt(
                src, (out/'execution/build.log').read_text(errors='replace'), guarded)
        save(out/'lock.json',record)
        save(out/'rpm-manifest.json',artifacts)
        save(out/'elf-manifest.json',runtimes)
        log_text = (out/'execution/build.log').read_text(errors='replace')
        if variant in ('L-OF','L-TL'):
            (out/'order-warnings.txt').write_text('\n'.join(line for line in log_text.splitlines()
                if 'warning:' in line and 'symbol ordering file' in line) + '\n')
        elif variant == 'L-BP':
            lines = log_text.splitlines()
            found = [i for i,line in enumerate(lines) if 'using balanced partitioning:' in line]
            require(len(found) == 3, 'BP diagnostic counts missing for three links')
            (out/'bp-sections.txt').write_text('\n'.join('\n'.join(lines[max(0,i-1):i+7]) for i in found) + '\n')
        self.results[variant] = dict(scratch=scratch,path=out,source=src,elf=symbols,lock=record,rpms=artifacts,runtimes=runtimes)

    def check_combined_lock(self, variant, reference='BASE'):
        target = self.results[variant]
        baseline = self.results[reference]
        require(target['lock']['link_capture_sha256'] == baseline['lock']['link_capture_sha256'],
                'build capture script differs between variants')
        build_path = str(target['source'].relative_to(target['scratch']))
        flags = []
        if reference == 'BASE':
            flags.extend((('-finstrument-function-entry-bare',), ('-L/'+build_path,),
                          ('-Wl,--push-state,--no-as-needed,-lm6entry,--pop-state',)))
            if VARIANTS[variant][1]:
                flags.append(('-fprofile-generate',))
        if variant == 'C_U':
            flags.append(('-mllvm','-pgo-temporal-instrumentation'))
        config = layout_relink.compare_configuration(baseline['path']/'config', target['path']/'config',flags)
        save(target['path']/('configuration-gate-vs-'+reference+'.json'),config)
        require(config['passed'], variant+' vs '+reference+' config.h/config.mak changed outside declared options')
        lock = target['lock']
        control = baseline['lock']
        if VARIANTS[variant][1]:
            support = target['scratch']/'usr/lib/clang/22/lib/linux/libclang_rt.profile-arm.a'
            provenance = buildlock.recorded_switches(versions(support))
            lock, removed = pgo.runtime_command_provenance(lock,provenance)
            save(target['path']/'runtime-command-provenance.json',removed)
            if VARIANTS[reference][1]:
                control, _ = pgo.runtime_command_provenance(control,provenance)
        if reference == 'BASE' and variant in layout_link_provenance.COLLECTOR_ROLES:
            archive = target['path']/'frozen-libc_nonshared.a'
            identity = layout_link_provenance.freeze_archive(
                self.repo,self.freeze,target['scratch']/'usr/lib/libc_nonshared.a',archive)
            evidence = target['path']/'link-provenance'
            evidence.mkdir()
            proofs = {}
            for dso in DSOS:
                proofs[dso] = evidence/(dso+'.why-extract.tsv')
                shutil.copy2(target['source']/'m6-links'/proofs[dso].name, proofs[dso])
            lock, receipt = layout_link_provenance.collector_commands(lock,variant,archive,identity,proofs)
            save(target['path']/'glibc-link-provenance.json',receipt)
        require('-finstrument-function-entry-bare' in lock['settings']['CFLAGS'],'entry compile option missing')
        require(('-fprofile-generate' in lock['settings']['CFLAGS']) == VARIANTS[variant][1],
                'PGOGEN compile option differs from declared variant')
        temporal = '-pgo-temporal-instrumentation' in lock['settings']['CFLAGS']
        require(temporal == (variant == 'C_U'),'temporal option differs from declared variant')
        fingerprint = buildlock.compare(control,lock,exact=tuple(flag for group in flags for flag in group),
                                        value_options=(),candidate_macros=('m6_layout','with_pgogen','m6_capture_links'))
        save(target['path']/('build-lock-vs-'+reference+'.json'),fingerprint)
        require(fingerprint['passed'], variant+' vs '+reference+' has undeclared build lock changes')

    def verify_relinking(self, variant):
        baseline = self.results[variant]
        bundles = baseline['source']/'m6-links'
        tool_root = self.root/'temp/m6-launch-layout-20261201/tool/usr/bin'
        loader_root = self.root/'temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0'
        loader = [loader_root/'lib64/ld-linux-x86-64.so.2','--library-path',
                  f'{loader_root}/usr/lib64:{loader_root}/lib64']
        linker = tool_root/'ld.lld'
        checked = {}
        for dso in DSOS:
            out = baseline['path']/'relink'/dso
            out.mkdir(parents=True)
            captured = bundles/(dso+'.argv')
            shutil.copy2(captured,out/'original-clang.argv')
            profile = self.admission['afdo'] if variant=='A_DEF' else self.admission.get('P1') if variant=='P1_DEF' else None
            if profile:
                require(sha256(profile['path'])==profile['sha256'],'compile profile bytes changed')
            receipt = layout_relink.seal(bundles/(dso+'.tar'),out/'inputs',family=variant,
                                         provider=dso,linker=linker,compiled_profile=profile['path'] if profile else None)
            words = [os.fsdecode(arg) for arg in captured.read_bytes().split(b'\0') if arg]
            require(words.count('-o') == 1,'missing captured Clang output for '+dso)
            original = (baseline['source']/words[words.index('-o')+1]).resolve()
            require(original.is_relative_to(baseline['source'].resolve()),'captured output is outside BUILD')
            before = sha256(original)
            first = layout_relink.replay(out/'inputs',linker,out/'first.so',launcher=loader)
            second = layout_relink.replay(out/'inputs',linker,out/'second.so',launcher=loader)
            same = before == first['output_sha256'] == second['output_sha256']
            checked[dso] = dict(original=before,first=first['output_sha256'],second=second['output_sha256'],
                                match=same,input_receipt_sha256=sha256(out/'inputs/sealed.json'),
                                inputs=len(receipt['members']),linker_version=receipt['linker_version'],
                                linker_sha256=receipt['linker_sha256'])
            save(baseline['path']/'relink/determinism.json',checked)
            require(same,'original and replayed ELF differ: '+dso)

    def select_cpu(self):
        archived = self.root/'docs/probe/evidence/02_rpi4.txt'
        config = self.results['BASE']['path']/'config/config.h'
        expected = layout.rpi4_ffmpeg_cpu_mask(archived.read_text(),config.read_text())
        probes = self.root/'temp/m6-launch-layout-20261201/continuation/v02/pm-cpu-probe'
        candidate = self.root/'temp/m6-launch-layout-20261201/continuation/v02-probes/qemu-frozen/usr/bin/qemu-arm'
        self.qemu = candidate
        snapshots = {cpu:layout.qemu_cpu_snapshot(probes/(cpu+'.txt'))
                     for cpu in layout.QEMU_CPU_CANDIDATES if (probes/(cpu+'.exit')).read_text().strip() == '0'}
        self.cpu = layout.eligible_qemu_cpu(expected['mask'],snapshots)
        self.expected_mask = expected['mask']
        save(self.out/'cpu-selection.json',dict(expected=expected,snapshots=snapshots,cpu=self.cpu,
            archive_sha256=sha256(archived),qemu_sha256=sha256(candidate),configuration_sha256=sha256(config)))

    def run_guest(self, variant, role, index, frames):
        v = self.results[variant]
        out = v['path']/role/str(index)
        out.mkdir(parents=True)
        media_role = 'test' if role=='test60' else role
        workload = ['-v','error','-nostdin']
        if role=='untrained':
            workload += ['-nofind_stream_info']
        workload += ['-i',self.media[media_role]['path'],'-map','0:v:0','-an','-frames:v',str(frames)]
        if role=='untrained':
            workload += ['-c:v','copy']
        workload += ['-f','null','-']
        libs = [v['path']/'rpm/usr/lib',v['scratch']/'usr/lib',v['scratch']/'lib']
        args = layout.qemu_startup_command(self.qemu,v['scratch'],v['path']/'rpm/usr/bin/ffmpeg',
            ':'.join(map(str,libs)),out/'cpu.txt',workload,cpu=self.cpu,entry_log=out/'entry.tsv',
            profile_pattern=out/'%m-%p.profraw')
        invoke(args,v['scratch'],out/'ffmpeg',timeout=900)
        snapshot = layout.qemu_cpu_snapshot(out/'cpu.txt')
        require(snapshot['av_get_cpu_flags']==self.expected_mask,'runtime FFmpeg CPU flags differed from preflight')
        entry = layout.freeze_entry_providers([out/'entry.tsv'],v['elf'])[0]
        raw = sorted(out.glob('*.profraw'))
        require(raw,'no completed profile files for '+variant+'/'+role)
        save(out/'receipt.json',dict(cpu=self.cpu,features=snapshot,entry=entry,
            raw=[dict(path=str(path),sha256=sha256(path)) for path in raw],frames=frames))
        return entry,raw

    def profile_providers(self, variant, runs):
        directory = self.results[variant]['path']/'profile-providers'
        directory.mkdir()
        reader = self.base['profdata']
        def ids(raw):
            value = invoke([*reader,'show','--binary-ids',raw],self.out,directory/(raw.parent.name+'-'+raw.name))
            match = re.search(r'^Binary IDs:[ \t]*\n((?:[0-9a-f]+\n?)+)',value,re.M)
            return match[1].splitlines() if match else ()
        bound = layout.freeze_temporal_providers([raw for _,raw in runs],self.results[variant]['elf'],ids)
        save(directory/'provider.json',bound)
        profiles, observations = {}, {}
        for dso in DSOS:
            raw = [row['providers'][dso]['path'] for row in bound]
            output = directory/(dso+'.profdata')
            args = [*reader,'merge']
            if variant=='C_U':
                args += ['--temporal-profile-trace-reservoir-size=3','--temporal-profile-max-trace-length=1000000']
            invoke([*args,'-o',output,*raw],self.out,directory/(dso+'-merge'))
            profiles[dso] = output
            observations[dso] = invoke([*reader,'show','--all-functions','--counts',output],self.out,directory/(dso+'-counts'))
        return profiles,observations

    def relink_layouts(self, trained, profiles):
        baseline = self.results['BASE']
        build_output = baseline['path']/'relink'
        results = {'BASE':baseline['elf'], 'L-OF':{}, 'L-TL':{}, 'L-BP':{}}
        rankings = {variant:{} for variant in results}
        loader_root = self.root/'temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0'
        loader = [loader_root/'lib64/ld-linux-x86-64.so.2','--library-path',f'{loader_root}/usr/lib64:{loader_root}/lib64']
        linker = self.root/'temp/m6-launch-layout-20261201/tool/usr/bin/ld.lld'
        tool = self.base['profdata']
        for dso in DSOS:
            folder = build_output/dso
            addresses = {}
            for entry in baseline['elf'][dso].functions:
                addresses.setdefault(entry.name,entry.address)
            ranks = {}
            for run in trained:
                for index, row in enumerate(run['providers'][dso]):
                    for name in row['aliases']:
                        ranks.setdefault(name,[]).append(index)
            order = sorted(ranks,key=lambda name:(median(ranks[name]),addresses.get(name,float('inf')),name))
            of = folder/'E.order'
            of.write_text(''.join(name+'\n' for name in order))
            raw_tl = folder/'T.profdata-order'
            invoke([*tool,'order',profiles[dso],'-o',raw_tl],self.out,folder/'T-order')
            exact = layout.parse_function_order(raw_tl.read_text())
            tl = folder/'T.order'
            tl.write_text(''.join(name+'\n' for name in exact))
            trace = invoke([*tool,'show','--temporal-profile-traces',profiles[dso]],self.out,folder/'T-traces')
            marker = re.search(r'^Temporal Profile Traces \(samples=(\d+) seen=(\d+)\):$',trace,re.M)
            require(marker and marker[1] == marker[2] and int(marker[1]) == 3,'temporal trace reservoir did not retain three runs')
            rankings['BASE'][dso] = []
            rankings['L-OF'][dso] = order
            rankings['L-TL'][dso] = exact
            rankings['L-BP'][dso] = layout.temporal_names(trace)
            for variant, sort in [('L-OF',dict(orderfile=of)),('L-TL',dict(orderfile=tl)),
                                  ('L-BP',dict(temporal_profile=profiles[dso]))]:
                output = folder/(variant+'.so')
                layout_relink.replay(folder/'inputs',linker,output,launcher=loader,**sort)
                results[variant][dso] = layout.inspect_elf(output)
        return results,rankings

    def check_l3_collectors(self):
        accepted = self.root/'temp/m6-launch-layout-20261201/continuation/v02/glibc-provenance/attempt/BASE'
        specs = self.results['A_DEF']['lock']
        control = read_lock(accepted)
        require(control['spec_sha'] == specs['spec_sha'] and control['link_capture_sha256'] == specs['link_capture_sha256'],
                'L0 and L3 build provenance differs')
        for variant, ref in [('C_A', 'A_DEF'), ('P1_PGOGEN', None)]:
            target = self.results[variant]
            lock = target['lock']
            base = self.results[ref] if ref else dict(path=accepted,lock=control)
            build_path = str(target['source'].relative_to(target['scratch']))
            if variant == 'C_A':
                flags = [('-finstrument-function-entry-bare',), ('-L/'+build_path,),
                         ('-Wl,--push-state,--no-as-needed,-lm6entry,--pop-state',)]
            else:
                flags = [('-fprofile-generate',), ('-mllvm','-pgo-temporal-instrumentation')]
                support = target['scratch']/'usr/lib/clang/22/lib/linux/libclang_rt.profile-arm.a'
                provenance = buildlock.recorded_switches(versions(support))
                lock, removed = pgo.runtime_command_provenance(lock,provenance)
                save(target['path']/'runtime-command-provenance.json',removed)
            configuration = layout_relink.compare_configuration(base['path']/'config',target['path']/'config',flags)
            save(target['path']/'configuration-gate.json',configuration)
            require(configuration['passed'], variant+' has undeclared config differences')
            archive=target['path']/'frozen-libc_nonshared.a'
            identity=layout_link_provenance.freeze_archive(
                self.repo,self.freeze,target['scratch']/'usr/lib/libc_nonshared.a',archive)
            evidence=target['path']/'link-provenance'
            evidence.mkdir()
            proofs={}
            for dso in DSOS:
                proofs[dso]=evidence/(dso+'.why-extract.tsv')
                shutil.copy2(target['source']/'m6-links'/proofs[dso].name,proofs[dso])
            lock, receipt=layout_link_provenance.collector_commands(lock,variant,archive,identity,proofs)
            save(target['path']/'glibc-link-provenance.json',receipt)
            result=buildlock.compare(base['lock'], lock, exact=tuple(flag for group in flags for flag in group),
                                     value_options=(),candidate_macros=('m6_layout','with_pgogen','m6_capture_links'))
            save(target['path']/'collector-lock.json',result)
            require(result['passed'], variant+' has undeclared build lock differences')
        profile=self.admission['afdo']
        afdo_flags=[('-fprofile-sample-use=/home/abuild/rpmbuild/SOURCES/autofdo.extbinary',)]
        settings=layout_relink.compare_configuration(accepted/'config',self.results['A_DEF']['path']/'config',afdo_flags)
        save(self.results['A_DEF']['path']/'configuration-gate.json',settings)
        require(settings['passed'], 'A_DEF configuration differs beyond the declared compile profile')
        require(sha256(profile['path'])==profile['sha256'], 'A_DEF sealed profile changed')
        comparison=buildlock.compare(control,specs,exact=afdo_flags[0],value_options=(),
                                     candidate_macros=('with_autofdo',))
        save(self.results['A_DEF']['path']/'afdo-lock.json',comparison)
        require(comparison['passed'], 'A_DEF has undeclared build lock differences')

    def qemu_and_counts(self):
        self.status('qemu-profiles',cpu=self.cpu)
        trained = {v:[self.run_guest(v,'train',n,60) for n in range(1,4)] for v in ('C_U','C_P')}
        temporal, cu_counts = self.profile_providers('C_U',trained['C_U'])
        _, cp_counts = self.profile_providers('C_P',trained['C_P'])
        comparisons = {dso:layout.count_differences(cp_counts[dso],cu_counts[dso]) for dso in DSOS}
        save(self.out/'count-comparison.json',comparisons)
        self.status('qemu-heldout',cpu=self.cpu)
        scenarios = {role:[self.run_guest('C_U',role,i,frames)[0] for i in range(1,4)]
                     for role,frames in [('test',1),('test60',60),('untrained',60)]}
        layouts,rankings = self.relink_layouts([entry for entry,_ in trained['C_U']],temporal)
        report = {}
        for variant, texts in layouts.items():
            by_scenario = {}
            for name,runs in scenarios.items():
                by_scenario[name] = {}
                for dso,text in texts.items():
                    names = [list(dict.fromkeys(alias for site in run['providers'][dso] for alias in site['aliases']))
                             for run in runs]
                    stats = layout.run_footprints(text,names,rankings[variant][dso],bp=variant=='L-BP')
                    if variant!='BASE':
                        control = report['BASE'][name][dso]
                        for row,base in zip([*stats['runs'],stats['union']],[*control['runs'],control['union']]):
                            row['reduction'] = {size:(base['windows'][size]-count)/base['windows'][size]
                                                if base['windows'][size] else None for size,count in row['windows'].items()}
                    by_scenario[name][dso] = stats
            report[variant] = by_scenario
        save(self.out/'l0b-model.json',dict(cpu=self.cpu,estimate_only=True,models=report))

    def launch(self, reuse=False):
        sealed = Path(self.admission['parameters']['path'])
        require(sha256(sealed) == self.admission['parameters']['sha256'], 'L3 parameter bytes differ')
        require(json.loads(sealed.read_text())['primary_interval']=='t', 'L3 model not unlocked')
        m2b=Path(self.admission['m2b_terminal'])
        m2b_terminal=json.loads(m2b.read_text())
        require(m2b_terminal['status'] in ('complete','stopped'), 'M2b still owns the previous priority')
        self.wait()
        self.prepare(reuse)
        for variant in ('A_DEF','C_A','P1_PGOGEN'):
            self.one_build(variant)
        self.check_l3_collectors()
        self.verify_relinking('A_DEF')
        proof=self.out/'host-acceptance.json'
        save(proof,dict(host_checks='complete',m2b_terminal_sha256=sha256(m2b),
                        relink=sha256(self.out/'A_DEF/relink/determinism.json'),
                        collector_gates={v:sha256(self.out/v/'collector-lock.json') for v in ('C_A','P1_PGOGEN')}))
        self.close_roots(proof)
        save(self.gate.parent/'handover.json',dict(prepared_spec_sha256=self.spec_sha,proof_sha256=sha256(proof)))
        self.status('ready-for-collectors',host_checks=str(proof),sha256=sha256(proof))

    def launch_p1(self):
        proof=self.gate.parent/'p1-profile-lock.json'
        receipt=json.loads(proof.read_text())
        require(receipt['compile']['sha256']==sha256(receipt['compile']['path']), 'P1 profile lock differs')
        self.admission['P1']=receipt['compile']
        self.prepare(reuse=False)
        self.one_build('P1_DEF')
        accepted=self.root/'temp/m6-launch-layout-20261201/continuation/v02/glibc-provenance/attempt/BASE'
        target=self.results['P1_DEF']
        option='-fprofile-use=/home/abuild/rpmbuild/SOURCES/pgo.profdata'
        checked=layout_relink.compare_configuration(accepted/'config',target['path']/'config',((option,),))
        save(target['path']/'configuration-gate.json', checked)
        require(checked['passed'],'P1_DEF configuration changed beyond profile options')
        guarded = target['lock']['profile_link_guard']
        require('libavutil/timestamp.o' in guarded['repairs'], 'expected sealed P1 repair was not observed')
        locked=buildlock.compare(read_lock(accepted),profile_guard.declared_command_rows(target['lock']),exact=(option,),
                                  value_options=(),candidate_macros=('with_pgo',))
        save(target['path']/'compile-lock.json',locked)
        require(locked['passed'],'P1_DEF has undeclared command or build lock changes')
        self.verify_relinking('P1_DEF')
        acceptance=self.out/'p1-host-acceptance.json'
        save(acceptance,dict(host_checks='complete', profile=receipt['compile'],profile_lock_sha256=sha256(proof),
                            relink_sha256=sha256(target['path']/'relink/determinism.json')))
        self.close_roots(acceptance)
        self.status('ready-for-layouts',host_checks=str(acceptance),sha256=sha256(acceptance))

    def close_roots(self, output):
        for variant,v in self.results.items():
            root = v['scratch']/'home/abuild/rpmbuild/BUILD'
            receipt = v['path']/'build-retention.json'
            try:
                for item in v['rpms']:
                    build_retention.verify_external(item['path'], item['sha256'], root, self.root)
                for identity in v['runtimes'].values():
                    build_retention.verify_external(identity['path'], identity['sha256'], root, self.root)
                    build_retention.verify_external(identity['debug_path'], identity['debug_sha256'], root, self.root)
                references = build_retention.git_referenced_files(root, self.root)
                build_retention.close_build(self.root,root,v['path']/'retained',receipt,
                    lambda path, entries: build_retention.workflow_files(path, entries) | references,accepted=dict(path=str(output),sha256=sha256(output)),
                    cutoff_ns=output.stat().st_mtime_ns)
            except (ValueError, OSError, RuntimeError) as error:
                save(receipt,dict(status='warning',error=str(error),deleted_bytes=0))


def read_lock(folder):
    return json.loads((folder/'lock.json').read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('workdir','output','workflow','gate'):
        parser.add_argument('--'+arg,type=Path,required=True)
    parser.add_argument('--resume-prepared',action='store_true')
    parser.add_argument('--compile-p1',action='store_true')
    args = parser.parse_args()
    experiment = Experiment(args.workdir,args.output,args.workflow,args.gate)
    with (experiment.gate.parent/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            if args.compile_p1:
                experiment.launch_p1()
            else:
                experiment.launch(args.resume_prepared)
        except Exception as error:
            experiment.status('stopped',reason=str(error))
            raise


if __name__ == '__main__':
    main()
