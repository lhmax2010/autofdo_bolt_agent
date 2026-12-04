from host import *
import base64,gzip
with host():
 compile_args=next(row['command'] for row in load(B/'compile_commands.json') if row['file'].endswith('/test_button.c'))
 flags=[x for x in shlex.split(compile_args) if x.startswith(('-I','-D'))]
 dirs=sorted({str(x.parent.relative_to(B)) for x in (B/'src/lib').glob('*/*.so')})
 argv=['clang','-O2','-mthumb','-fPIE','-pie',*flags,'/mnt/steady.c',*['-L'+x for x in dirs],'-lecore_evas','-levas','-Wl,--allow-shlib-undefined','-Wl,--build-id=sha1','-o','/var/tmp/steady']
 try:box(argv)
 except subprocess.CalledProcessError as ex:print(ex.stderr.decode()[-3000:]);raise
 write(D/'host/steady-build.json',dict(sha256=sha(D/'host/steady'),source_sha256=sha(D/'code/steady.c'),argv=argv))
