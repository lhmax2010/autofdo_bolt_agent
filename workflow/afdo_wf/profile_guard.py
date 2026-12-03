"""Guard FFmpeg profile builds without changing the frozen spec or configure flags."""
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
import re
import shutil

from .common import require, sha256

REPAIR = re.compile(r'\bWF_PROFILE_REPAIR (\S+\.o) (llvm\.\S+) (-fno-builtin-[a-z0-9]+)$', re.M)
ANCHOR = b'include ffbuild/config.mak\n'
OVERLAY = b'''
WF_ORIGINAL_CC := $(CC)
WF_ORIGINAL_CXX := $(CXX)
WF_ORIGINAL_LD := $(LD)
override CC = sh ./ffbuild/wf-profile-link-guard.sh compile WF_POLICY $(WF_ORIGINAL_CC)
override CXX = sh ./ffbuild/wf-profile-link-guard.sh compile WF_POLICY $(WF_ORIGINAL_CXX)
override LD = sh ./ffbuild/wf-profile-link-guard.sh link $(WF_ORIGINAL_LD)
ifneq ($(origin M6_RAW_LD),undefined)
WF_ORIGINAL_M6_LD := $(M6_RAW_LD)
override M6_RAW_LD = sh ./ffbuild/wf-profile-link-guard.sh link $(WF_ORIGINAL_M6_LD)
endif
'''


@contextmanager
def staged(source, script, policy='check'):
    """Make GBS export the guard in this build only and restore the checkout."""
    source, script = Path(source), Path(script)
    require(policy in {'check', 'repair'}, 'invalid profile link guard policy')
    makefile = source/'Makefile'
    guard = source/'ffbuild/wf-profile-link-guard.sh'
    original = makefile.read_bytes()
    require(original.count(ANCHOR) == 1 and not guard.exists() and not guard.is_symlink(),
            'unexpected profile guard source layout')
    evidence = dict(policy=policy, script_sha256=sha256(script), original_makefile_sha256=sha256(makefile))
    try:
        shutil.copyfile(script, guard)
        makefile.write_bytes(original.replace(ANCHOR, ANCHOR+OVERLAY.replace(b'WF_POLICY', policy.encode())))
        evidence['guarded_makefile_sha256'] = sha256(makefile)
        yield evidence
    finally:
        makefile.write_bytes(original)
        guard.unlink(missing_ok=True)


def receipt(build_source, log, evidence):
    root = Path(build_source)
    for name, field in [('Makefile', 'guarded_makefile_sha256'),
                        ('ffbuild/wf-profile-link-guard.sh', 'script_sha256')]:
        require(sha256(root/name) == evidence[field], 'profile guard was not exported intact')
    repairs = {}
    for obj, symbol, option in REPAIR.findall(log):
        path = PurePosixPath(obj)
        require(not path.is_absolute() and '..' not in path.parts and (root/obj).is_file(),
                'profile repair object is missing or invalid')
        item = repairs.setdefault(obj, dict(symbols={}, sha256=sha256(root/obj)))
        item['symbols'][symbol] = option
    require(evidence['policy'] == 'repair' or not repairs, 'profile repair was not authorized')
    return {**evidence, 'repairs': repairs}


def declared_command_rows(lock):
    """Remove each exception from only the compile command for its sealed object."""
    repairs = lock.get('profile_link_guard', {}).get('repairs', {})
    if not repairs:
        return lock
    commands = {}
    for target, rows in lock['commands'].items():
        commands[target] = []
        for row in rows:
            output = row[row.index('-o')+1] if '-o' in row and row.index('-o')+1 < len(row) else None
            if output in repairs:
                options = set(repairs[output]['symbols'].values())
                require(options <= set(row), 'missing recorded per-object profile repair: '+output)
                row = [arg for arg in row if arg not in options]
            commands[target].append(row)
    # Non-target libraries can also be repaired. Their individual object hashes and
    # successful diagnostics are preserved by receipt() even without target rows.
    return {**lock, 'commands': commands}
