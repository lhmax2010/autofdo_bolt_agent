from io import BytesIO
import json
from pathlib import Path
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
