import unittest
from btr_dev.protocol import history_request, version_response
from btr_dev.capture import capture_request, Capture
from btr_dev.report import replay
from test_local import encode_blocks

class ApkAuditTests(unittest.TestCase):
    def test_history_request_byte_order(self):
        for count, expected in [(1,'d15505000000000001'), (10,'d1550500000000000a'), (256,'d15505000000000100'), (51840,'d1550500000000ca80')]:
            self.assertEqual(history_request(count).hex(), expected)
        for invalid in (None, 0, -1, 51841, True, 1.0):
            with self.assertRaises(ValueError):
                history_request(invalid)
    def test_explicit_count_only_for_history(self):
        with self.assertRaises(ValueError): capture_request('history')
        with self.assertRaises(ValueError): capture_request('version', 10)
    def test_version_capture(self):
        raw = bytes.fromhex('d1550102010025') + bytes(9)
        self.assertEqual(version_response(raw)['version_candidate'], '2.1')
        for offset in (148,223):
            capture=Capture('version'); capture.feed(encode_blocks(raw),offset)
            self.assertEqual(replay(capture.export())['decoded']['version_candidate'],'2.1')
            self.assertEqual(replay(capture.export())['capture']['frame_times_ms'],[offset])
    def test_observed_history_sequences(self):
        for offsets,live in [([316,371,1294],'d155070019005e0531'),([90,101,1023],'d155070017005a0530')]:
            capture=Capture('history')
            for raw,offset in zip(('d15505','fffefe',live),offsets):
                capture.feed(encode_blocks(bytes.fromhex(raw)),offset)
            result=replay(capture.export())
            self.assertEqual(result['capture']['outcome'],'no_data_candidate')
            self.assertEqual(result['capture']['frame_times_ms'],offsets)
            self.assertIsNone(result['decoded'])
            self.assertEqual(len(result['capture']['frames_hex']),3)
    def test_observed_cranking_no_data(self):
        for offset in (336,180):
            capture=Capture('cranking'); capture.feed(encode_blocks(bytes.fromhex('d15503ff')),offset)
            result=replay(capture.export())
            self.assertEqual(result['decoded'],{'no_data':True})
            self.assertEqual(result['capture']['frame_times_ms'],[offset])
    def test_replay_timing_validation(self):
        capture=Capture('version'); capture.feed(encode_blocks(bytes.fromhex('d155010201')),148)
        raw=capture.export()
        for offsets in ([],[-1],[1.5],[True]):
            with self.assertRaises(ValueError): replay({**raw,'frame_times_ms':offsets})
        del raw['frame_times_ms']
        self.assertIsNone(replay(raw)['capture']['frame_times_ms'])
