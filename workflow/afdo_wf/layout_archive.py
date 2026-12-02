"""Verified archival of a board-generated tree, including hidden entries."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile

from .common import require


def relative(name):
    path = PurePosixPath(name)
    require(path.parts and not path.is_absolute() and '..' not in path.parts,
            'unsafe collected member: ' + name)
    return path.as_posix()


def inventory(entries, hashes):
    """Combine the board's recursive type/target listing and regular-file hashes."""
    digests = {}
    for line in hashes.splitlines():
        digest, name = line.split('  ', 1)
        name = relative(name)
        require(re.fullmatch('[0-9a-f]{64}', digest) is not None and name not in digests,
                'invalid or duplicate collected SHA')
        digests[name] = digest
    observed = {}
    for line in entries.splitlines():
        kind, name, target = line.split('\t', 2)
        name = relative(name)
        require(kind in ('f', 'd', 'l') and name not in observed, 'unexpected collected member type')
        require((kind == 'f') == (name in digests), 'collected member SHA set differs')
        item = {'type': kind}
        if kind == 'f':
            item['sha256'] = digests.pop(name)
        elif kind == 'l':
            item['target'] = target
        observed[name] = item
    require(not digests, 'unlisted collected file SHA')
    return observed


def verified_extract(archive, destination, expected):
    """Check all members, saving symlink targets as evidence without resolving them."""
    destination = Path(destination)
    destination.mkdir()
    verified = {}
    with tarfile.open(archive) as tar:
        for entry in tar:
            if entry.name in ('.', './'):
                require(entry.isdir(), 'invalid collection archive root')
                continue
            name = relative(entry.name)
            require(name in expected and name not in verified, 'unexpected or duplicate archived member')
            item = expected[name]
            target = destination / name
            if entry.isdir():
                observed = {'type': 'd'}
                target.mkdir(parents=True, exist_ok=True)
            elif entry.issym():
                observed = {'type': 'l', 'target': entry.linkname}
            else:
                require(entry.isfile() or entry.islnk(), 'unsupported archive member type')
                if entry.islnk():
                    hardlink = relative(entry.linkname)
                    require(expected.get(hardlink, {}).get('type') == 'f', 'invalid archived hard link')
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(entry) as source, target.open('xb') as output:
                    shutil.copyfileobj(source, output)
                with target.open('rb') as output:
                    digest = hashlib.file_digest(output, 'sha256').hexdigest()
                observed = {'type': 'f', 'sha256': digest}
            require(item == observed, 'collected entry failed SHA or identity verification: ' + name)
            verified[name] = observed
    require(verified == expected, 'collected archive inventory is incomplete')
    return verified
