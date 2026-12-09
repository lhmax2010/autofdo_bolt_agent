from pathlib import Path
import sys,os,time,fcntl,subprocess,traceback
n=Path(__file__).resolve().parent;k=n.parent
sys.path.insert(0,str(k/'dec07-kernel'))
import shared as sh
stage='等待 E4 交还'
sh.beat(n,lambda:stage)
a=k/'k4c-dec09-overlap';b=k/'k5b-dec09-overlap'
def run(d,script,fd):
    global stage
    stage=f'{d.name} 运行中'
    subprocess.run([sys.executable,'-Bu',str(d/script)],env={**os.environ,'BOARD_LEASE_FD':str(fd.fileno())},pass_fds=(fd.fileno(),),check=True)
    return sh.read(d/'terminal.json')
def hold(reason):
    global stage
    stage='RECOVERY_REQUIRED'
    sh.write(n/'terminal.json',dict(status=stage,at=sh.now(),reason=reason,board_lock=True))
    while True:time.sleep(30)
def main():
    global stage
    assert (sh.H/'42-53-55-overlap-dec09-readback.json').exists()
    e=sh.R/'temp/efl-e4-board-20261208/state';prior=k/'k4c-dec09-reconnected'
    assert sh.read(prior/'terminal.json')['recovery'] is None and sh.read(prior/'handoff-platform/passed.json')['platform']['uid']==5001
    while not (e/'released.json').exists():time.sleep(15)
    stage='等待 RPi4 独占锁'
    with (sh.R/'temp/board-rpi4.lock').open('rb') as fd:
        fcntl.flock(fd,fcntl.LOCK_EX)
        sh.write(n/'board-lock.json',dict(time=sh.now(),pid=os.getpid(),e4_release=sh.read(e/'released.json')))
        try:
            result=run(a,'run_after_notice.py',fd)
            if result['lock_held'] or not (a/'phase-handoff.json').exists():hold(str(result))
            if not (sh.H/'51-dec09-overlap-readback.json').exists():raise RuntimeError('K4c report readback pending')
            assert sh.read(k/'k5a-dec08-evening/terminal.json')['status']=='complete'
            result=run(b,'campaign_after_notice.py',fd)
            if result.get('lock_held') or not (b/'phase-handoff.json').exists():hold(str(result))
            assert (sh.H/'54-dec09-overlap-readback.json').exists() and (b/'handoff/passed.json').exists()
        except BaseException as ex:
            traceback.print_exc();hold(repr(ex))
        fcntl.flock(fd,fcntl.LOCK_UN)
    stage='已释放板锁'
    release=dict(time=sh.now(),pid=os.getpid(),available_to='M6 E4',K4c=sh.read(a/'terminal.json'),K5b=sh.read(b/'terminal.json'))
    sh.write(n/'release.json',release);sh.write(b/'release.json',release)
    f='54_k5b_results.md';content=(sh.W/sh.D/f).read_bytes().rstrip()+('\n\n板锁已于 '+release['time']+' 释放，可以交接给 M6 E4。\n').encode()
    sh.publish('54-overlap-final-release',{f:content,'evidence/54-k5b-dec09-overlap/release.json':(n/'release.json').read_bytes()},'Verify final platform handoff and release the board lease')
    sh.write(n/'terminal.json',dict(status='complete',time=sh.now(),release=release))
if __name__=='__main__':main()
