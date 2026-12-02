"""Reconcile only the L3 collection cache and SHA-verified archive."""
import hashlib
from pathlib import Path, PurePosixPath
import shlex
import sys
import tarfile

from afdo_wf.common import json_load, require, save, sha256
from afdo_wf.transport import SDB
from board_collection import lease, observe, SERIAL, REMOTE, TMP


def reconcile(root, run):
    original = json_load(run/'final-state.json')
    collection = json_load(run/'collect-l3-verified-pull.json')
    tree = TMP+'/collect-l3'
    listed = TMP+'/collect-l3.tar'
    mirror = TMP+'/cleanup-perf-cache.tar'
    local = run/'cleanup-perf-cache.tar'
    quote = shlex.quote
    require(set(original['pending'])=={tree,listed}, 'unexpected cleanup ownership')
    require(sha256(run/'collect-l3.tar')==collection['archive_sha256'], 'verified collection archive changed')
    with lease(root,run/'post-stop-reconciliation-lock.json','reconcile-only'):
        board=SDB(SERIAL,run/'post-stop-reconciliation-sdb')
        base=original['before']
        require(observe(board)==base,'RPi4 identity changed before cleanup')
        save(run/'post-stop-reconciliation-journal.json',
             dict(stage='journaled',pending=[tree,listed,mirror],board=base))
        board.root(True)
        try:
            def inventory():
                skeletal=board.shell(f'cd {tree} && find . -mindepth 1 -printf "%y\\t%P\\t%l\\n"',True,40)
                hashes=board.shell(f'cd {tree} && find . -type f -exec sha256sum -- {{}} +',True,75)
                files={}
                for line in hashes.splitlines():
                    digest,name=line.split('  ',1)
                    files[name.removeprefix('./')]=digest
                evidence={}
                for row in skeletal.splitlines():
                    kind,name,target=row.split('\t',2)
                    safe=PurePosixPath(name)
                    require(safe.parts and safe.parts[0]=='.debug' and '..' not in safe.parts and
                            kind in ('f','d','l') and name not in evidence, 'unexpected residual cache member')
                    evidence[name]=dict(type=kind,target=target)
                    if kind=='f':
                        evidence[name]['sha256']=files.pop(name)
                require(not files and evidence,'residual manifest incomplete')
                return evidence

            require(not board.shell(f'test ! -e {REMOTE}; printf "collection-owned\\n"',True).strip()
                    == '', 'cleanup transport returned no evidence')
            board.shell(f'test ! -e {REMOTE} && test ! -L {REMOTE}',True)
            observed=inventory()
            require(board.shell(f'sha256sum {listed}',True).split()[0]==collection['archive_sha256'],
                    'remote collected archive differs')
            board.shell(f'test ! -e {mirror} && tar -cf {mirror} -C {TMP} collect-l3',False,90)
            digest=board.shell(f'sha256sum {mirror}',True).split()[0]
            rc, stdout, stderr=board.invoke(['pull',mirror,str(local)],220)
            require(rc==0 and sha256(local)==digest,'cleanup cache pull SHA failed: '+stdout+stderr)
            seen={}
            with tarfile.open(local) as tar:
                for item in tar.getmembers():
                    name=PurePosixPath(item.name)
                    require(name.parts[0]=='collect-l3' and '..' not in name.parts,
                            'unsafe residual archive member')
                    if len(name.parts)==1:
                        require(item.isdir(),'invalid archived cache root')
                        continue
                    relative=PurePosixPath(*name.parts[1:]).as_posix()
                    require(relative in observed and relative not in seen,'unlisted residual archive member')
                    previous=observed[relative]
                    if item.isdir(): row=dict(type='d',target='')
                    elif item.issym(): row=dict(type='l',target=item.linkname)
                    else:
                        require(item.isfile() or item.islnk(),'unexpected residual tar member kind')
                        if item.islnk():
                            target=PurePosixPath(item.linkname)
                            require(target.parts[0]=='collect-l3' and '..' not in target.parts,'untrusted hardlink target')
                        with tar.extractfile(item) as stream:
                            row=dict(type='f',target='',sha256=hashlib.file_digest(stream,'sha256').hexdigest())
                    require(previous==row,'residual archive contents differ')
                    seen[relative]=row
            require(seen==observed==inventory(),'residual cache changed after verified pull')
            verified=run/'post-stop-cache-verified-pull.json'
            save(verified,dict(archive_sha256=digest,archive_bytes=local.stat().st_size,
                               members=seen,original_archive_sha256=collection['archive_sha256']))
            board.shell(f"find {quote(tree)} -depth -delete && "
                        f'test "$(sha256sum {listed})" = "{collection["archive_sha256"]}  {listed}" && rm -- {listed} && '
                        f'test "$(sha256sum {mirror})" = "{digest}  {mirror}" && rm -- {mirror} && rmdir {TMP}',False,45)
            board.shell(f'test ! -e {REMOTE} && test ! -e {TMP}',True)
            platform=board.shell('cat /sys/kernel/debug/fault_around_bytes; cat /sys/block/mmcblk0/queue/read_ahead_kb',True).split()
            require(platform==['4096','128'],'platform settings differ during cleanup')
        finally:
            if board.root_state(): board.root(False)
        after=observe(board)
        require(after==base,'board state differs after reconciliation')
        save(run/'post-stop-reconciliation.json',dict(status='complete',before=base,after=after,
             cleanup_pending=[],platform=platform,deleted=[tree,listed,mirror,TMP],
             pull_receipt_sha256=sha256(verified),directory_checks_passed=True))


if __name__=='__main__':
    reconcile(*map(Path,sys.argv[1:3]))
