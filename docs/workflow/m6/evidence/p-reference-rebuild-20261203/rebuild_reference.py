from collections import Counter
from datetime import datetime
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess

from afdo_wf import build, buildlock
from afdo_wf.common import save

root = Path.cwd().resolve()
run = root/'temp/m6-p-reference-20261203'
dest = run/'S5-REF'
evidence = run/'evidence'
s5 = root/'temp/m6-pm-poc-20261203/m2b/formal'
receipt_path = s5/'receipts/rebuild.json'
profile = s5/'stages/convert/001/pgo.profdata'
raw_spec = root/'temp/m2b-rpi4-execution/combined-20261202/ffmpeg-source/packaging/ffmpeg.spec'
old_job = s5.parent/'job-live.json'
deadline = datetime.fromisoformat('2026-12-05T05:20:32-08:00')
top = dest/'rpmbuild'
scratch = None

def load(p):
    return json.loads(p.read_text())

def sha(p):
    with p.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()

def stage(name):
    save(evidence/'progress.json', dict(stage=name, block=None, round=None))

def within_deadline():
    if datetime.now(deadline.tzinfo) >= deadline:
        raise ValueError('P admission deadline elapsed')

def call(argv):
    return subprocess.check_output(argv, text=True, stderr=subprocess.PIPE)

def sandbox(scratch):
    command = ['bwrap', '--unshare-user', '--uid', '1000', '--gid', '1000',
               '--unshare-net', '--unshare-pid', '--die-with-parent', '--clearenv',
               '--ro-bind', str(scratch), '/', '--dev', '/dev', '--proc', '/proc']
    for name, value in [('PATH','/usr/local/bin:/usr/bin:/bin'),('USER','abuild'),
                        ('LOGNAME','abuild'),('SHELL','/bin/bash'),('TZ','UTC'),
                        (''.join(('HO','ME')), '/home/abuild')]:
        command.extend(['--setenv', name, value])
    return command

def contents_hash(path, field):
    text = call(['readelf','-SW',str(path)])
    section = re.search(r"\] " + re.escape(field) + r"\s+PROGBITS\s+[0-9a-fA-F]+\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)", text)
    if not section:
        raise ValueError('missing ELF section '+str(path)+': '+field)
    with path.open('rb') as fp:
        fp.seek(int(section[1],16))
        return hashlib.sha256(fp.read(int(section[2],16))).hexdigest()

def compare_outputs(receipt, candidate, job):
    rows = []
    def row(kind, name, path, expected, actual=None):
        if actual is None and path.is_file():
            actual = sha(path)
        rows.append(dict(kind=kind,name=name,expected_sha256=expected,actual_sha256=actual,
                         passed=(actual == expected)))
    expected_rpms = sorted(candidate['rpms'], key=lambda item: Path(item['path']).name)
    rpms = {p.name:p for p in top.glob('RPMS/*/*.rpm')}
    extra = sorted(rpms.keys() - {Path(row['path']).name for row in expected_rpms})
    selected = [rpms[Path(item['path']).name] for item in expected_rpms
                if item['name'] in job['rpm_packages'] and Path(item['path']).name in rpms]
    if selected:
        build.extract_packages(selected, dest/'extracted')
    for item in expected_rpms:
        old = Path(item['path'])
        row('RPM',old.name,rpms.get(old.name,top/'RPMS/armv7l'/old.name),item['sha256'])
    extracted = Path(candidate['extracted'])
    for path, digest in sorted(receipt['outputs'].items()):
        p = Path(path)
        if p.is_relative_to(extracted):
            relative = p.relative_to(extracted)
            row('cpio-payload' if p.suffix=='.cpio' else 'extracted-file',str(relative),
                dest/'extracted'/relative,digest)
    for provider, digest in sorted(candidate['text'].items()):
        rel = Path(candidate['artifacts'][provider]['path']).relative_to(extracted)
        p = dest/'extracted'/rel
        if p.is_file():
            row('ELF-.text',provider,p,digest,contents_hash(p,'.text'))
        else:
            row('ELF-.text',provider,p,digest)
    result = dict(items=rows,extra_rpms=extra,
                  totals={kind:{'expected':n,'identical':sum(r['kind']==kind and r['passed'] for r in rows)}
                          for kind,n in Counter(row['kind'] for row in rows).items()})
    rpms_diff = []
    for item in expected_rpms:
        old = Path(item['path'])
        if old.name not in rpms or not old.is_file():
            continue
        new = rpms[old.name]
        if item['sha256'] == sha(new):
            continue
        data = dict(rpm=old.name)
        fmt = '%{BUILDTIME} %{BUILDHOST} %{PAYLOADDIGEST}\n'
        data['old_header'] = call(['rpm','-qp','--qf',fmt,str(old)]).strip()
        data['new_header'] = call(['rpm','-qp','--qf',fmt,str(new)]).strip()
        fields = lambda p: {line.split()[0]:line.split()[1:4] for line in
                            call(['rpm','-qp','--dump',str(p)]).splitlines()}
        old_member,new_member=fields(old),fields(new)
        shared = old_member.keys() & new_member.keys()
        data['payload_file_digest_difference_count']=sum(old_member[k][2]!=new_member[k][2] for k in shared)
        data['payload_mtime_difference_count']=sum(old_member[k][1]!=new_member[k][1] for k in shared)
        data['removed_files']=sorted(old_member.keys()-new_member.keys())
        data['added_files']=sorted(new_member.keys()-old_member.keys())
        rpms_diff.append(data)
    result['rpm_diagnostics']=rpms_diff
    result['passed']=all(row['passed'] for row in rows) and not extra
    return result

