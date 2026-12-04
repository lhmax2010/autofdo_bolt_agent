from host import *
with host():
 paths=libraries();write(D/'host/provider-targets.json',paths)
 saved=D/'host/reference.json'
 record=load(saved) if saved.exists() else {};objects={}
 for n,t in paths.items():
  folder=D/'host/DEF'/dirkey(n)
  if n not in record or not (folder/'link.map').is_file() or sha(folder/'linked.elf')!=record[n]['reference_sha']:folder=relink(n,t,'DEF')
  a,b=sha(folder/'linked.elf'),sha(B/t)
  record[n]=dict(target=t,sealed_build_sha=b,reference_sha=a,installed_sha=sha(E1/'board/DEF'/n.removeprefix('/usr/')),build_id=build_id(B/t))
  write(D/'host/reference.json',record)
  if a!=b:raise ValueError('reference link mismatch: '+n)
  objects.update(inputs_hash(t))
 write(D/'host/reference-objects.json',objects)
 write(D/'state/host-reference-pass.json',dict(providers=len(paths),input_files=len(objects),sha256=sha(D/'host/reference-objects.json')))
