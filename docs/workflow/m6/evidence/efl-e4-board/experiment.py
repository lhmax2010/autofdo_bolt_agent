from pathlib import Path
import time
if __name__ == '__main__':
    state_dir = Path(__file__).resolve().parents[1] / 'state'
    while not all((state_dir / name).exists() for name in ('retry-registration-readback.json', 'retry-ready.json')):
        time.sleep(5)
from stage import *
from transport_retry import RetryLimit
def tidy(b):
    for own in sorted((D/'board').glob('*/ownership.json')):
        term=own.parent/'terminal-board.json'
        if term.exists() and load(term)['removed']:continue
        rec=load(own)
        if rec['boot']!=b.boot:raise Stop('orphan installation boot mismatch')
        b.path=rec['path'];b.ino=rec['owner_dev_inode'];b.opening=rec['opening'];b.local=own.parent
        b.close()
def main():
    if (STATE/'identity-stop.json').exists():raise Stop('serial gate failed')
    b=Board.__new__(Board);b.boot=b.identity()
    if (STATE/'open.json').exists():
        if load(STATE/'open.json')['boot']!=b.boot:raise Stop('boot changed during resume')
    else:write(STATE/'open.json',dict(at=now(),serial=SERIAL,boot=b.boot,capacity=b.space(False)))
    tidy(b);b.space()
    if sys.argv[1:]==['cleanup-only'] or (STATE/'supervisor-stop.json').is_file():raise Stop('consecutive controller exceptions')
    schedule=load(T/'efl-e4-20261208/publication/evidence/lld-bp-mapping-symbol/schedule.json')
    qualify();sc=load(STATE/'qual.json')
    if set(sc['windows'])!=set(schedule['train']+schedule['hold']):raise Stop('scene gate mismatch')
    for cycle in range(1,7):
        specs=[s for s in schedule['schedule'] if s['cycle']==cycle];assert len(specs)==4
        if all((STATE/'formal'/f"{r['block']:02}.json").exists() for r in specs):
            for r in specs:getrows(STATE/'formal'/f"{r['block']:02}.json")
            continue
        installation=ARMS if specs[0]['placement']==1 else list(reversed(ARMS))
        with setup(f'c{cycle}-'+attempt_id(),[(a,a) for a in installation]) as b:
            if not (STATE/'formal-start.json').exists():
                write(STATE/'formal-start.json',dict(at=now(),block=specs[0]['block']))
            for r in specs:block_receipt('formal',cycle,r['block'],b,r['order'],sc)
    write(STATE/'outcome.json',dict(status='complete',at=now(),reason='all 24 blocks verified'))
if __name__=='__main__':
    try:
        check_listener(bind=True)
        probe = Board.__new__(Board)
        retry_state.reconcile()
        while True:
            retry_state.recover(probe.connect_registered, probe.verify_serial)
            try:
                main()
                break
            except TransportIncident as exc:
                retry_state.incident(exc)
    except (Stop, RetryLimit) as exc:
        write(STATE/'outcome.json',dict(status='stopped',at=now(),reason=str(exc)))