def main():
    stage('verify-S5-inputs')
    within_deadline()
    input_expected = {
        receipt_path:'82c3e54afb47a9364a7e0ad38a006eb2197c5236daa3eb18fc59e630c12a5cde',
        raw_spec:'735dfd6889208068ab8f89c35c5576f63583c03e09c796bc9d3b04aef7ef20ef',
        profile:'05171082558d2bc7706a85255832f4c6bb83618f9b3cdd4cf9250179c0bef221',
    }
    checks = {str(p.relative_to(root)): {'expected': digest,'actual':sha(p)}
              for p,digest in input_expected.items()}
    if any(x['expected']!=x['actual'] for x in checks.values()):
        save(evidence/'reference-inputs.json', checks)
        raise ValueError('S5 input SHA differs')
    receipt = load(receipt_path)
    candidate = receipt['details']['candidate']
    if candidate['lock']['spec_sha'] != input_expected[raw_spec] or candidate['lock']['source_commit'] != '5fe76358596f66e955f005094e6f34ca525ab23d':
        raise ValueError('S5 candidate identity differs')
    scratch = Path(candidate['scratch'])
    job=load(old_job)
    upstream_packages = call([*sandbox(scratch),'--chdir','/home/abuild','--','/usr/bin/rpm','-qa',
                               '--qf','%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH} %{SHA256HEADER}\n'])
    installed=sorted(upstream_packages.splitlines())
    if installed != candidate['lock']['packages']:
        save(evidence/'installed-rpm-verification.json',dict(expected=candidate['lock']['packages'],actual=installed,passed=False))
        raise ValueError('S5 staged sysroot RPM header list differs')
    save(evidence/'installed-rpm-verification.json',dict(count=len(installed),packages=installed,passed=True))
    original_sources=scratch/'home/abuild/rpmbuild/SOURCES'
    shutil.copytree(original_sources,top/'SOURCES',copy_function=shutil.copy2)
    shutil.copy2(raw_spec,dest/'ffmpeg.raw.spec')
    source_hashes={p.name:{'original':sha(p),'staged':sha(top/'SOURCES'/p.name)}
                   for p in sorted(original_sources.iterdir()) if p.is_file()}
    if any(x['original'] != x['staged'] for x in source_hashes.values()) or source_hashes['pgo.profdata']['staged'] != input_expected[profile]:
        raise ValueError('S5 source export differs')
    for sub in ('BUILD','BUILDROOT','RPMS','SRPMS','SPECS'):
        (top/sub).mkdir()
    (dest/'var-tmp').mkdir()
    (dest/'tmp').mkdir()
    command_line=(scratch/'.build.command').read_text()
    if 'sudo' in command_line or 'profile_isa thumb' not in command_line or 'with_pgo 1' not in command_line:
        raise ValueError('unexpected S5 rpmbuild command')
    save(evidence/'reference-inputs.json',dict(inputs=checks,exported_sources=source_hashes,
             rpm_command=command_line,read_only_sysroot=str(scratch),rpm_packages=len(installed),
             raw_spec_sha256=candidate['lock']['spec_sha'],
             original_tool_sha256={f:sha(scratch/f) for f in ('.build.command','home/abuild/.rpmmacros','usr/bin/rpmbuild','emul/usr/bin/clang-22')}))
    (dest/'original-rpm-command.sh').write_text(command_line)
    stage('build-S5-REF')
    replay = [*sandbox(scratch),'--bind',str(top),'/home/abuild/rpmbuild',
              '--bind',str(dest/'var-tmp'),'/var/tmp','--bind',str(dest/'tmp'),'/tmp',
              '--chdir','/home/abuild','--','/bin/sh','-x','/.build.command']
    outcome = build.execute(replay,dest,root,dest/'execution',host=dict(build_start_mem_gib=10,shared_host_recovery=True),
                            workflow='m6-P-reference',stage='admission-D',invocation='S5-REF',resource_wait_seconds=7200)
    if outcome['status'] != 'success':
        raise ValueError(f"S5-REF build stopped: {outcome.get('error',outcome['status'])}")
    within_deadline()
    stage('compare-S5-recorded-outputs')
    result=compare_outputs(receipt,candidate,job)
    build_source=top/'BUILD/ffmpeg-8.0.1'
    settings=buildlock.make_settings((build_source/'ffbuild/config.mak').read_text())
    result['recorded_compile_settings_match']=settings==candidate['lock']['settings']
    result['warnings_logged']=[line for line in (dest/'execution/build.log').read_text(errors='replace').splitlines() if 'warning:' in line.lower()]
    result['reference_tree']=str(build_source.relative_to(root))
    result['reference_et_rel_count']=sum(p.is_file() for p in build_source.rglob('*.o'))
    save(evidence/'reference-comparison.json',result)
    print(json.dumps(result['totals']))
    if not result['passed']:
        raise ValueError('S5-REF recorded build output SHA mismatch')
    stage('S5-REF-verified')

if __name__=='__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        save(evidence/'stop.json', dict(stage=load(evidence/'progress.json')['stage'], stopped=str(exc)))
        raise
