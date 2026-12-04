from arms import *
with host():
 rows={};cache={}
 targets=load(D/'host/provider-targets.json')
 check=D/'host/release-install-check';check.mkdir(exist_ok=True)
 for n,t in targets.items():
  folder=D/'host/DEF'/dirkey(n);dest=check/dirkey(n)
  install(folder/'linked.elf',dest,n)
  if sha(dest)!=sha(E1/'board/DEF'/n.removeprefix('/usr/')):raise RuntimeError('Meson install comparison '+n)
  rows[n]=linked_objects(folder/'link.map',cache)
 write(D/'host/reference-linked-objects.json',rows)
 write(EV/'reference.json',dict(raw_links=load(D/'host/reference.json'),install_equal=len(rows),actual_et_rel=len(cache),explicit_inputs=load(D/'state/host-reference-pass.json')))
