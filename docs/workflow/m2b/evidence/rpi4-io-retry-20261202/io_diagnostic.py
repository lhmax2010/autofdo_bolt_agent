"""At admission and runtime pressure transitions, report process I/O deltas."""
import os
from pathlib import Path
import pwd
import re
import signal
import sys
import time

from afdo_wf.common import save


def process_sample(proc):
    rows = {}
    for item in proc.iterdir():
        if not item.name.isdecimal():
            continue
        try:
            total = (item/'io').read_text()
            counters = dict((key, int(value)) for key, value in
                            re.findall(r'^(read_bytes|write_bytes):\s+(\d+)$', total, re.M))
            if counters.keys() != {'read_bytes','write_bytes'}:
                continue
            fields = (item/'stat').read_text()
            session = int(fields.rsplit(')', 1)[1].split()[3])
            start = int(fields.rsplit(')', 1)[1].split()[19])
            uid = (item/'io').stat().st_uid
            name = fields[fields.index('(')+1:fields.rindex(')')]
        except (OSError, ValueError, IndexError):
            continue
        rows[(int(item.name), start)] = dict(name=name, uid=uid, session=session, **counters)
    return rows


def owners(proc, lock):
    try:
        st = lock.stat()
    except FileNotFoundError:
        return {}
    identity = (os.major(st.st_dev), os.minor(st.st_dev), st.st_ino)
    held = {}
    for line in (proc/'locks').read_text().splitlines():
        fields = line.split()
        if len(fields)!=8 or fields[1]!='FLOCK' or int(fields[4]) < 1:
            continue
        major,minor,inode = fields[5].split(':')
        if (int(major,16), int(minor,16), int(inode)) == identity:
            held[int(fields[4])] = fields[3]
    return held


def main(root, out):
    proc = Path('/proc')
    previous = process_sample(proc)
    start = time.monotonic()
    last_record = None
    last_level = 0
    history = []
    while True:
        time.sleep(10)
        current = process_sample(proc)
        now = time.monotonic()
        pressure = float(re.search(r'^full avg10=\S+ avg60=(\S+)',(proc/'pressure/io').read_text(),re.M)[1])
        level = 2 if pressure >= 70 else 1 if pressure >= 20 else 0
        if level and (last_record is None or level != last_level or now-last_record >= (50 if level == 2 else 240)):
            locks=owners(proc,root/'temp/host-gbs.lock')
            deltas=[]
            for identity in previous.keys() & current.keys():
                pid,_=identity
                before,after=previous[identity],current[identity]
                rd=after['read_bytes']-before['read_bytes']
                wr=after['write_bytes']-before['write_bytes']
                if rd+wr <= 0:
                    continue
                try:
                    user=pwd.getpwuid(after['uid']).pw_name
                except KeyError:
                    user=str(after['uid'])
                deltas.append(dict(pid=pid,user=user,session=after['session'],comm=after['name'],
                    gbs_or_rpmbuild=after['name'] in ('gbs','rpmbuild'),read_bytes=rd,write_bytes=wr,
                    host_gbs_lock=locks.get(pid)))
            top=sorted(deltas,key=lambda r:r['read_bytes']+r['write_bytes'],reverse=True)[:12]
            history.append(dict(utc_epoch=time.time(),window_seconds=now-start,full_avg60=pressure,
                                top=top,all_flock_holders=locks,visible_processes=len(current)))
            save(out,history)
            last_record=now
        last_level=level
        previous,start=current,now


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda sig, frame:sys.exit(0))
    main(*map(Path,sys.argv[1:3]))
