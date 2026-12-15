"""Honda offset header evidence and guarded observation regression."""
import unittest
import test_manager
from test_local import FakeClient, encode_blocks
from btr_dev.capture import capture_session
from btr_dev.report import replay
from btr_dev.sync import ordinary_history_span

HONDA_HEADER=bytes.fromhex('aa3db3a4c31d90fa94419d09a91b6d5d')
BODY10=bytes.fromhex('5325e150')*10
BODY15=bytes.fromhex('5325e150')*15
END=bytes.fromhex('fffefe')

class OffsetObservationTests(unittest.IsolatedAsyncioTestCase):
    async def capture(self, frames, **kw):
        client=FakeClient(frames)
        report=await capture_session(client,'history',explicitly_enabled=True,
            history_records=10,history_start_offset=5,timeout=.1,**kw)
        self.assertEqual(client.operations[-1],'unsubscribe')
        return report

    async def test_original_header_still_fails_closed(self):
        r=await self.capture([HONDA_HEADER,encode_blocks(BODY10+END)])
        self.assertEqual(r['outcome'],'history_bound_mismatch')
        self.assertEqual(r['frames_hex'],[HONDA_HEADER.hex()])
        self.assertEqual(r['advertised_count_candidate'],15)

    async def test_two_hypotheses_raw_only(self):
        for body,count in ((BODY10,10),(BODY15,15)):
            with self.subTest(count=count):
                r=await self.capture([HONDA_HEADER,encode_blocks(body+END)],raw_offset_probe=True)
                self.assertEqual(r['outcome'],'end_marker_candidate')
                self.assertEqual(r['request_hex'],'d1550500000500000f')
                self.assertEqual(r['advertised_count_candidate'],15)
                self.assertTrue(r['raw_offset_probe'])
                self.assertEqual(r['max_retained_bytes'],320)
                result=replay(r)
                self.assertIsNone(result['decoded'])
                self.assertEqual(result['offset_observation']['ordinary_record_count_candidate'],count)
                self.assertEqual(result['offset_observation']['matches_requested_span'],count==10)
                self.assertEqual(result['offset_observation']['matches_header_value'],count==15)
                self.assertFalse(result['offset_observation']['offset_semantics_verified'])
                self.assertIsNone(ordinary_history_span(r))
                self.assertIsNone(replay(r,history_payload=body)['decoded'])

    async def test_unexpected_header_and_byte_limit(self):
        for header in ('d155050010','d15505ca80'):
            r=await self.capture([encode_blocks(bytes.fromhex(header)),encode_blocks(BODY10+END)],raw_offset_probe=True)
            self.assertEqual(r['outcome'],'history_bound_mismatch')
            self.assertEqual(len(r['frames_hex']),1)
        r=await self.capture([HONDA_HEADER,encode_blocks(bytes(320))],raw_offset_probe=True)
        self.assertEqual(r['outcome'],'limit')
        self.assertEqual(len(r['frames_hex']),1)
        self.assertIsNone(replay(r)['offset_observation']['ordinary_record_count_candidate'])

    async def test_probe_cap_and_approval(self):
        for kw in ({'history_start_offset':0},{'history_start_offset':11},
                   {'history_records':11},{'timeout':46},{'explicitly_enabled':False}):
            args={'history_records':10,'history_start_offset':5,'timeout':.1,
                  'explicitly_enabled':True,'raw_offset_probe':True,**kw}
            client=FakeClient([])
            with self.assertRaises((ValueError,PermissionError)):
                await capture_session(client,'history',**args)
            self.assertEqual(client.operations,[])

    async def test_event_or_ambiguous_body_not_counted(self):
        for body in (bytes.fromhex('5325e152')*10+END, BODY10+END+b'\x01'):
            r=await self.capture([HONDA_HEADER,encode_blocks(body)],raw_offset_probe=True)
            self.assertIsNone(replay(r)['offset_observation']['ordinary_record_count_candidate'])

class OffsetManagerTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=test_manager.ManagerTests.asyncSetUp

    async def test_probe_isolated_from_normal_capture_and_archive(self):
        self.client.frames=[encode_blocks(bytes.fromhex('d155050001')),encode_blocks(bytes.fromhex('5325e150')+END)]
        await self.manager.run('history',enable=True,history_records=10,timeout=.1)
        before=dict(self.manager.latest)
        candidate=dict(self.manager.last_candidate)
        self.client.frames=[HONDA_HEADER,encode_blocks(BODY10+END)]
        result=await self.manager.run('history',enable=True,history_records=10,history_start_offset=5,timeout=.1,raw_offset_probe=True)
        self.assertEqual(self.manager.latest,before)
        self.assertEqual(self.manager.last_candidate,candidate)
        self.assertEqual(self.manager.history_candidate,{})
        self.assertEqual(self.manager.journey_points,{})
        self.assertEqual(self.manager.offset_observation,result)
        self.manager.offset_observation=None
        await self.manager.load()
        self.assertEqual(self.manager.offset_observation,result)
        self.assertIsNone(result['report']['decoded'])
