"""Storage and admission controls for registered three-arm timing."""
import base64,hashlib,json,os,re,shlex,sys,tarfile
from pathlib import Path
import control as c, custody, board, platform_gate as pg, run_formal as rf
from custody import save,read
from control import Stop, RecoveryRequired
from task import sha
S=c.OUT;active_dirs={}
def guard(d, variant):
 out=c.checked(d,'space','set -eu; df -Pk /opt; df -Pi /opt; echo SPACE_OK','SPACE_OK',15)
 rows=[l.split() for l in out.splitlines() if l.startswith('/dev/mmcblk0p3')]
 assert len(rows)==2
 rec=dict(bytes=int(rows[0][3])*1024,inodes=int(rows[1][3]),variant=variant,time=custody.now())
 save(d/'capacity.json',rec)
 if rec['bytes']<200*1024**2 or rec['inodes']<5000:raise Stop('preboot /opt capacity gate: '+str(rec))
def reboot(d,variant):
 guard(d/'storage-before-boot',variant)
 return c.reboot(d,variant)
def transfer(d,endpoint,destination,cleanup):
 assert re.fullmatch(r'/opt/afdo_agent/k1f-1/boots/(k4cr47-|k4c-plat-k4cr47-)[a-z0-9-]+|/tmp/(?:slot-k4cr47-|k4cr47-return-)[a-z0-9-]+',endpoint),endpoint
 # All persistent records, including errors, are written to the host. The board tar resides on tmpfs.
 tmp='/tmp/'+Path(endpoint).name+'.r47.tar'
 cmd=f'set -eu; test "$(stat -f -c %T /tmp)" = tmpfs; test ! -e {tmp}; tar -cf {tmp} -C {endpoint} .; sha256sum {tmp}; echo SEALED'
 lines=c.checked(d,'seal',cmd,'SEALED',90).splitlines();h=lines[0].split()[0]
 rc,_=c.run(d,'pull-tar',c.SDB+['pull',tmp,d/'receipts.tar'],140)
 if rc or not (d/'receipts.tar').is_file() or sha(d/'receipts.tar')!=h:
  data=c.checked(d,'stream','base64 '+tmp+' && echo STREAM_OK','STREAM_OK',140).splitlines()
  (d/'receipts.tar').write_bytes(base64.b64decode(''.join(data[:-1]),validate=True))
 assert sha(d/'receipts.tar')==h and re.fullmatch('[0-9a-f]{64}',h)
 files={}
 with tarfile.open(d/'receipts.tar','r:') as t:
  for m in t:
   p=Path(m.name)
   assert not p.is_absolute() and '..' not in p.parts and (m.isfile() or m.isdir())
   if m.isfile():
    assert str(p) not in files
    files[str(p)]=hashlib.file_digest(t.extractfile(m),'sha256').hexdigest()
  if destination is not None:
   destination.mkdir(exist_ok=False);t.extractall(destination,filter='data')
 assert files
 save(d/'verified.json',dict(remote=endpoint,archive_sha256=h,files=files,time=custody.now()))
 cmd=f'set -eu; test "$(sha256sum {tmp} | cut -d" " -f1)" = {h}; rm -- {tmp}'
 if cleanup=='mount':cmd+=f'; test "$(findmnt -nr -o FSTYPE --target {endpoint})" = tmpfs; mountpoint -q {endpoint}; umount {endpoint}; rmdir {endpoint}'
 if cleanup=='slot':
  assert endpoint.startswith(('/tmp/slot-k4cr47-','/tmp/k4cr47-return-'))
  cmd+=f'; test "$(readlink -f {endpoint})" = {endpoint}; test "$(stat -f -c %T {endpoint})" = tmpfs; find {endpoint} -xdev -depth -delete'
 c.checked(d,'remove-verified',cmd+'; echo REMOVED','REMOVED',40)
 if cleanup:active_dirs.pop(endpoint,None)
