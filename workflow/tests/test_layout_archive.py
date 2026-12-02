import hashlib
from io import BytesIO
import tarfile
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from afdo_wf.common import GateError
from afdo_wf.layout_archive import inventory, verified_extract


class LayoutArchive(unittest.TestCase):
    def test_hidden_perf_cache_verified_including_links(self):
        with TemporaryDirectory() as temp:
            archive = Path(temp) / 'result.tar'
            listed = 'd\t.debug\t\nf\t.debug/cache\t\nl\t.debug/link\t/usr/lib/runtime\nf\trun.data\t\n'
            sha = hashlib.sha256(b'payload').hexdigest()
            expected = inventory(listed, f'{sha}  ./.debug/cache\n{sha}  ./run.data\n')
            with tarfile.open(archive, 'w') as tar:
                for name, type_, data in [
                    ('.', tarfile.DIRTYPE, b''), ('./.debug', tarfile.DIRTYPE, b''),
                    ('./.debug/cache', tarfile.REGTYPE, b'payload'), ('./.debug/link', tarfile.SYMTYPE, b''),
                    ('./run.data', tarfile.REGTYPE, b'payload')
                ]:
                    entry = tarfile.TarInfo(name)
                    entry.type = type_
                    entry.size = len(data)
                    if name.endswith('/link'):
                        entry.linkname = '/usr/lib/runtime'
                    tar.addfile(entry, BytesIO(data))
            output = Path(temp)/'verified'
            self.assertEqual(verified_extract(archive, output, expected), expected)
            self.assertEqual((output/'.debug/cache').read_bytes(), b'payload')
            self.assertFalse((output/'.debug/link').is_symlink())
            altered = {**expected, '.debug/cache': {'type':'f', 'sha256':'0'*64}}
            with self.assertRaisesRegex(GateError, '.debug/cache'):
                verified_extract(archive, Path(temp)/'mismatch', altered)
