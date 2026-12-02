"""Seal and replay one LLD reproduction bundle per launched-layout DSO."""

import argparse
import difflib
import json
from pathlib import Path, PurePosixPath
import shlex
import shutil
import subprocess
import tarfile

from .common import require, save, sha256


def without_flags(items, declared):
    """Remove exact declared token sequences, including paired Clang switches."""
    result = []
    i = 0
    while i < len(items):
        removed = next((len(flag) for flag in declared if tuple(items[i:i + len(flag)]) == flag), 0)
        if removed:
            i += removed
        else:
            result.append(items[i])
            i += 1
    return result


def config_lines(path, declared):
    normalized = []
    for row in Path(path).read_text().splitlines(keepends=True):
        key, separator, value = row.rstrip('\n').partition('=')
        if row.startswith('#define FFMPEG_CONFIGURATION '):
            key = '#define FFMPEG_CONFIGURATION'
            value = json.loads(row[len(key):].strip())
        if key in ('FFMPEG_CONFIGURATION', '#define FFMPEG_CONFIGURATION'):
            args = []
            for arg in shlex.split(value):
                option, _, flags = arg.partition('=')
                if option in ('--extra-cflags', '--extra-ldflags'):
                    arg = option + '=' + shlex.join(without_flags(shlex.split(flags), declared))
                args.append(arg)
            normalized.append(key + '=' + shlex.join(args) + '\n')
        elif separator and key in ('CFLAGS', 'ASFLAGS', 'LDFLAGS', 'CXXFLAGS'):
            normalized.append(key + '=' + shlex.join(without_flags(shlex.split(value), declared)) + '\n')
        else:
            normalized.append(row)
    return normalized


def compare_configuration(baseline, candidate, declared=()):
    """Accept only the declared additions in configure's explicit flag fields."""
    declared = tuple(tuple(flag) for flag in declared)
    require(all(declared), 'empty declared configuration option')
    results = {}
    for file in ('config.h', 'ffbuild/config.mak'):
        left, right = Path(baseline)/file, Path(candidate)/file
        before, after = config_lines(left, ()), config_lines(right, declared)
        difference = ''.join(difflib.unified_diff(before, after, fromfile='BASE/'+file, tofile='candidate/'+file))
        results[file] = dict(base_sha256=sha256(left), candidate_sha256=sha256(right), difference=difference)
    return dict(passed=not any(row['difference'] for row in results.values()), files=results)


def extract_bundle(bundle, destination):
    roots = set()
    files = {}
    with tarfile.open(bundle, 'r:*') as archive:
        for member in archive:
            name = PurePosixPath(member.name)
            require(name.parts and not name.is_absolute() and '..' not in name.parts,
                    'invalid LLD reproduction member: '+member.name)
            roots.add(name.parts[0])
            path = destination.joinpath(*name.parts)
            if member.isdir():
                path.mkdir(parents=True, exist_ok=True)
                continue
            require(member.isfile() and len(name.parts) > 1, 'LLD reproduction requires plain files')
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as source, path.open('xb') as target:
                shutil.copyfileobj(source, target)
            files[name.as_posix()] = sha256(path)
    require(len(roots) == 1, 'unexpected LLD reproduction root count')
    root = destination / roots.pop()
    require((root/'response.txt').is_file() and (root/'version.txt').is_file(),
            'LLD reproduction arguments or version missing')
    return root, files


def seal(bundle, destination, *, family, provider, linker, compiled_profile=None):
    """Freeze the original response and every bundled input in its exact path."""
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    root, members = extract_bundle(bundle, destination)
    archives = {}
    for file in members:
        path = destination/file
        if path.suffix == '.a':
            archives[file] = subprocess.check_output(['ar','t',str(path)], text=True).splitlines()
    profile = None
    if compiled_profile is not None:
        target = destination/'compile.profile'
        shutil.copyfile(compiled_profile, target)
        profile = sha256(target)
    receipt = dict(family=family, provider=provider, reproduction_sha256=sha256(bundle),
                   root=root.name, members=members, archive_member_order=archives,
                   compile_profile_sha256=profile, linker_sha256=sha256(linker),
                   linker_version=(root/'version.txt').read_text().strip())
    save(destination/'sealed.json', receipt)
    return receipt


