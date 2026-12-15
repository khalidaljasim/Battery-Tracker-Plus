"""Run against the actual manager fixture, before and after the fix."""
import asyncio
import unittest
from datetime import datetime,timezone
from unittest.mock import patch
from test_manager import ManagerTests as Fixture
from test_local import encode_blocks

class SkippedHistoryTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=Fixture.asyncSetUp

    async def test_skipped_tick_visible_after_reload(self):
        real_sleep=asyncio.sleep
        second=asyncio.Event()
        count=0
        async def sleep(_):
            nonlocal count
            count+=1
            if count==1: return
            second.set()
            await asyncio.Future()
        with patch('btr_dev.manager.asyncio.sleep',new=sleep):
            await self.manager.start_history_schedule(enable=True)
            try:
                async with self.lock:
                    await real_sleep(0)
                    self.assertEqual(self.manager.history_schedule_status()['last_result'],'busy_skipped')
                    self.assertEqual(self.calls,[])
                await asyncio.wait_for(second.wait(),1)
                before=await self.manager.history_coverage()
                self.assertEqual(len(before['scheduled_attempts']),1)
                row=before['scheduled_attempts'][0]
                self.assertEqual(row['outcome'],'busy_skipped')
                self.assertLessEqual(row['window_start_utc'],row['window_end_utc'])
                self.assertFalse(row['coverage_verified'])
                self.assertEqual(before['archive_count'],0)
                self.assertEqual(self.calls,[])
            finally:
                await self.manager.stop_history_schedule()
        self.manager.scheduled_attempts=[]
        await self.manager.load()
        self.assertEqual((await self.manager.history_coverage())['scheduled_attempts'],before['scheduled_attempts'])

    async def test_explicit_tail_without_inserting_rows(self):
        self.manager.history_candidate={'2026-12-14T16:00:00+00:00':{},
            '2026-12-14T16:06:00+00:00':{}}
        end=datetime(2026,12,14,16,12,tzinfo=timezone.utc)
        report=await self.manager.history_coverage(through=end)
        self.assertEqual(report['missing_slots_candidate'],2)
        self.assertEqual(report['trailing_uncovered']['missing_slots_candidate'],3)
        self.assertEqual(report['trailing_uncovered']['first_missing'],'2026-12-14T16:08:00+00:00')
        self.assertEqual(report['trailing_uncovered']['last_missing'],'2026-12-14T16:12:00+00:00')
        self.assertEqual(len(self.manager.history_candidate),2)
        self.assertEqual(self.calls,[])

    async def test_clean_capture_and_failure_never_imply_coverage(self):
        from datetime import timedelta
        self.manager._history_interval=900
        start=datetime.now(timezone.utc)-timedelta(minutes=15)
        self.client.frames=[encode_blocks(bytes.fromhex('d155050001')),encode_blocks(bytes.fromhex('5325e150fffefe'))]
        await self.manager._history_tick(start,datetime.now(timezone.utc))
        self.assertEqual(self.manager.scheduled_attempts[-1]['outcome'],'end_marker_candidate')
        self.assertFalse(self.manager.scheduled_attempts[-1]['coverage_verified'])
        self.assertEqual(self.manager.history_candidate,{})
        self.client.frames=[encode_blocks(bytes.fromhex('d155050000'))]
        await self.manager._history_tick(start,datetime.now(timezone.utc))
        self.assertEqual(self.manager.scheduled_attempts[-1]['outcome'],'no_data_candidate')
        self.assertEqual(self.manager.history_candidate,{})
        self.assertEqual(len(self.calls),4)
