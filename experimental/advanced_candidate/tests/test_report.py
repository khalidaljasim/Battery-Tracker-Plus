import unittest
from datetime import datetime, timezone
from btr_dev.capture import Capture, capture_session
from btr_dev.report import replay
from btr_dev.protocol import telemetry
from test_local import FakeClient, encode_blocks

class ReportTests(unittest.TestCase):
    def test_history_requires_explicit_framing(self):
        capture=Capture('history')
        capture.feed(encode_blocks(bytes.fromhex('d155050001')))
        raw=bytes.fromhex('5325e150')
        capture.feed(encode_blocks(raw+bytes.fromhex('fffefe')))
        self.assertIsNone(replay(capture.export())['decoded'])
        report=replay(capture.export(),history_payload=raw)
        self.assertEqual(report['decoded']['records'][0]['voltage_v'],13.3)
        self.assertIsNone(report['decoded']['records'][0]['timestamp'])
        with self.assertRaises(ValueError): replay(capture.export(),history_payload=bytes.fromhex('5325e151'))
    def test_charge_final(self):
        capture=Capture('charging_stage_3')
        capture.feed(encode_blocks(bytes.fromhex('d15504030005780582000a')))
        self.assertEqual(replay(capture.export())['decoded']['load_v'],14.10)
    def test_version_not_guessed(self):
        capture=Capture('version')
        capture.feed(encode_blocks(bytes.fromhex('d155010123')))
        self.assertIn('version_response_raw_hex',replay(capture.export())['decoded'])
    def test_live_rejects_invalid(self):
        for data in ('d15507ff000000000000000000000000','d155070218005e053100000000000000','d15507001800ff053100000000000000'):
            with self.assertRaises(ValueError): telemetry(bytes.fromhex(data))

class ChargingTests(unittest.IsolatedAsyncioTestCase):
    async def test_separate_opt_in(self):
        client=FakeClient([])
        with self.assertRaises(PermissionError):
            await capture_session(client,'charging_stage_1',explicitly_enabled=True)
        self.assertEqual(client.operations,[])
    async def test_stage_does_not_advance(self):
        client=FakeClient([encode_blocks(bytes.fromhex('d1550401'))])
        report=await capture_session(client,'charging_stage_1',explicitly_enabled=True,allow_active_test=True,timeout=.1)
        self.assertEqual(report['outcome'],'response_candidate')
        self.assertEqual(client.operations,['subscribe',('write',bytes.fromhex('d1550401'),True),'unsubscribe'])

if __name__=='__main__': unittest.main()

class AcquisitionOutcomeTests(unittest.TestCase):
    def test_incomplete_or_failed_capture_not_decoded(self):
        capture=Capture('version')
        capture.feed(encode_blocks(bytes.fromhex('d1550102010025')),316)
        for fields in ({'outcome':'cancelled'},{'outcome':'timeout'},
                       {'notification_cleanup_error':'BleakError'}, {'invalid_frames':1}):
            report=replay({**capture.export(),**fields})
            self.assertIsNone(report['decoded'])
            self.assertEqual(report['capture']['frame_times_ms'],[316])
