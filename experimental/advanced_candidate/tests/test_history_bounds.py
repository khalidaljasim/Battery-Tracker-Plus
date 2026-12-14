import unittest
from btr_dev.capture import capture_session
from btr_dev.report import replay
from test_local import FakeClient, encode_blocks

class HistoryBoundsTests(unittest.IsolatedAsyncioTestCase):
    async def test_observed_header_rejects_excess(self):
        client=FakeClient([encode_blocks(bytes.fromhex('d15505ca80')),encode_blocks(bytes.fromhex('5315e180')*40)])
        report=await capture_session(client,'history',explicitly_enabled=True,history_records=10,timeout=.1)
        self.assertEqual(report['outcome'],'history_bound_mismatch')
        self.assertEqual(report['advertised_count_candidate'],51840)
        self.assertEqual(len(report['frames_hex']),1)
        self.assertEqual(replay(report)['capture']['outcome'],'history_bound_mismatch')
        self.assertEqual(client.operations[-1],'unsubscribe')
    async def test_independent_byte_limit(self):
        client=FakeClient([encode_blocks(bytes.fromhex('d15505000a')),encode_blocks(bytes.fromhex('5315e180')*80)])
        report=await capture_session(client,'history',explicitly_enabled=True,history_records=10,timeout=.1)
        self.assertEqual(report['outcome'],'limit')
        self.assertEqual(report['rejected_notification_bytes'],320)
        self.assertEqual(len(bytes.fromhex(report['rejected_notification_prefix_hex'])),256)
        self.assertIsNotNone(report['rejected_notification_offset_ms'])
    async def test_disconnect(self):
        client=FakeClient([])
        client.is_connected=False
        report=await capture_session(client,'history',explicitly_enabled=True,history_records=10,timeout=.1)
        self.assertEqual(report['outcome'],'remote_disconnect')
    def test_replay_preserves_timeout(self):
        report={'kind':'history','frames_hex':[encode_blocks(bytes.fromhex('d15505ca80')).hex()], 'frame_times_ms':[271], 'outcome':'timeout'}
        result=replay(report)
        self.assertEqual(result['capture']['outcome'],'timeout')
        self.assertEqual(result['reconstructed_outcome'],'pending')
