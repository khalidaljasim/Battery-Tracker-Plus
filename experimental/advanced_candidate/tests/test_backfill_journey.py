"""Independent Beta 11 regression fixtures; no hardware or production changes."""
import unittest
from datetime import datetime, timedelta, timezone
import test_manager
from test_local import encode_blocks

class BackfillTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=test_manager.ManagerTests.asyncSetUp

    async def test_plan_interior_and_tail_no_io(self):
        now=datetime(2026,12,15,7,31,tzinfo=timezone.utc)
        # Nominal missing slots: 07:21, 07:23, 07:29, 07:31.
        self.manager.history_candidate={
            (now-timedelta(minutes=m)).isoformat():{} for m in (12,6,4)}
        before=dict(self.manager.history_candidate)
        result=await self.manager.plan_history_sync(now,cap=2)
        preview=result['backfill_preview']
        self.assertEqual(preview['missing_slots_candidate'],4)
        self.assertEqual([(p['start_offset'],p['end_offset']) for p in preview['ranges']],[(0,2),(4,6)])
        self.assertEqual([p['request_hex'] for p in preview['ranges']],
                         ['d15505000000000002','d15505000004000006'])
        self.assertFalse(preview['automatic_execution'])
        self.assertFalse(preview['timestamps_hardware_validated'])
        self.assertEqual(self.manager.history_candidate,before)
        self.assertEqual(self.calls,[])
        self.assertIsNone(self.storage.value)

    async def test_no_anchor_and_off_grid_do_not_plan(self):
        now=datetime(2026,12,15,7,31,tzinfo=timezone.utc)
        self.assertEqual((await self.manager.plan_history_sync(now))['backfill_preview']['reason'],'no_archive_anchor')
        self.manager.history_candidate={(now-timedelta(minutes=3)).isoformat():{}}
        result=(await self.manager.plan_history_sync(now))['backfill_preview']
        self.assertEqual(result['reason'],'off_grid_archive')
        self.assertEqual(result['ranges'],[])
        self.assertEqual(self.calls,[])

    async def test_old_missing_slots_and_bounded_plan(self):
        now=datetime(2026,12,15,7,31,tzinfo=timezone.utc)
        self.manager.history_candidate={(now-timedelta(minutes=120000)).isoformat():{}}
        preview=(await self.manager.plan_history_sync(now,cap=1))['backfill_preview']
        self.assertEqual(preview['missing_slots_candidate'],60000)
        self.assertEqual(preview['outside_nominal_retention_slots'],8160)
        self.assertTrue(preview['truncated'])
        self.assertEqual(len(preview['ranges']),100)
        self.assertEqual(preview['ranges'][0]['start_offset'],0)
        self.assertEqual(preview['ranges'][-1]['end_offset'],100)
        self.assertEqual(self.calls,[])

class JourneyCorrectionTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=test_manager.ManagerTests.asyncSetUp

    async def capture(self,payload,anchor,count):
        self.client.frames=[encode_blocks(bytes.fromhex('d15505')+count.to_bytes(2,'big')),
                            encode_blocks(payload+bytes.fromhex('fffefe'))]
        await self.manager.run('history',enable=True,history_records=10,timeout=.1)
        await self.manager.analyze_history(payload,first_timestamp=anchor,newest_first=False)

    async def test_irregular_new_point_invalidates_old_candidate(self):
        anchor=datetime(2026,1,1,tzinfo=timezone.utc)
        await self.capture(bytes.fromhex('5325e1525325e1505325e15400030005'),anchor,3)
        self.assertEqual((await self.manager.journey_summary())['journey_count_candidate'],1)
        await self.capture(bytes.fromhex('5325e150'),anchor+timedelta(minutes=1),1)
        summary=await self.manager.journey_summary()
        self.assertTrue(summary['available'])
        self.assertEqual(summary['journey_count_candidate'],0)
        self.assertEqual(summary['journeys'],[])
        self.assertEqual(summary['source'],'persistent_candidate_archive')
        self.manager.journey_points={}
        self.manager.journey_candidate={}
        await self.manager.load()
        self.assertEqual((await self.manager.journey_summary())['journey_count_candidate'],0)

    async def test_unanchored_control_marker_is_barrier(self):
        # Zero marker ends an explicitly anchored stream. Later independently
        # anchored points cannot silently remove that unknown discontinuity.
        anchor=datetime(2026,1,1,tzinfo=timezone.utc)
        await self.capture(bytes.fromhex('5325e1525325e15000000000'),anchor,3)
        await self.capture(bytes.fromhex('5325e15400030005'),anchor+timedelta(minutes=4),1)
        summary=await self.manager.journey_summary()
        self.assertEqual(summary['journey_count_candidate'],0)
        self.assertTrue(summary['unresolved_discontinuities'])
