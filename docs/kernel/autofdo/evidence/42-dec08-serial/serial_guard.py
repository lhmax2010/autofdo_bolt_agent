"""Bind the current directed SDB connection to the registered device."""
from pathlib import Path
import subprocess
SERIAL='100000004694d889'
class SerialMismatch(Exception):pass
class Guard:
 def __init__(self):
  self.verified=False
  self.mismatch=None
 def check(self,d,name,sdb,listener,timeout):
  if self.mismatch:raise SerialMismatch(self.mismatch)
  listener()
  try:
   p=subprocess.run(sdb+['shell',r"tr -d '\000' </proc/device-tree/serial-number; echo"],capture_output=True,timeout=max(.05,min(timeout,6)))
   rc,raw,err=p.returncode,p.stdout,p.stderr
  except subprocess.TimeoutExpired as exc:
   rc,raw,err=124,exc.stdout or b'',exc.stderr or b''
  (d/(name+'.serial.stdout')).write_bytes(raw)
  (d/(name+'.serial.stderr')).write_bytes(err)
  serial=raw.decode(errors='replace').strip()
  self.verified=False
  if rc or not serial:return rc or 1,''
  if serial!=SERIAL:
   self.mismatch=f'RPi4 serial mismatch: expected {SERIAL}, received {serial!r}'
   raise SerialMismatch(self.mismatch)
  self.verified=True
  return 0,serial
