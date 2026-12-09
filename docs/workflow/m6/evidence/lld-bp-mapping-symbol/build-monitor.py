from pathlib import Path
import json,time
p=Path(__file__).resolve().parents[1]
while not (p/'readback.json').exists():
 for rc in (p.glob('build-unit*/terminal.json')):
  data=json.loads(rc.read_text())
  if data.get('exit_code')==0 and (p/'build/bin/lld').is_file():
   f=p/'build-accepted.pending';f.write_text(json.dumps({'build_receipt':str(rc),'status':'complete'})+'\n')
   f.replace(p/'build-accepted.json');raise SystemExit(0)
 time.sleep(12)
