"""Transport-independent validation of the full per-check Bash receipt."""
import hashlib
import re
from pathlib import Path
import shlex

CHECKS="registered dm_bow extcon inform tsm logger kdbus brcmutil wifi uart btbcm network storage measurement".split()

def validate(raw, rc):
    if not raw.endswith(b"\n"):
        raise ValueError("incomplete probe output")
    lines=raw.decode().splitlines()
    if [s for s in lines if s.startswith("BEGIN ")] != ["BEGIN "+c for c in CHECKS]:
        raise ValueError("missing or disordered checks")
    if [s for s in lines if s.startswith("CHECK ")] != ["CHECK "+c+" rc=0" for c in CHECKS]:
        raise ValueError("required interface check failed")
    if rc or lines[-2:] != ["REMOTE_BASH_RC=0","K5_BUILTINS_OK"] or lines.count("K5_BUILTINS_OK") != 1:
        raise ValueError("inconsistent remote status or missing final marker")

def probe(c,board,d,endpoint):
    snap=endpoint+"/direct"
    artifact=snap+"/builtin-interfaces"
    script=shlex.quote(board.remote+"/builtin-parity.sh")
    cmd=f"bash {script} live {shlex.quote(snap)} >{artifact} 2>&1; r=$?; sha256sum {artifact}; echo K5_REMOTE_STATUS=$r; exit $r"
    client,reply=c.shell(d,"parity-command",cmd,60)
    match=re.fullmatch(r"([a-f0-9]{64})\s+"+re.escape(artifact)+r"\s+K5_REMOTE_STATUS=(\d+)\s*",reply.strip())
    dst=d/"builtin-interfaces.raw"
    pulled,_=c.run(d,"parity-pull",c.SDB+["pull",artifact,dst],60)
    if not match or pulled or not dst.exists() or hashlib.sha256(dst.read_bytes()).hexdigest()!=match[1]:
        raise c.Stop("incomplete or corrupt built-in receipt")
    status=int(match[2])
    c.save(d/"parity-status.json",dict(remote_rc=status,client_rc=client,sha256=match[1]))
    try:validate(dst.read_bytes(),status)
    except ValueError as e:raise c.Stop(str(e)) from e
    if client:raise c.Stop(f"unexpected SDB status {client}")
