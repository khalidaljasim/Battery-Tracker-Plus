import unittest
from datetime import datetime, timezone, timedelta
from btr_dev.sync import plan_history, ordinary_history_span
from btr_dev.report import replay
from btr_dev.capture import Capture
from test_local import encode_blocks

class SyncTests(unittest.TestCase):
    def test_planner_cap_overlap_and_no_write(self):
        now = datetime(2026,12,14,16,5,tzinfo=timezone.utc)
        result = plan_history(now, now-timedelta(minutes=11))
        self.assertEqual(result['desired_count_candidate'],15)
        self.assertEqual(result['requested_count'],10)
        self.assertEqual(result['request_hex'],'d1550500000000000a')
        self.assertFalse(result['automatic_execution'])
        self.assertEqual(plan_history(now,None,cap=51840)['requested_count'],51840)
        with self.assertRaises(ValueError): plan_history(now,now+timedelta(seconds=1))
    def test_actual_bounded_hardware_vectors(self):
        for body,live in (
            ('ecac1ded89b6d004c4ed571760ed3d34ecac1ded89b6d004c4ed571760ed3d34823022cd445c7c599f6a4082d6eb62aa','8981b8da342ae43c31e9f08a546fc0ff'),
            ('32463810574f7cbe2be0a0d2a5c4d28c1851ccf733f000eb6ead4fd472db5d69d1ac8a90bcd2e3c901649c01603f0a4e','f1d8ef29082e7f3f4f9a1923ec1e10c2')):
            c=Capture('history',requested_records=10)
            for frame in ('068eb35a885f35df3b96ff0edcc978e7',body,live):
                c.feed(bytes.fromhex(frame))
            result=replay(c.export())
            self.assertEqual(len(result['decoded']['records']),10)
            self.assertTrue(all(r['timestamp'] is None for r in result['decoded']['records']))
            self.assertEqual(result['decoded']['anchor_source'],'unknown')
    def test_event_or_wrong_count_not_automatically_decoded(self):
        for body in ('5315e182fffefe','5315e1805315e180fffefe'):
            c=Capture('history',requested_records=1)
            c.feed(encode_blocks(bytes.fromhex('d155050001')))
            c.feed(encode_blocks(bytes.fromhex(body)))
            self.assertIsNone(ordinary_history_span(c.export()))
    def test_failure_not_promoted(self):
        c=Capture('history',requested_records=1)
        c.feed(encode_blocks(bytes.fromhex('d155050001')))
        c.feed(encode_blocks(bytes.fromhex('5315e180fffefe')))
        self.assertIsNone(replay({**c.export(),'outcome':'timeout'})['decoded'])
