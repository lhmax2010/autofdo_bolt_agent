"""Capacity checks and scratch media for one live board operation at a time."""
from contextlib import contextmanager
from pathlib import Path
import uuid

from .common import require, save, sha256
from .transport import media_path, q


def allocated(size):
    return ((size+4095)//4096)*4096


def capacity(transport, remote, components, receipt, actual=None):
    free = int(transport.shell("df -Pk "+q(remote)+" | awk 'END {print $4}'", True))*1024
    size = sum(components.values())
    needed = (11*size+9)//10
    record = dict(path=remote, available_bytes=free, planned_bytes=size,
                  components=components, required_bytes=needed, passed=free>=needed)
    if actual is not None:
        record['actual_bytes'] = actual
    save(receipt, record)
    require(record['passed'], 'board space gate failed: '+str(receipt))
    return record


@contextmanager
def media(runner, item, out):
    t = runner.transport
    src = Path(runner.job['media'][item['id']])
    require(sha256(src) == item['sha256'], 'media source SHA mismatch', 'identity', 3)
    name = Path(item['path']).name
    parent = '/tmp/afdo_probe'
    directory = parent+'/workflow-'+runner.job['experiment']+'-'+uuid.uuid4().hex
    target = directory+'/'+name
    media_path(target)
    t.shell('test "$(stat -f -c %T /tmp)" = tmpfs && test ! -L '+q(parent)
            +' && test -d '+q(parent)+' && test ! -e '+q(directory)+' && test ! -L '+q(directory), True)
    receipt = out.with_suffix('.space.json')
    capacity(t, parent, {'media': allocated(src.stat().st_size), 'directory': 4096}, receipt)
    action = dict(kind='tmpfs_media', directory=directory, remote=target, sha256=item['sha256'])
    runner.cleanup.register(action)
    t.shell('mkdir -m 700 -- '+q(directory))
    try:
        t.push_media(src, target)
        yield {**item, 'path': target}
    finally:
        t.undo(action)
        runner.cleanup.data['cleanup_pending'].remove(action)
        save(runner.cleanup.path, runner.cleanup.data)
