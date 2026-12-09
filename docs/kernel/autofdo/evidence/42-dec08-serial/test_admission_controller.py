"""Exercise the controller's actual exception path with a temporary lease and no SDB."""
from contextlib import ExitStack,redirect_stderr
from pathlib import Path
import io,json,sys,tempfile,unittest,warnings
from unittest.mock import patch,Mock
import run_after_notice as ctl
import report
class EndTest(Exception):pass
class Regression(unittest.TestCase):
 def test_disconnected_admission_retains_lease_without_touching_board(self):
  with tempfile.TemporaryDirectory() as tmp,ExitStack() as mocks:
   r=Path(tmp);n=r/'run';n.mkdir();(n/'verified-recovery').mkdir()
   (n/'verified-recovery/cleared.json').write_text('{}')
   (r/'42-53-restored-serial-readback.json').write_text('{}')
   lock=r/'test.lock';lock.touch()
   mocks.enter_context(patch.object(ctl,'N',n));mocks.enter_context(patch.object(ctl.sh,'H',r))
   handle=mocks.enter_context(lock.open('r+'))
   lease=Mock();lease.open.return_value=handle
   mocks.enter_context(patch.object(ctl.ct,'BOARD_LOCK',lease))
   mocks.enter_context(patch.object(ctl.sh,'beat'))
   mocks.enter_context(patch.object(ctl.rt,'install'))
   mocks.enter_context(patch.object(ctl.reference,'load',return_value=({'./old':'h'},{'uid':5001})))
   open_transport=mocks.enter_context(patch.object(ctl,'server',side_effect=ConnectionError('injected directed connect failure')))
   verify=mocks.enter_context(patch.object(ctl.pg,'verify_platform'))
   root=mocks.enter_context(patch.object(ctl.c,'root'))
   mocks.enter_context(patch.object(report,'publish'))
   mocks.enter_context(patch.object(ctl.time,'sleep',side_effect=EndTest))
   with self.assertRaises(EndTest),redirect_stderr(io.StringIO()):ctl.main()
   v=json.loads((n/'terminal.json').read_bytes())
   self.assertTrue(v['lock_held'])
   self.assertEqual(v['status'],'RECOVERY_REQUIRED')
   self.assertIn('injected directed connect failure',v['error'])
   self.assertIn('Admission incomplete',v['recovery'])
   self.assertFalse((n/'release.json').exists())
   verify.assert_not_called();root.assert_not_called();open_transport.assert_called_once()
if __name__=='__main__':
 unittest.main()
