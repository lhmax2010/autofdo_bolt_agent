"""Persist the E4 SDB retry budget separately from process-exit retries."""
import re
import time
from config import D, load, now, progress, write

class TransportIncident(Exception):
    def __init__(self, kind, detail):
        self.kind = kind
        super().__init__(detail)

class RetryLimit(Exception):
    pass

# SDB diagnostics start a line. A remote command may legitimately mention a
# missing *file*, which is an oracle/command failure, not a missing device.
MISSING = re.compile(rb"(?im)^\s*(?:(?:sdb:\s*)?(?:error:\s*)?)"
                     rb"(?:(?:target|device)(?:\s+'[^'\r\n]+')?\s+(?:not found|offline|disconnected)|"
                     rb"no devices? (?:found|attached)|transport (?:closed|disconnected)|"
                     rb"connection (?:closed|reset by peer)|device is offline)\b")

class RetryState:
    def __init__(self, directory, clock=time.time, sleep=time.sleep):
        self.directory = directory
        self.file = directory / 'transport-retries.json'
        self.clock = clock
        self.sleep = sleep
        self.data = load(self.file) if self.file.exists() else dict(
            active_block=None, invalid_block=None, pending=None, consecutive=0,
            technical_retries=0, stopped=None, events=[])

    def save(self):
        write(self.file, self.data)

    def sealed(self, block):
        return (self.directory / 'formal' / f'{block:02}.json').is_file()

    def reconcile(self):
        for key in ('active_block', 'invalid_block'):
            block = self.data[key]
            if block is not None and self.sealed(block):
                self.complete_block(block)

    def start_block(self, block):
        self.data['active_block'] = block
        self.save()

    def complete_block(self, block):
        if block in (self.data['active_block'], self.data['invalid_block']):
            self.data.update(active_block=None, invalid_block=None, consecutive=0)
            self.save()

    def incident(self, exc, *, retry=False):
        data = self.data
        active = data['active_block']
        if active is not None:
            data['invalid_block'] = active
        if active is not None or retry or exc.kind == 'identity':
            data['consecutive'] += 1
        data['events'].append(dict(at=now(), event=exc.kind, detail=str(exc),
                                   retry=retry, invalidated_block=active, consecutive=data['consecutive']))
        data['active_block'] = None
        if data['consecutive'] >= 2:
            data['stopped'] = '连续两次连接核验异常或区块中断：' + str(exc)
            data['pending'] = None
        else:
            data['pending'] = dict(due=self.clock()+300, connect=exc.kind!='identity')
        self.save()

    def recover(self, connect, serial):
        while self.data['pending']:
            pending = self.data['pending']
            progress('waiting five minutes for directed SDB retry', block=self.data['invalid_block'])
            while (remaining := pending['due']-self.clock()) > 0:
                self.sleep(min(remaining, 60))
            try:
                if pending['connect']:
                    connect()
                serial()
            except TransportIncident as exc:
                self.incident(exc, retry=True)
            else:
                data = self.data
                data['technical_retries'] += 1
                data['consecutive'] = int(data['invalid_block'] is not None)
                data['pending'] = None
                data['events'].append(dict(at=now(),event='verified_retry',restart_block=data['invalid_block']))
                self.save()
        if self.data['stopped']:
            raise RetryLimit(self.data['stopped'])
