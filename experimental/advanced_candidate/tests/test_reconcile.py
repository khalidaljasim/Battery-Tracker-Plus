import unittest
from datetime import datetime, timezone, timedelta
from btr_dev.capture import Capture
from btr_dev.sync import apk_request_reference, ordinary_timestamp_candidate
from btr_dev.reconcile import merge_ordinary
from test_local import encode_blocks

class ReconcileTests(unittest.TestCase):
    def capture(self, raw):
        c=Capture('history',requested_records=len(raw)//4)
        c.feed(encode_blocks(bytes.fromhex('d15505')+(len(raw)//4).to_bytes(2,'big')))
        c.feed(encode_blocks(raw+bytes.fromhex('fffefe')))
        return c.export()
    def test_reference_and_ordinary_index(self):
        now=datetime(2026,12,14,19,5,59,tzinfo=timezone(timedelta(hours=3)))
        anchor=apk_request_reference(now)
        self.assertEqual(anchor.isoformat(),'2026-12-14T16:05:00+00:00')
        c=self.capture(bytes.fromhex('5315e1805325e180'))
        records=ordinary_timestamp_candidate(c,anchor)
        self.assertEqual(records[1].timestamp,anchor-timedelta(minutes=2))
    def test_overlap_and_atomic_conflict(self):
        anchor=datetime(2026,12,14,16,4,tzinfo=timezone.utc)
        c=self.capture(bytes.fromhex('5315e1805325e180'))
        a=merge_ordinary({},c,anchor,reference_source='synthetic')
        self.assertEqual(a['inserted'],2)
        b=merge_ordinary(a['records'],c,anchor,reference_source='synthetic')
        self.assertEqual(b['duplicates'],2)
        self.assertEqual(b['inserted'],0)
        conflict=self.capture(bytes.fromhex('5315e1805335e180'))
        d=merge_ordinary(a['records'],conflict,anchor,reference_source='synthetic')
        self.assertFalse(d['committed'])
        self.assertEqual(d['records'],a['records'])
    def test_no_event_or_naive_reference(self):
        c=self.capture(bytes.fromhex('5315e182'))
        with self.assertRaises(ValueError):
            ordinary_timestamp_candidate(c,datetime.now(timezone.utc))
        with self.assertRaises(ValueError):
            apk_request_reference(datetime(2026,12,14))
