import unittest
from unittest.mock import Mock,patch
from pathlib import Path
import tempfile
import reference,serial_guard
class AdmissionTests(unittest.TestCase):
 def test_connection_exception_preserves_origin_and_fails_closed(self):
  called=[]
  def fail():
   called.append(1);raise ConnectionError('directed connect failed')
  ref=None
  with patch.object(reference,'load',return_value=({'original':'sha'},{'uid':5001})) as local:
   with self.assertRaisesRegex(ConnectionError,'directed connect failed'):
    ref=reference.admit(Path('.'),None,None,fail)
   local.assert_called_once();self.assertEqual(called,[1])
  with self.assertRaisesRegex(RuntimeError,'Admission incomplete'):reference.check_handoff_reference(ref,False)
 def test_reference_before_admission_cannot_authorize_cleanup(self):
  with self.assertRaisesRegex(RuntimeError,'Admission incomplete'):reference.check_handoff_reference(({},{}),False)
 def test_mismatched_serial_is_latched(self):
  with tempfile.TemporaryDirectory() as d,patch('serial_guard.subprocess.run',return_value=Mock(returncode=0,stdout=b'wrong\n',stderr=b'')) as invoke:
   g=serial_guard.Guard()
   for i in range(2):
    with self.assertRaises(serial_guard.SerialMismatch):g.check(Path(d),str(i),['sdb'],lambda:None,1)
   invoke.assert_called_once();self.assertFalse(g.verified)
if __name__=='__main__':unittest.main()
