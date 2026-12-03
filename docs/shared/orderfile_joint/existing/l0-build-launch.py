"""Workstation launch-layout experiment. Inputs and receipt outputs stay in WORKDIR."""

import argparse
from dataclasses import replace
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import tomllib

from afdo_wf import build, build_retention, buildlock, host_build, launch_layout as layout, layout_relink, pgo
from afdo_wf.common import require, save, sha256
from afdo_wf.live import locate_build_source

DSOS = ('avcodec', 'avformat', 'avutil')
VARIANTS = {
    'BASE': ('base', False), 'E': ('entry', False), 'T': ('temporal', True),
    'P': ('base', True), 'L-OF': ('orderfile', False), 'L-BP': ('bp', False),
    'L-TL': ('orderfile', False), 'C_U': ('combined', True),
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
            ready = build.can_start(sample) and not sample['other_builds']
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
        if variant == 'BASE':
            macros['m6_capture_links'] = '1'
        args = build.command(self.config,self.source,root,dict(arch='armv7l',spec='packaging/ffmpeg.spec'),
                             macros,self.repo,self.buildconf)
        outcome = build.execute(args,self.source,self.root,out/'execution',self.env,workflow='m6-launch-layout',
                                invocation=variant,host={'shared_host_recovery':True},resource_wait_seconds=7200)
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
            require(('libm6entry.so' in dyn) == (variant in ('E','C_U')), 'entry runtime dependency mismatch: '+name)
            if generating:
                symbols_text = subprocess.check_output(['readelf','-Ws',str(debug)], text=True)
                require(pgo.runtime_symbols(symbols_text), 'LLVM profile runtime missing: '+name)
        record = dict(source_commit=SOURCE_COMMIT,patch_sha=self.patch_sha,spec_sha=self.spec_sha,
                      source_layout='/'+str(src.relative_to(scratch)),frozen_repo_id=self.repo_sha,
                      resolved_buildconf_sha=sha256(self.buildconf),
                      gbs_version=subprocess.check_output(['gbs','--version'],text=True).strip(),
                      packages=packages,capture_method='recorded-switches',commands=commands,
                      settings=settings,macros=macros,gbs_config_sha=sha256(self.config))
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

    def check_combined_lock(self):
        target = self.results['C_U']
        baseline = self.results['BASE']
        build_path = str(target['source'].relative_to(target['scratch']))
        flags = (
            '-finstrument-function-entry-bare', '-L/'+build_path,
            '-Wl,--push-state,--no-as-needed,-lm6entry,--pop-state', '-fprofile-generate',
        )
        declared = (*[(flag,) for flag in flags], ('-mllvm','-pgo-temporal-instrumentation'))
        config = layout_relink.compare_configuration(baseline['path']/'config',target['path']/'config',declared)
        save(target['path']/'configuration-gate.json',config)
        require(config['passed'], 'FFmpeg config.h/config.mak changed outside declared options')
        support = target['scratch']/'usr/lib/clang/22/lib/linux/libclang_rt.profile-arm.a'
        provenance = buildlock.recorded_switches(versions(support))
        lock, removed = pgo.runtime_command_provenance(target['lock'],provenance)
        save(target['path']/'runtime-command-provenance.json',removed)
        for option in ('-finstrument-function-entry-bare','-fprofile-generate','-pgo-temporal-instrumentation'):
            require(option in lock['settings']['CFLAGS'], 'combined compile option missing: '+option)
        fingerprints = buildlock.compare(baseline['lock'],lock,exact=(*flags,'-mllvm','-pgo-temporal-instrumentation'),
                                         value_options=(),candidate_macros=('m6_layout','with_pgogen','m6_capture_links'))
        save(target['path']/'build-lock-comparison.json',fingerprints)
        require(fingerprints['passed'], 'C_U has undeclared build lock changes')

    def verify_relinking(self):
        baseline = self.results['BASE']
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
            receipt = layout_relink.seal(bundles/(dso+'.tar'),out/'inputs',family='U',
                                         provider=dso,linker=linker)
            original = baseline['source']/('lib'+dso)/baseline['runtimes'][dso]['real_name']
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

    def launch(self, reuse=False):
        self.prepare(reuse)
        self.one_build('BASE')
        self.verify_relinking()
        self.one_build('C_U')
        self.check_combined_lock()
        proof = self.out/'host-acceptance.json'
        save(proof,dict(host_checks='complete', qemu='unavailable: the ARM32 QEMU rejects cortex-a72',
                        qemu_evidence=str(self.gate.parent.parent/'v02-probes'),
                        relink=sha256(self.out/'BASE/relink/determinism.json'),
                        config_gate=sha256(self.out/'C_U/configuration-gate.json')))
        self.close_roots(proof)
        self.status('qemu-unavailable', host_checks=str(proof), sha256=sha256(proof))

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('workdir','output','workflow','gate'):
        parser.add_argument('--'+arg,type=Path,required=True)
    parser.add_argument('--resume-prepared',action='store_true')
    args = parser.parse_args()
    experiment = Experiment(args.workdir,args.output,args.workflow,args.gate)
    with (experiment.gate.parent/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            experiment.launch(args.resume_prepared)
        except Exception as error:
            experiment.status('stopped',reason=str(error))
            raise


if __name__ == '__main__':
    main()
