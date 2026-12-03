import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from afdo_wf import profile_guard, step_storage
from afdo_wf.common import GateError
from afdo_wf.transport import media_path


GUARD = Path(__file__).resolve().parents[1]/'packages/ffmpeg/build/profile-link-guard.sh'
REPRO = Path(__file__).resolve().parent/'fixtures/cgprofile_intrinsic'


class ProfileGuardTests(unittest.TestCase):
    def test_stage_is_reversible(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            makefile = root/'Makefile'
            baseline = profile_guard.ANCHOR+b'all:\n\ttrue\n'
            makefile.write_bytes(baseline)
            (root/'ffbuild').mkdir()
            with self.assertRaises(RuntimeError):
                with profile_guard.staged(root, GUARD, 'repair') as receipt:
                    self.assertIn(b'compile repair', makefile.read_bytes())
                    self.assertIn('guarded_makefile_sha256', receipt)
                    raise RuntimeError('build stopped')
            self.assertEqual(makefile.read_bytes(), baseline)
            self.assertFalse((root/'ffbuild/wf-profile-link-guard.sh').exists())

    def test_only_declared_object_is_normalized(self):
        flag = '-fno-builtin-log10'
        candidate = dict(commands={'libavutil': [
            ['clang','-o','libavutil/timestamp.o',flag],
            ['clang','-o','libavutil/noise.o',flag],
        ]}, profile_link_guard={'repairs': {'libavutil/timestamp.o': {'symbols': {'llvm.log10.f64': flag}}}})
        compared = profile_guard.declared_command_rows(candidate)
        self.assertNotIn(flag, compared['commands']['libavutil'][0])
        self.assertIn(flag, compared['commands']['libavutil'][1])
        self.assertIn(flag, candidate['commands']['libavutil'][0])

    def test_frozen_arm_minimal_reproducer(self):
        launcher = os.getenv('WF_LLVM_TEST_WRAPPERS')
        paths = [shutil.which(name, path=launcher) if launcher else shutil.which(name)
                 for name in ('clang', 'llvm-profdata', 'llvm-nm')]
        if not all(paths):
            self.skipTest('LLVM 22.1.8 native or verified wrappers are required for the ARM fixture')
        clang, profdata, nm = paths
        version = subprocess.check_output([clang,'--version'],text=True)
        if '22.1.8' not in version:
            self.skipTest('Reproducer profile hash is pinned to LLVM 22.1.8')
        env = dict(os.environ, PATH=os.pathsep.join([str(Path(nm).parent),os.environ['PATH']]))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile = root/'case.profdata'
            subprocess.run([profdata,'merge','-o',profile,REPRO/'repro.proftext'], check=True, env=env)
            obj = root/'repro.o'
            command = [clang,'--target=armv7l-tizen-linux-gnueabi','-mthumb','-O3','-fpic',
                       '-fno-math-errno','-fno-signed-zeros',f'-fprofile-use={profile}',
                       '-c',REPRO/'repro.c','-o',obj]
            blocked = subprocess.run(['sh',GUARD,'compile','check',*command],
                                     env=env,capture_output=True,text=True)
            self.assertNotEqual(blocked.returncode,0)
            self.assertIn('U llvm.log10.f64; caller=score; suggested=-fno-builtin-log10',blocked.stderr)
            guarded = subprocess.run(['sh',GUARD,'link','false',obj],env=env,capture_output=True,text=True)
            self.assertNotEqual(guarded.returncode,0)
            self.assertIn('U llvm.log10.f64',guarded.stderr)
            repaired = subprocess.check_output(['sh',GUARD,'compile','repair',*command],
                                               text=True,env=env,stderr=subprocess.PIPE)
            self.assertIn(f'WF_PROFILE_REPAIR {obj} llvm.log10.f64 -fno-builtin-log10',repaired)
            subprocess.run(['sh',GUARD,'check',obj],check=True,env=env)


class BoardSpaceTests(unittest.TestCase):
    def test_rounds_margin_up_and_saves_rejected_probe(self):
        class Transport:
            def shell(self, command, readonly):
                return '1'
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory)/'space.json'
            result = step_storage.capacity(Transport(),'/opt/afdo_agent',{'test':930},receipt)
            self.assertEqual(result['required_bytes'],1023)
            with self.assertRaises(GateError):
                step_storage.capacity(Transport(),'/opt/afdo_agent',{'test':932},receipt)
            self.assertIn('"passed": false',receipt.read_text())

    def test_only_scoped_tmpfs_media_path(self):
        self.assertEqual(media_path('/tmp/afdo_probe/workflow-example-123456/test.mp4'),
                         '/tmp/afdo_probe/workflow-example-123456/test.mp4')
        for path in ('/tmp/test.mp4','/tmp/afdo_probe/workflow-example/..',
                     '/tmp/afdo_probe/workflow-example/another/test.mp4'):
            with self.subTest(path=path), self.assertRaises(GateError):
                media_path(path)
