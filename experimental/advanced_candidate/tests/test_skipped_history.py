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


    async def test_failed_save_retained_and_retry_on_stop(self):
        from datetime import timedelta
        now=datetime.now(timezone.utc)
        old=self.storage.async_save
        async def fail(data): raise OSError('fixture')
        self.storage.async_save=fail
        # Simulate a capture failure without a new connection.
        async def failure(*args,**kwargs): raise OSError('fixture capture')
        with patch.object(self.manager,'run',side_effect=failure):
            await self.manager._history_tick(now-timedelta(minutes=15),now)
        r=await self.manager.history_coverage()
        self.assertEqual(r['scheduled_attempts'][-1]['outcome'],'OSError')
        self.assertEqual(r['scheduled_attempts_save_error'],'OSError')
        self.assertEqual(self.manager.history_candidate,{})
        self.storage.async_save=old
        await self.manager.stop_history_schedule()
        self.assertIsNone(self.manager.history_schedule_status()['scheduled_attempts_save_error'])
        await self.manager.load()
        self.assertEqual(self.manager.scheduled_attempts[-1]['outcome'],'OSError')
        self.assertEqual(self.calls,[])

    async def test_cancel_pending_skip_then_stop_persists(self):
        real_sleep=asyncio.sleep
        async def wake(_): return
        with patch('btr_dev.manager.asyncio.sleep',new=wake):
            await self.manager.start_history_schedule(enable=True)
            async with self.lock:
                await real_sleep(0)
                self.assertEqual(self.manager.history_schedule_status()['last_result'],'busy_skipped')
                stop=asyncio.create_task(self.manager.stop_history_schedule())
                await real_sleep(0)
            await asyncio.wait_for(stop,1)
        await self.manager.load()
        self.assertEqual(self.manager.scheduled_attempts[-1]['outcome'],'busy_skipped')
        self.assertEqual(self.calls,[])

    async def test_cancel_during_capture_is_not_coverage(self):
        now=datetime.now(timezone.utc)
        entered=asyncio.Event()
        async def wait(*args,**kwargs):
            entered.set()
            await asyncio.Future()
        with patch.object(self.manager,'run',side_effect=wait):
            task=asyncio.create_task(self.manager._history_tick(now,now))
            await entered.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        await self.manager.stop_history_schedule()
        await self.manager.load()
        self.assertEqual(self.manager.scheduled_attempts[-1]['outcome'],'cancelled')
        self.assertFalse(self.manager.scheduled_attempts[-1]['coverage_verified'])
        self.assertEqual(self.manager.history_candidate,{})

    async def test_bounded_restore_and_unknown_tail(self):
        from datetime import timedelta
        from btr_dev.history_ledger import LIMIT
        now=datetime.now(timezone.utc)
        for i in range(LIMIT+3):
            self.manager._append_history_attempt(now+timedelta(seconds=i),now,'busy_skipped')
        await self.manager.stop_history_schedule()
        self.manager.scheduled_attempts=[]
        await self.manager.load()
        r=await self.manager.history_coverage(through=now)
        self.assertEqual(len(r['scheduled_attempts']),LIMIT)
        self.assertEqual(r['scheduled_attempts_dropped'],3)
        self.assertFalse(r['scheduled_attempts'][-1]['window_clock_valid'])
        self.assertIsNone(r['trailing_uncovered']['missing_slots_candidate'])
        self.assertEqual(r['trailing_uncovered']['reason'],'no_archive_anchor')
        self.assertEqual(self.calls,[])
        with self.assertRaises(ValueError):
            await self.manager.history_coverage(through=datetime(2026,1,1))

    async def test_ha_coverage_action_exposes_through(self):
        # HA runtime is not installed in this suite. Verify the actual overlay
        # source and native action description, not a guessed service ID.
        import ast
        from pathlib import Path
        import yaml
        root=Path(__file__).resolve().parents[1]/'overlay/custom_components/bm7'
        services=yaml.safe_load((root/'services_advanced.yaml').read_text())
        self.assertIn('through',services['experimental_history_coverage']['fields'])
        tree=ast.parse((root/'advanced.py').read_text())
        handlers=[n for n in ast.walk(tree) if isinstance(n,ast.AsyncFunctionDef) and n.name=='coverage']
        self.assertEqual(len(handlers),1)
        calls=[n for n in ast.walk(handlers[0]) if isinstance(n,ast.Call)
               and isinstance(n.func,ast.Attribute) and n.func.attr=='history_coverage']
        self.assertEqual(len(calls),1)
        self.assertIn('through',[k.arg for k in calls[0].keywords])