def snapshot(d,variant,endpoint):
 assert re.fullmatch(r'/opt/afdo_agent/k1f-1/boots/(k4cr47-|k4c-plat-k4cr47-)[a-z0-9-]+',endpoint)
 mode='return' if variant=='plat' else 'direct'
 with pg.readonly_root(d/'snapshot-root'):
  if variant=='plat':
   endpoint='/tmp/k4cr47-return-'+Path(endpoint).name
   c.checked(d,'ram-receipt-root',f'test "$(stat -f -c %T /tmp)" = tmpfs && mkdir -m 700 {endpoint} && echo RAM_OK','RAM_OK',20)
   helper=f'{c.REMOTE}/payload/accept-snapshot.sh'
   # Replace only the helper's output-path assertion; /opt may have zero free inodes.
   command=f"bash -o pipefail -c "+shlex.quote(f"sed 's@/opt/afdo_agent/k1f-1/boots/\\*@/tmp/k4cr47-return-*@' {helper} | bash -s -- return {endpoint}")
  else:
   c.checked(d,'ram-receipt-root',f'set -eu; mkdir -m 700 {endpoint}; mount -t tmpfs -o size=32M,nosuid,nodev,mode=0700 tmpfs {endpoint}; mountpoint -q {endpoint}; echo RAM_OK','RAM_OK',20)
   command=f'bash {c.REMOTE}/payload/accept-snapshot.sh {mode} {endpoint}'
  active_dirs[endpoint]=d
  c.checked(d,'snapshot',command,'SNAPSHOT_OK',100)
  if variant!='plat':
   import parity
   parity.probe(c,board,d,endpoint)
  td=d/'snapshot-archive'
  transfer(td,endpoint,td/'tree','slot' if variant=='plat' else None)
  (td/'tree'/mode).rename(d/mode)
  if variant=='plat':
   (d/'direct').mkdir();(d/'direct/boot-id').write_text(read(d/'reboot-result.json')['previous']+'\n')
  env=dict(os.environ,K1E_SESSION=str(d),EXPECTED_BUILD_ID=c.IDS[variant],PYTHONDONTWRITEBYTECODE='1',K1F_FDT_MODE='strict')
  import host_accept
  host_accept.run(c,d,S/'evaluate-boot.py',mode,env)
def pull_clean(d,md,endpoint,boot_id):
 c.checked(md,'same-boot',f'test "$(cat /proc/sys/kernel/random/boot_id)" = {boot_id} && echo SAME','SAME')
 transfer(md/'archive',endpoint,d/'board','mount')
def drain():
 for i,(endpoint,d) in enumerate(list(active_dirs.items())):
  with pg.readonly_root(d/'exception-drain-root'):
   transfer(d/'exception-archive',endpoint,None,'slot' if endpoint.startswith('/tmp/') else 'mount')
class Slot(pg.BootSlot):
 def select(self,d,arm,label):
  target=self.slot if arm=='A' else pg.CANDIDATES[arm]; kernel=pg.BASE if arm=='A' else target
  expected=self.planned(target,kernel)
  if expected==self.inventory:return
  assert re.fullmatch('slot-k4cr47-[a-z0-9-]+',label)
  old_boot=board.identity(d/'identity')
  proposed=dict(before=self.inventory,after=expected,slot_before=self.slot,slot_after=target,target_before=self.target,target_after=kernel)
  save(d/'proposed.json',proposed);self.pending=proposed;self.started=True
  with pg.readonly_root(d/'root'):
   # Only the receipt path differs from the sealed slot writer. Execute the host copy through bash.
   script=(S/'boot-afdo.sh').read_text().replace('r="$task/$label"','r="/tmp/$label"')
   assert script.count('r="/tmp/$label"')==1
   # sdb has a command-size limit. Transfer the checked script on tmpfs.
   scriptfile=d/'writer.sh';scriptfile.write_text(script)
   temp='/tmp/'+label+'.sh'
   c.checked(d,'fresh-script',f'test ! -e {temp} && echo FRESH','FRESH')
   rc,_=c.run(d,'push-writer',c.SDB+['push',scriptfile,temp],25)
   if rc:raise Stop('slot writer transfer failed')
   c.checked(d,'writer-sha',f'test "$(sha256sum {temp} | cut -d" " -f1)" = {sha(scriptfile)} && echo MATCH','MATCH')
   args=shlex.join(['bash',temp,label,old_boot,self.slot,target,kernel,pg.inventory_hash(self.inventory),pg.inventory_hash(expected)])
   rc,out=c.shell(d,'change',args,180)
   transfer(d/'slot-archive','/tmp/'+label,d/'receipts','slot')
   c.checked(d,'remove-script',f'rm -- {temp} && echo REMOVED','REMOVED')
   if rc or 'BOOT_AFDO_OK' not in out.splitlines() or (d/'receipts/exit').read_text().strip()!='0':raise Stop('slot update failed')
   pg.equivalent(expected,pg.parse_inventory((d/'receipts/after.sha256').read_text()),'slot')
  self.inventory,self.slot,self.target=expected,target,kernel;self.pending=None
  save(d/'accepted.json',dict(slot=target,target=kernel,manifest=pg.inventory_hash(expected)))
def finish_slot(slot,initial):
 d=S/'final'
 drain()
 rf.return_plat(d/'ensure-plat','k4cr47-final')
 slot.reconcile(d/'reconcile')
 with rf.no_build(d/'host',writer_priority=True):
  # Return the FAT to exactly the inventory at handoff, including the LOO slot.
  if slot.slot!=pg.CANDIDATES['C']:slot.select(d/'restore-loo','C','slot-k4cr47-final-loo')
  slot.select(d/'restore-base','A','slot-k4cr47-final-base')
 rec=reboot(d/'ordinary','plat')
 snapshot(d/'ordinary','plat',c.REMOTE+'/boots/k4cr47-final-ordinary')
 assert rec['boot_id']!=initial['boot_id']
def install():
 rf.reboot=reboot;rf.snapshot=snapshot;rf.pull_clean=pull_clean
