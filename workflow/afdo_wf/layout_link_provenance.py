"""Prove the origin of recorded switches brought into a collector by glibc."""

import re
import shlex
import subprocess
from pathlib import Path

from .common import require, sha256


COLLECTOR_ROLES = frozenset({'C_U', 'C_E', 'C_A', 'P_E', 'T_PGOGEN', 'P1_PGOGEN'})
ARCHIVE_PATH = '/usr/lib/libc_nonshared.a'


def freeze_archive(repo, manifest, installed, destination):
    """Recover the archive independently from the already frozen RPM."""
    candidates = [row for row in manifest
                  if re.fullmatch(r'glibc-devel-[^/]+[.]armv7l[.]rpm', row['path'])]
    require(len(candidates) == 1, 'need exactly one frozen armv7l glibc-devel RPM')
    row = candidates[0]
    rpm = Path(repo)/row['path']
    require(sha256(rpm) == row['sha256'], 'frozen glibc-devel RPM SHA mismatch')
    destination = Path(destination)
    with destination.open('xb') as output, subprocess.Popen(
            ['rpm2cpio', str(rpm)], stdout=subprocess.PIPE) as source:
        extract = subprocess.run(['cpio', '-i', '--quiet', '--to-stdout', '.'+ARCHIVE_PATH],
                                 stdin=source.stdout, stdout=output, capture_output=False)
        source.stdout.close()
        require(source.wait() == extract.returncode == 0, 'frozen glibc archive extraction failed')
    require(destination.stat().st_size > 0, 'frozen glibc archive is empty')
    digest = sha256(destination)
    require(sha256(installed) == digest, 'installed libc_nonshared.a differs from frozen glibc-devel RPM')
    return dict(rpm=rpm.name, rpm_sha256=row['sha256'], archive_sha256=digest)


def member_switches(output):
    """Read the exact switch vectors in GNU readelf's archive dump."""
    records = {}
    member = None
    for line in output.splitlines():
        if line.startswith('File: '):
            match = re.fullmatch(r'File: .*[(]([^()]+)[)]', line)
            require(match is not None, 'malformed readelf archive member')
            member = match[1]
            require(member not in records, 'ambiguous archive member name: '+member)
            records[member] = []
        row = re.match(r'^\s*\[\s*[0-9a-fA-F]+\]\s+(.*)', line)
        if row:
            require(member is not None, 'recorded switches lack an archive member')
            records[member].append(tuple(shlex.split(row[1])))
    require(records, 'archive member provenance is empty')
    return records


def extracted_members(output, members):
    """Keep only LLD evidence naming the exact installed glibc archive."""
    lines = output.splitlines()
    require(lines and lines[0] == 'reference\textracted\tsymbol', 'invalid --why-extract header')
    prefix = ARCHIVE_PATH+'('
    results = []
    for line in lines[1:]:
        cols = line.split('\t')
        require(len(cols) == 3 and all(cols), 'malformed --why-extract record')
        reference, extracted, symbol = cols
        if not extracted.startswith(prefix):
            continue
        require(extracted.endswith(')'), 'malformed glibc extraction record')
        member = extracted[len(prefix):-1]
        require(member in members, 'unknown extracted glibc member: '+member)
        results.append(dict(member=member, reference=reference, symbol=symbol))
    return results


def collector_commands(lock, role, archive, identity, why_files):
    """Filter only exact records from members actually extracted for this DSO."""
    require(role in COLLECTOR_ROLES, 'glibc provenance exception is collector-only')
    archive = Path(archive)
    require(sha256(archive) == identity['archive_sha256'], 'frozen archive changed')
    read = subprocess.run(['readelf', '-p', '.GCC.command.line', str(archive)],
                          capture_output=True, text=True, check=True)
    members = member_switches(read.stdout)
    require(lock['commands'].keys() == why_files.keys(), 'incomplete DSO extraction evidence')
    commands = {}
    providers = {}
    for dso, rows in lock['commands'].items():
        path = Path(why_files[dso])
        extracted = extracted_members(path.read_text(), members)
        selected = {event['member'] for event in extracted}
        by_command = {}
        for member in selected:
            for argv in members[member]:
                by_command.setdefault(argv, []).append(member)
        retained = [row for row in rows if tuple(row) not in by_command]
        require(retained, 'no package compile command remains: '+dso)
        commands[dso] = retained
        providers[dso] = dict(why_extract_sha256=sha256(path), extracted=extracted,
            excluded=[dict(argv=list(argv), extracted_members=sorted(candidates))
                      for argv,candidates in sorted(by_command.items()) if list(argv) in rows])
    return {**lock, 'commands':commands}, dict(role=role, frozen=identity, dsos=providers)
