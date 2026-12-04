"""Replay the A-family private DSO placement and inode verification."""
from afdo_wf.common import require, save
from board_assets import NAMES, REMOTE


def place_replicas(session, local, manifests):
    inode_records={}
    filefrag=[]
    for relative,expected in manifests.items():
        if relative.rsplit('/',1)[1] not in NAMES[:3]:
            continue
        live=REMOTE+'/'+relative
        tmp=live+'.m6-placement'
        session.owned[tmp]=expected
        session.register()
        summary=session.sh(f'test ! -e {tmp} && fallocate -l "$(stat -c %s {live})" {tmp} && '
                           f'dd if={live} of={tmp} bs=64K conv=notrunc,fsync 2>/dev/null && '
                           f'test "$(sha256sum {tmp})" = "{expected}  {tmp}" && mv -f {tmp} {live} && '
                           f'test "$(sha256sum {live})" = "{expected}  {live}" && stat -c "%d:%i" {live}')
        require(summary.strip() not in inode_records,'L3 target deployment reused an inode')
        inode_records[summary.strip()]=relative
        filefrag.append(session.sh('/usr/sbin/filefrag '+live).strip())
    require(len(inode_records)==sum(relative.rsplit('/',1)[1] in NAMES[:3] for relative in manifests),
            'L3 extent receipt incomplete')
    (local/'place-layout-stdout.txt').write_text('\n'.join(filefrag)+'\n')
    save(local/'placement-inodes.json',inode_records)
