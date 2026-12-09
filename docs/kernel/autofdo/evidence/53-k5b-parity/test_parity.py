import hashlib,json,os,subprocess,tarfile,tempfile
from pathlib import Path
from parity import validate
n=Path(__file__).resolve().parent;k=n.parent
old=k/"k5b-dec09-overlap"; att=old/"first/B/attempt-1";tar=att/"exception-archive/receipts.tar"
archive=json.loads((tar.parent/"verified.json").read_text())
assert hashlib.sha256(tar.read_bytes()).hexdigest()==archive["archive_sha256"]
with tempfile.TemporaryDirectory() as tmp:
    snap=Path(tmp)/"direct"
    with tarfile.open(tar) as tf:tf.extractall(tmp,filter="data")
    for path,sha in archive["files"].items():assert hashlib.sha256((Path(tmp)/path).read_bytes()).hexdigest()==sha
    (snap/"old-probe").write_bytes((snap/"builtin-interfaces").read_bytes())
    assert "6a0d6aea0381ec03678ae0d1ec00c22462e11292" in (snap/"kernel.notes").read_bytes().hex()
    products=json.loads((k/"dec08-k5-night/evidence/base-first-products.json").read_bytes())
    linked=k/"dec08-k5-night/work/builds/base-first/home/rpmbuild/BUILD/rpi4-linux-kernel-6.12.80/build/arm-rpi4/System.map"
    assert hashlib.sha256(linked.read_bytes()).hexdigest()=="9d68d7fa1422a9ae6d4b8e8943b81c80952a77c650101d7a077567393d39d894"
    (snap/"linked-symbols").symlink_to(linked.resolve())
    def run():
        return subprocess.run(["bash",str(n/"builtin-parity.sh"),"archive",str(snap)],capture_output=True)
    p=run();validate(p.stdout,p.returncode)
    assert len([x for x in p.stdout.splitlines() if x.startswith(b"KNOWN_DEVIATION ")])==2
    (n/"archive-replay.txt").write_bytes(p.stdout)
    for name in ("modules","dbus.txt","display-net","dmesg"):
        f=snap/name;data=f.read_bytes();f.write_bytes(b"unusable\n")
        bad=run();f.write_bytes(data)
        assert bad.returncode!=0 and b"REMOTE_BASH_RC=1" in bad.stdout and b"K5_BUILTINS_OK" not in bad.stdout and b"CHECK measurement " in bad.stdout
    for corrupted in (p.stdout+b"extra\n",p.stdout[:-1],p.stdout.replace(b"CHECK uart rc=0",b"CHECK uart rc=1")):
        try: validate(corrupted,0)
        except ValueError:pass
        else:raise AssertionError("accepted corrupt receipt")
print("Verified 33 original files, pinned K-prime-BASE notes/map, fourteen successful checks, two known deviations, four negative snapshots, three corrupt receipt cases.")
