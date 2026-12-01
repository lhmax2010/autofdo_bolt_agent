from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

from afdo_wf import layout_relink


class RelinkTests(unittest.TestCase):
    def test_config_gate_accepts_exact_options_and_rejects_other_values(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for side, extra in (('base',''),('candidate',' -mllvm -pgo-temporal-instrumentation')):
                directory = root/side
                (directory/'ffbuild').mkdir(parents=True)
                config = 'FFMPEG_CONFIGURATION=' + "'--extra-cflags=-O2"+extra+"'"
                (directory/'config.h').write_text('#define FEATURE 1\n#define FFMPEG_CONFIGURATION '+
                                                   json.dumps(config.split('=',1)[1])+'\n')
                (directory/'ffbuild/config.mak').write_text(config+'\nCFLAGS=-O2'+extra+'\n')
            flags = (('-mllvm','-pgo-temporal-instrumentation'),)
            self.assertTrue(layout_relink.compare_configuration(root/'base',root/'candidate',flags)['passed'])
            with (root/'candidate/config.h').open('a') as stream:
                stream.write('#define OTHER 0\n')
            self.assertFalse(layout_relink.compare_configuration(root/'base',root/'candidate',flags)['passed'])

    def test_sealed_replay_is_deterministic_and_rejects_changed_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle = root/'bundle.tar'
            with tarfile.open(bundle,'w') as stream:
                for name,payload in {'response.txt':b'object.o\n','version.txt':b'LLD 22.1.8\n','object.o':b'code'}.items():
                    member = tarfile.TarInfo('bundle/'+name)
                    member.size = len(payload)
                    stream.addfile(member,BytesIO(payload))
            linker = root/'ld.lld'
            linker.write_text('#!/bin/sh\nwhile [ "$1" != -o ]; do shift; done\ncat object.o > "$2"\n')
            linker.chmod(0o755)
            layout_relink.seal(bundle,root/'sealed',family='U',provider='codec',linker=linker)
            first = layout_relink.replay(root/'sealed',linker,root/'a.elf')
            second = layout_relink.replay(root/'sealed',linker,root/'b.elf')
            self.assertEqual(first['output_sha256'],second['output_sha256'])
            (root/'sealed/bundle/object.o').write_text('modified')
            with self.assertRaisesRegex(ValueError,'input SHA mismatch'):
                layout_relink.replay(root/'sealed',linker,root/'c.elf')

    def test_archive_cannot_escape_its_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle = root/'bundle.tar'
            with tarfile.open(bundle,'w') as stream:
                member = tarfile.TarInfo('bundle/../../outside')
                member.size = 1
                stream.addfile(member,BytesIO(b'x'))
            with self.assertRaisesRegex(ValueError,'invalid LLD reproduction member'):
                layout_relink.seal(bundle,root/'sealed',family='U',provider='codec',linker='/unused')
            self.assertFalse((root/'outside').exists())


    def test_ffmpeg_quiet_link_keeps_the_configured_driver(self):
        package = Path(__file__).resolve().parents[1]/'packages/ffmpeg/build'
        patch = (package/'launch-layout.patch').read_text().splitlines()
        recipe = next(line[1:] for line in patch if line.startswith('+\t$$(Q)$$(M6_LINK_CAPTURE)')
                      and '$$(filter %.o' in line)
        self.assertIn('M6_RAW_LD:=$(LD)', '\n'.join(patch))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            linker = root/'clang'
            linker.write_text("""#!/bin/sh
for arg do
    case "$arg" in
        -Wl,--reproduce=*) touch "${arg#-Wl,--reproduce=}" ;;
    esac
done
""")
            linker.chmod(0o755)
            original = recipe.replace('$$(Q)', '').replace('$$(M6_RAW_LD)', '$$(LD)')
            # Run the real FFmpeg quiet-LD expansion through the link recipe.
            # The old recipe hides the failing wrapper behind a shell semicolon.
            for variant, line in (('old',original),('corrected',recipe)):
                makefile = root/(variant+'.mak')
                makefile.write_text('LD='+str(linker)+'\nM6_RAW_LD:=$(LD)\nM6_LINK_CAPTURE=sh '+
                    str(package/'m6_capture_link.sh')+'\nM6_CAPTURE_LINKS=1\nexport M6_CAPTURE_LINKS\n'+
                    'Q=@\nMSG=$@\nNAME=avcodec\nLD_O=-o $@\n'+
                    '$(eval override LD = @$$(call ECHO,LD,$$(MSG)); $(LD))\n'+
                    'ECHO = printf "$(1)\\t%s\\n" $(2)\n'+
                    'define fixture\nrun:\n'+line+'\nendef\n$(eval $(fixture))\n')
                completed = subprocess.run(['make','-f',str(makefile)],cwd=root,capture_output=True,text=True)
                self.assertEqual(completed.returncode,0,completed.stderr)
                bundle = root/'m6-links/avcodec.tar'
                argv = (root/'m6-links/avcodec.argv').read_bytes().split(b'\0')
                if variant == 'old':
                    self.assertIn('@printf',completed.stderr)
                    self.assertFalse(bundle.exists())
                else:
                    self.assertEqual(argv[1].decode(),str(linker))
                    self.assertTrue(bundle.is_file())