def replay(destination, linker, output, *, launcher=(), orderfile=None, temporal_profile=None, nocg=False):
    """Replay a sealed LLD response with only explicitly requested sort options."""
    destination, output = Path(destination).resolve(), Path(output).resolve()
    receipt = json.loads((destination/'sealed.json').read_text())
    root = destination/receipt['root']
    options = []
    ordered_inputs = {}
    require(not (orderfile and temporal_profile), 'a replay takes one source of startup order')
    require(sha256(linker) == receipt['linker_sha256'], 'relink linker SHA mismatch')
    for name, digest in receipt['members'].items():
        require(sha256(destination/name) == digest, 'relink input SHA mismatch: '+name)
    if receipt['compile_profile_sha256'] is not None:
        require(sha256(destination/'compile.profile') == receipt['compile_profile_sha256'],
                'relink compile profile SHA mismatch')
    scratch = root/'m6-relink'
    scratch.mkdir(exist_ok=True)
    for source, name, option in ((orderfile,'symbols.order','--symbol-ordering-file='),
                                 (temporal_profile,'startup.profdata','--irpgo-profile=')):
        if source is not None:
            path = scratch/name
            shutil.copyfile(source,path)
            options.append(option + path.relative_to(root).as_posix())
            ordered_inputs[name] = sha256(path)
    if temporal_profile is not None:
        options += ['--bp-startup-sort=function','--verbose-bp-section-orderer']
    if nocg:
        options.append('--call-graph-profile-sort=none')
    require(not output.exists(), 'relink output already exists')
    response = root/'response.txt'
    diagnostics = ['--why-extract='] if '--why-extract' in response.read_text() else []
    args = [*map(str,launcher),str(linker),'@response.txt',*diagnostics,*options,'-o',str(output)]
    result = subprocess.run(args,cwd=root,capture_output=True,text=True)
    record = dict(options=options, sorting_input_sha256=ordered_inputs, argv=args,
                  response_sha256=sha256(root/'response.txt'), output=str(output), exit_code=result.returncode,
                  stdout=result.stdout,stderr=result.stderr,compile_profile_sha256=receipt['compile_profile_sha256'])
    if result.returncode == 0:
        record['output_sha256'] = sha256(output)
    save(output.with_suffix(output.suffix+'.json'),record)
    require(result.returncode == 0, 'LLD replay failed: '+str(output))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='operation',required=True)
    freezing = commands.add_parser('seal')
    freezing.add_argument('--bundle',type=Path,required=True)
    freezing.add_argument('--family',required=True)
    freezing.add_argument('--provider',required=True)
    freezing.add_argument('--compile-profile',type=Path)
    linking = commands.add_parser('replay')
    linking.add_argument('--output',type=Path,required=True)
    linking.add_argument('--launcher-arg',action='append',default=[])
    linking.add_argument('--orderfile',type=Path)
    linking.add_argument('--temporal-profile',type=Path)
    linking.add_argument('--nocg',action='store_true')
    for command in (freezing, linking):
        command.add_argument('--sealed',type=Path,required=True)
        command.add_argument('--linker',type=Path,required=True)
    args = parser.parse_args()
    if args.operation == 'seal':
        seal(args.bundle,args.sealed,family=args.family,provider=args.provider,
             linker=args.linker,compiled_profile=args.compile_profile)
    else:
        replay(args.sealed,args.linker,args.output,launcher=args.launcher_arg,
               orderfile=args.orderfile,temporal_profile=args.temporal_profile,nocg=args.nocg)


if __name__ == '__main__':
    main()
