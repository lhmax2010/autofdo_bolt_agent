from pathlib import Path
import os,sys,shutil,subprocess
d=Path(__file__).resolve().parents[1]; w=d.parents[1]
src=w/'src/llvm';sdk=w/'temp/GBS-ROOT-LLVM-RELEASE-20261114c/local/BUILD-ROOTS/scratch.x86_64.0'
phase=sys.argv[1]; suite=d/('tests-'+phase);tools=suite/'bin'
suite.mkdir(exist_ok=True);tools.mkdir(exist_ok=True)
names=['llvm-mc','llvm-nm','llvm-profdata','llvm-objdump','llvm-readobj','ld.lld','ld64.lld']
from shlex import quote as q
ld=sdk/'lib64/ld-linux-x86-64.so.2';libs=str(sdk/'usr/lib64')+':'+str(sdk/'lib64')
for name in names:
 binary=sdk/'usr/bin'/name
 # Each linker infers flavor from argv[0].
 if name in ('ld.lld','ld64.lld'):
  binary=(w/'temp/m6-launch-layout-20261201/tool/usr/bin/ld.lld') if phase=='old' else d/'build/bin/lld'
 cmd='exec '+' '.join(map(q,[str(ld),'--argv0',name,'--library-path',libs,str(binary)]))+' "$@"'
 f=tools/name;f.write_text('#!/bin/sh\n'+cmd+'\n');f.chmod(0o755)
sdk_macho=src/'lld/test/MachO/Inputs/MacOSX.sdk'
(suite/'lit.cfg.py').write_text(f"""import os,lit.formats
config.name='lld-bp'
config.test_format=lit.formats.ShTest(execute_external=False)
config.suffixes=['.s']
config.excludes=['bin','Output']
config.available_features.update(['aarch64','arm','x86'])
config.environment['PATH']={str(tools)!r}+':'+{str(d/'lit-tools/unpacked/usr/lib/llvm-18/bin')!r}+':'+os.environ['PATH']
config.environment['LLD_IN_TEST']='1'
config.environment['LLD_VERSION']='LLD 1.0'
config.substitutions.extend([('%python',{sys.executable!r}),('%no-fatal-warnings-lld','ld64.lld -arch x86_64 -platform_version macos 11.0 11.0 -syslibroot {sdk_macho} -lSystem'),('%lld','ld64.lld -arch x86_64 -platform_version macos 11.0 11.0 -syslibroot {sdk_macho} -lSystem -fatal_warnings')])
""")
for fmt in ('ELF','MachO'):
 for f in (d/'src/lld/test'/fmt).glob('*bp*.s'):
  if f.name.startswith(('bp-section-orderer','arm-bp-mapping')):
   dest=suite/fmt/f.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(f,dest)
target=suite if phase=='new' else suite/'ELF/arm-bp-mapping-symbol.s'
r=subprocess.run([sys.executable,src/'llvm/utils/lit/lit.py','-v','-j','1',target],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
(d/'evidence'/('lit-'+phase+'.txt')).write_bytes(r.stdout)
print(r.stdout.decode()[-1400:]);sys.exit(r.returncode)
