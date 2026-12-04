from pathlib import Path
import fcntl,json,os,shlex,subprocess
here=Path(__file__).resolve().parent
work=here.parents[2];d=here.parent; e0=work/'temp/efl-build-env-20261204'
lock=(work/'temp/host-gbs.lock').open('r');fcntl.flock(lock,fcntl.LOCK_EX)
top=e0/'materialized-top';build=top/'BUILD/efl-1.25.1/builddir'
base=Path(json.loads((work/'temp/m6-p-reference-20261203/evidence/reference-inputs.json').read_text())['read_only_sysroot'])
src=d/'src';out=here/'frame';out.mkdir(exist_ok=True)
tmp=out/'tmp';tmp.mkdir(exist_ok=True)
inside='/home/abuild/rpmbuild/BUILD/efl-1.25.1/builddir'
cmd=['bwrap','--unshare-user','--uid','1000','--gid','1000','--unshare-pid','--unshare-net','--die-with-parent','--clearenv','--setenv','PATH','/usr/bin:/bin','--setenv','HOME','/home/abuild','--ro-bind',str(e0/'materialized4'),'/','--ro-bind',str(base/'emul'),'/emul','--dev','/dev','--proc','/proc','--bind',str(tmp),'/tmp','--ro-bind',str(top),'/home/abuild/rpmbuild','--ro-bind',str(src),'/mnt','--bind',str(out),'/var/tmp','--chdir',inside,'--']
def run(args):subprocess.run(cmd+args,check=True)
compile_args=next(x['command'] for x in json.loads((build/'compile_commands.json').read_text()) if x['file'].endswith('/test_button.c'))
flags=[x for x in shlex.split(compile_args) if x.startswith('-I') or x.startswith('-D')]
run(['clang','-mthumb','-O2','-fPIE','-pie','-std=gnu11','-Wl,--build-id=sha1','/mnt/frame_exec.c','-o','/var/tmp/frame-exec'])
run(['clang','-mthumb','-O2','-fPIC','-shared','-std=gnu11','-Werror=implicit-function-declaration','-Wl,--build-id=sha1',*flags,'/mnt/frame_shim.c','-ldl','-o','/var/tmp/frame-shim.so'])
(out/'sandbox.json').write_text(json.dumps(cmd))
