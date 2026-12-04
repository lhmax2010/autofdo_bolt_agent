"""Board-native L3 E, T and DEF first-fault collection with verified cleanup."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import re
import shlex
import signal
import subprocess
import struct
import sys
import tarfile
import time

from afdo_wf import host_build, layout_archive
from afdo_wf.common import StopRequested, json_load, require, save, sha256
from afdo_wf.transport import SDB

SERIAL = '192.168.108.26:26101'
PLAT_ID = '395733b9c917cb98309b39cc3ec379c03ac36b3f'
REMOTE = '/opt/afdo_agent/work/m6-a3-20261204'
TMP = '/tmp/m6-a3-20261204'
NAMES = ('libavcodec.so.62', 'libavformat.so.62', 'libavutil.so.60',
         'libavfilter.so.11', 'libswresample.so.6', 'libswscale.so.9')
PLAT = 'PLATFORM fault_around_bytes=4096 read_ahead_kb=128'
quote = shlex.quote


def interrupt(signum, frame):
    raise StopRequested(signum)


def build_id(text):
    raw = bytes.fromhex(text)
    idx = 0
    identities = []
    while idx+12 <= len(raw):
        name_length, length, kind = struct.unpack_from('<III', raw, idx)
        idx += 12
        name = raw[idx:idx+name_length].rstrip(b'\x00')
        idx += (name_length+3)&~3
        value = raw[idx:idx+length]
        idx += (length+3)&~3
        if name == b'GNU' and kind == 3:
            identities.append(value.hex())
    require(identities == [PLAT_ID], 'RPi4 kernel differs from PLAT', 'identity', 3)


def observe(board):
    q = lambda command: board.shell(command, True).strip()
    board_identity = board.identity()
    require(board_identity['arch'] == 'armv7l' and 'Raspberry Pi 4 Model B' in board_identity['model'],
            'RPi4 identity differs', 'identity', 3)
    build_id(q('od -An -tx1 -v /sys/kernel/notes'))
    require(q('od -An -tx1 -v /sys/firmware/devicetree/base/chosen/bootloader/tryboot').split() == ['00']*4,
            'RPi4 in tryboot rather than PLAT', 'identity', 3)
    return dict(identity=board_identity, uid=q('id -u'), boot_id=q('cat /proc/sys/kernel/random/boot_id'),
                govern=board.governors(), rpm_count=q('rpm -qa | wc -l'))


@contextmanager
def lease(root, result, name):
    lock = root/'temp/board-rpi4.lock'
    started = time.monotonic()
    with lock.open('a+') as stream:
        waits = []
        while True:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                elapsed = time.monotonic()-started
                waits.append(dict(time=time.time(),owner=host_build.observed_owner(stream)))
                save(result, dict(status='waiting',checks=waits))
                require(elapsed < 8*3600, 'RPi4 board lock timed out','lock-timeout',8)
                time.sleep(min(20,8*3600-elapsed))
                continue
            break
        import os
        record = dict(track='workflow',experiment='m6-a3-20261204',stage=name,pid=os.getpid(),
                      started=datetime.now(timezone.utc).isoformat())
        stream.seek(0)
        stream.truncate()
        stream.write(json.dumps(record)+'\n')
        stream.flush()
        os.fsync(stream.fileno())
        save(result, dict(status='held', owner=record, checks=waits))
        try:
            yield stream
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)
            save(result, dict(status='released', owner=record, checks=waits, ended=time.time()))


class Session:
    def __init__(self, root, local):
        self.root, self.local = root, local
        self.board = SDB(SERIAL, local/'sdb')
        self.owned = {}
        self.data = set()
        self.saved = []
        self.created = []
        self.baseline = None
        self.platform_verified = False

    def sh(self, command, timeout=45):
        return self.board.shell(command, False, timeout)

    def connect_if_needed(self):
        result = subprocess.run(['sdb','devices'], capture_output=True, text=True, timeout=15)
        timeline=[dict(argv=['sdb','devices'], status=result.returncode, output=result.stdout, error=result.stderr)]
        require(result.returncode==0, 'SDB device discovery failed','board-unreachable')
        online=any(fields[:2]==[SERIAL,'device'] for line in result.stdout.splitlines()
                   if len(fields:=line.split())>=2)
        if not online:
            for action in ('disconnect','connect'):
                argv=['sdb',action,SERIAL]
                value=subprocess.run(argv,capture_output=True,text=True,timeout=15)
                timeline.append(dict(argv=argv,status=value.returncode,output=value.stdout,error=value.stderr))
                save(self.local/'connections.json',timeline)
                if action=='connect':
                    require(value.returncode==0,'directed RPi4 SDB reconnect failed','board-unreachable')
        save(self.local/'connections.json',timeline)

    def register(self):
        save(self.local/'cleanup-journal.json', dict(owned=self.owned, generated=sorted(self.data),
             restored=self.saved, created=self.created, previous=self.baseline,
             platform_verified=self.platform_verified))

    def push(self, source, destination):
        require(destination.startswith((REMOTE+'/',TMP+'/')), 'L3 path outside session')
        require(destination not in self.owned, 'L3 duplicate push destination')
        digest = sha256(source)
        self.sh(f'test ! -e {quote(destination)} && test ! -L {quote(destination)}')
        self.owned[destination] = digest
        self.register()
        code, out, err = self.board.invoke(['push',str(source),destination],180)
        require(code == 0, 'L3 push failed: '+out+err)
        require(self.sh('sha256sum '+quote(destination)).split()[0] == digest, 'L3 push SHA mismatch')

    def collect(self, name, source, assignment):
        generated = f'{TMP}/{name}'
        script = f'{REMOTE}/{name}.sh'
        self.data.add(generated)
        self.register()
        self.push(source, script)
        text = self.sh(f'cd {REMOTE} && bash {script} {shlex.join(assignment)}',timeout=2400)
        (self.local/(name+'-stdout.txt')).write_text(text)
        self.pull_generated(generated)
        return text

    def archive_inventory(self, generated):
        listing = self.board.shell(f'cd {quote(generated)} && find . -mindepth 1 -printf "%y\\t%P\\t%l\\n"',True,60)
        hashes = self.board.shell(f'cd {quote(generated)} && find . -type f -exec sha256sum -- {{}} +',True,120)
        return layout_archive.inventory(listing,hashes)

    def pull_generated(self, generated):
        present = self.board.shell(f'test ! -d {quote(generated)} || printf present',True)
        if not present.strip():
            self.data.discard(generated)
            self.register()
            return
        expected=self.archive_inventory(generated)
        if not expected:
            self.sh(f'rmdir {quote(generated)}')
            self.data.discard(generated)
            self.register()
            return
        name = generated.rsplit('/',1)[1]
        archive = generated+'.tar'
        self.data.add(archive)
        self.register()
        self.sh(f'cd {quote(generated)} && test ! -e {quote(archive)} && tar -cf {quote(archive)} .',120)
        digest = self.board.shell('sha256sum '+quote(archive),True).split()[0]
        target = self.local/(name+'.tar')
        code,out,err = self.board.invoke(['pull',archive,str(target)],260)
        require(code == 0 and sha256(target) == digest, 'L3 generated archive pull failed: '+out+err)
        verified=layout_archive.verified_extract(target,self.local/name,expected)
        save(self.local/(name+'-verified-pull.json'),dict(archive_sha256=digest,members=verified))
        require(verified==self.archive_inventory(generated),'live recursive inventory changed after pull')
        self.sh(f'find {quote(generated)} -depth -delete && test "$(sha256sum {quote(archive)})" = "{digest}  {archive}" && rm -- {quote(archive)}')
        self.data.remove(archive)
        self.data.remove(generated)
        self.register()

    @contextmanager
    def opened(self):
        self.connect_if_needed()
        self.baseline=observe(self.board)
        require(self.baseline['uid']=='5001', 'L3 requires initial UID 5001')
        self.register()
        previous={sig:signal.signal(sig,interrupt) for sig in (signal.SIGINT,signal.SIGTERM)}
        try:
            self.board.root(True)
            self.sh('test "$(cat /sys/kernel/debug/fault_around_bytes)" = 4096 && '
                    'test "$(cat /sys/block/mmcblk0/queue/read_ahead_kb)" = 128 && '
                    'test "$(stat -f -c %T /tmp)" = tmpfs')
            self.platform_verified = True
            self.sh(f'test ! -e {TMP} && test ! -e {REMOTE}')
            for directory in (TMP,TMP+'/inputs',REMOTE):
                self.created.append(directory)
                self.register()
                self.sh('mkdir -m 700 '+directory)
            yield self
        finally:
            errors=[]
            try:
                for remote in sorted(self.data):
                    if not remote.endswith('.tar'):
                        try: self.pull_generated(remote)
                        except Exception as error: errors.append(str(error))
                for remote,digest in self.owned.items():
                    try:
                        self.sh(f'test ! -e {quote(remote)} || {{ test "$(sha256sum {quote(remote)})" = "{digest}  {remote}" && rm -- {quote(remote)}; }}')
                        self.saved.append(remote)
                    except Exception as error: errors.append(str(error))
                for directory in reversed(self.created):
                    try: self.sh(f'test ! -e {quote(directory)} || rmdir {quote(directory)}')
                    except Exception as error: errors.append(str(error))
                if self.platform_verified:
                    platform=self.sh('cat /sys/kernel/debug/fault_around_bytes; cat /sys/block/mmcblk0/queue/read_ahead_kb').split()
                    require(platform==['4096','128'], 'L3 platform restoration failed', 'recovery-required')
            finally:
                try:
                    if self.board.root_state(): self.board.root(False)
                    final=observe(self.board)
                    save(self.local/'final-state.json',dict(before=self.baseline,after=final,
                         pending=sorted(self.data),errors=errors,platform=platform if 'platform' in locals() else None))
                    require(not self.data and not errors and final==self.baseline, 'L3 collection cleanup unverified', 'recovery-required')
                finally:
                    for sig,handler in previous.items(): signal.signal(sig,handler)
