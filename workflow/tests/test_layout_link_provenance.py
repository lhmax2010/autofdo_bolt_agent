from pathlib import Path
import subprocess
import tempfile
import unittest

from afdo_wf import layout_link_provenance as provenance
from afdo_wf.common import sha256


class LayoutArchiveProvenance(unittest.TestCase):
    RECORD = ['GNU', 'C11', '14.2.0', '-marm']
    HEADER = 'reference\textracted\tsymbol\n'

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.archive = self.root/'libc_nonshared.a'
        for name in ('first','second','unselected'):
            source = self.root/(name+'.s')
            source.write_text('.section .GCC.command.line,"MS",@progbits,1\n'
                              '.asciz "GNU C11 14.2.0 '+('-mthumb' if name=='unselected' else '-marm')+'"\n')
            subprocess.run(['cc','-c',source,'-o',self.root/(name+'.o')],check=True)
        subprocess.run(['ar','rcs',self.archive,*sorted(self.root.glob('*.o'))],check=True)
        self.identity = dict(archive_sha256=sha256(self.archive))
        self.lock = dict(commands={'avcodec':[['clang','-O2'],self.RECORD]})
        self.why = self.root/'why-extract.tsv'

    def write_events(self, *names):
        self.why.write_text(self.HEADER+''.join(
            f'libclang_rt.profile-arm.a(runtime.o)\t{provenance.ARCHIVE_PATH}({name}.o)\tatexit\n'
            for name in names))

    def apply_policy(self, role='C_U'):
        return provenance.collector_commands(self.lock,role,self.archive,self.identity,{'avcodec':self.why})

    def test_identical_record_from_multiple_members_uses_only_extracted_members(self):
        self.write_events('second')
        lock,receipt = self.apply_policy()
        self.assertEqual(lock['commands']['avcodec'],[['clang','-O2']])
        row = receipt['dsos']['avcodec']['excluded'][0]
        self.assertEqual(row['extracted_members'],['second.o'])
        self.assertEqual(row['argv'],self.RECORD)
        self.write_events('second','first')
        _,receipt = self.apply_policy()
        self.assertEqual(receipt['dsos']['avcodec']['excluded'][0]['extracted_members'],['first.o','second.o'])

    def test_near_match_and_unextracted_member_are_kept(self):
        self.write_events('unselected')
        self.assertEqual(self.apply_policy()[0],self.lock)
        self.write_events('first')
        self.lock['commands']['avcodec'][1] = [*self.RECORD,'-g']
        self.assertEqual(self.apply_policy()[0],self.lock)

    def test_other_archive_with_same_member_is_not_eligible(self):
        self.why.write_text(self.HEADER+'runtime.o\t/usr/local/lib/libc_nonshared.a(first.o)\tatexit\n')
        self.assertEqual(self.apply_policy()[0],self.lock)

    def test_forbidden_role_and_changed_archive_fail(self):
        self.write_events('first')
        with self.assertRaisesRegex(ValueError,'collector-only'):
            self.apply_policy('U-DEF')
        self.identity['archive_sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError,'archive changed'):
            self.apply_policy()

    def test_unknown_member_cannot_be_used(self):
        self.write_events('invented')
        with self.assertRaisesRegex(ValueError,'unknown extracted glibc member'):
            self.apply_policy()
