"""Offline regression checks. Device calls and five-minute waits are simulated."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
import boardio
import stage
from transport_retry import RetryLimit, RetryState, TransportIncident
from config import write, sha

class RetryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)
        self.t = 0
        self.connect = Mock()
        self.serial = Mock()
        self.state = self.reload()
        logger = patch('transport_retry.progress')
        logger.start()
        self.addCleanup(logger.stop)

    def reload(self):
        def advance(seconds):
            self.t += seconds
        return RetryState(self.directory, lambda: self.t, advance)

    def lose(self):
        self.state.incident(TransportIncident('missing', 'target not found'))

    def recover(self):
        self.state.recover(self.connect, self.serial)

    def test_boundary_and_restart_during_wait(self):
        self.lose()
        self.t = 127
        self.state = self.reload()
        self.connect.side_effect = lambda: self.assertEqual(self.t, 300)
        self.recover()
        self.connect.assert_called_once_with()
        self.serial.assert_called_once_with()
        self.assertEqual(self.state.data['technical_retries'], 1)
        self.assertEqual(self.state.data['consecutive'], 0)

    def test_failed_connects(self):
        self.lose()
        self.connect.side_effect = TransportIncident('missing','failed connect')
        with self.assertRaises(RetryLimit):
            self.recover()
        self.assertEqual(self.t, 600)
        self.assertEqual(self.connect.call_count, 2)
        self.serial.assert_not_called()
        with self.assertRaises(RetryLimit):
            self.reload().recover(self.connect,self.serial)
        self.assertEqual(self.connect.call_count, 2)

    def test_changed_serial_and_payload_suppression(self):
        b=boardio.Board.__new__(boardio.Board)
        run=Mock(return_value=subprocess.CompletedProcess([],0,b'12345\n',b''))
        with patch('boardio.check_listener'), patch('boardio.subprocess.run',run):
            with self.assertRaises(TransportIncident) as initial:
                b.call('test-payload')
            self.state.incident(initial.exception)
            with self.assertRaises(RetryLimit):
                self.state.recover(b.connect_registered,b.verify_serial)
        self.assertEqual(self.t,300)
        self.assertEqual([c.args[0] for c in run.call_args_list],
                         [boardio.SDB+['shell',boardio.SERIAL_READ]]*2)

    def test_mixed_failures(self):
        self.state.start_block(7)
        self.lose()
        self.serial.side_effect=TransportIncident('identity','wrong serial')
        with self.assertRaises(RetryLimit):
            self.recover()
        self.assertEqual(self.t,300)
        self.assertEqual(self.state.data['technical_retries'],0)

    def test_second_interruption_before_verified_block(self):
        self.state.start_block(7)
        self.lose()
        self.recover()
        self.state=self.reload()
        self.state.start_block(7)
        self.lose()
        with self.assertRaises(RetryLimit):
            self.recover()
        self.assertEqual(self.t,300)
        self.assertEqual(self.state.data['technical_retries'],1)

    def test_sealed_and_unsealed_blocks(self):
        sc=dict(windows={},private={})
        b=Mock(local=self.directory)
        def attempt(_board,idx,*args):
            self.state.start_block(idx)
            if idx==2 and run.call_count==2:
                raise TransportIncident('missing','first attempt interrupted')
            return [idx]
        with patch('stage.STATE',self.directory),patch('stage.retry_state',self.state),patch('stage.raw_block',side_effect=attempt) as run:
            def block(n):
                stage.block_receipt('formal',1,n,b,['DEF'],sc)
            block(1)
            with self.assertRaises(TransportIncident) as incident:
                block(2)
            self.state.incident(incident.exception)
            self.assertFalse(self.state.sealed(2))
            self.recover()
            block(1)
            block(2)
            self.assertEqual([c.args[1] for c in run.call_args_list],[1,2,2])
            self.assertEqual(self.state.data['consecutive'],0)
            self.assertEqual(self.state.data['invalid_block'],None)
            self.assertEqual(stage.getrows(self.directory/'formal/02.json'),[2])

    def test_targeted_connect_then_serial(self):
        b=boardio.Board.__new__(boardio.Board)
        responses = [subprocess.CompletedProcess([],1,b'error: target not found\n',b''),
                     subprocess.CompletedProcess([],0,b'connected\n',b''),
                     subprocess.CompletedProcess([],0,boardio.SERIAL.encode()+b'\r\n',b'')]
        with patch('boardio.check_listener'),patch('boardio.subprocess.run',side_effect=responses) as run:
            with self.assertRaises(TransportIncident) as initial:
                b.verify_serial()
            self.state.incident(initial.exception)
            self.state.recover(b.connect_registered,b.verify_serial)
        self.assertEqual([c.args[0] for c in run.call_args_list],
                         [boardio.SDB+['shell',boardio.SERIAL_READ],['sdb','connect',boardio.SDB[2]],boardio.SDB+['shell',boardio.SERIAL_READ]])

if __name__=='__main__':
    unittest.main()
