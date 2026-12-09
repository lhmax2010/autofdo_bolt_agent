def load(previous,read,parse):
 inventory=parse((previous/'boot-a.sha256').read_text())
 platform=read(previous/'passed.json')['platform']
 return inventory,platform

def admit(previous, read, parse, connect):
 # Load the expected platform from the host before any board operation.
 evidence=load(previous,read,parse)
 connect()
 return evidence

def check_handoff_reference(reference, admitted):
 if reference is None or not admitted:
  raise RuntimeError('Admission incomplete; no board recovery operations are permitted before serial and PLAT verification')
 return reference
