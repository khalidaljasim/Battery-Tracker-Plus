import asyncio
from contextlib import asynccontextmanager
import json
import unittest
from btr_dev.manager import AdvancedManager
from test_local import FakeClient, encode_blocks

class Store:
    def __init__(self): self.value=None
    async def async_load(self): return self.value
    async def async_save(self, data): self.value=json.loads(json.dumps(data))

class ManagerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.lock=asyncio.Lock(); self.storage=Store(); self.calls=[]
        self.client=FakeClient([encode_blocks(bytes.fromhex('d155010123'))])
        @asynccontextmanager
        async def connect():
            self.calls.append('connect')
            try: yield self.client
            finally: self.calls.append('disconnect')
        self.manager=AdvancedManager(self.lock,connect,self.storage)
    async def test_capture_persistence(self):
        result=await self.manager.run('version',enable=True,timeout=.1)
        self.assertEqual(result['capture']['outcome'],'response_candidate')
        self.assertEqual(self.calls,['connect','disconnect'])
        self.assertFalse(self.manager.summary()['version']['hardware_validated'])
        self.manager.latest={}; await self.manager.load()
        self.assertEqual(self.manager.latest['version'],result)
    async def test_guard_before_connect(self):
        for kwargs in ({'kind':'version'}, {'kind':'charging_stage_1','enable':True}):
            with self.assertRaises(PermissionError): await self.manager.run(**kwargs)
        self.assertEqual(self.calls,[])
    async def test_serializes_against_normal_poll(self):
        async with self.lock:
            task=asyncio.create_task(self.manager.run('version',enable=True,timeout=.1))
            await asyncio.sleep(.01)
            self.assertEqual(self.calls,[])
        await task
        self.assertEqual(self.calls,['connect','disconnect'])
    async def test_cancel_releases_lock(self):
        self.client.frames=[]
        task=asyncio.create_task(self.manager.run('version',enable=True,timeout=5))
        await asyncio.sleep(.01);task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertFalse(self.lock.locked());self.assertEqual(self.calls,['connect','disconnect'])
    async def test_timeout_preserved(self):
        self.client.frames=[]
        result=await self.manager.run('version',enable=True,timeout=.01)
        self.assertEqual(result['capture']['outcome'],'timeout')
        self.assertEqual(self.storage.value['latest']['version']['capture']['outcome'],'timeout')
    async def test_closed_manager_rejects_queued_requests(self):
        async with self.lock:
            close_task=asyncio.create_task(self.manager.close())
            await asyncio.sleep(.01)
            run_task=asyncio.create_task(self.manager.run('version',enable=True,timeout=.1))
        await close_task
        with self.assertRaises(RuntimeError): await run_task
        self.assertEqual(self.calls,[])
        self.manager.reopen()
        await self.manager.run('version',enable=True,timeout=.1)
    async def test_listener_after_save(self):
        called=[]
        unsubscribe=self.manager.subscribe(lambda:called.append(self.storage.value is not None))
        await self.manager.run('version',enable=True,timeout=.1)
        unsubscribe()
        await self.manager.run('version',enable=True,timeout=.1)
        self.assertEqual(called,[True])

    async def test_timeout_retains_previous_candidate(self):
        await self.manager.run('version',enable=True,timeout=.1)
        self.client.frames=[]
        await self.manager.run('version',enable=True,timeout=.01)
        self.assertEqual(self.manager.read('version')['capture']['outcome'],'timeout')
        self.assertEqual(self.manager.read('version',candidate=True)['capture']['outcome'],'response_candidate')
    async def test_history_analysis_with_explicit_anchor(self):
        from datetime import datetime, timezone
        payload=bytes.fromhex('5325e1525325e1505325e15400030005')
        self.client.frames=[encode_blocks(bytes.fromhex('d155050003')),encode_blocks(payload+bytes.fromhex('fffefe'))]
        await self.manager.run('history',enable=True,history_records=10,timeout=.1)
        report=await self.manager.analyze_history(payload,first_timestamp=datetime(2026,1,1,tzinfo=timezone.utc),newest_first=False)
        self.assertEqual(report['decoded']['trips'][0]['duration_seconds'],240)
        self.assertFalse(report['decoded']['timestamps_hardware_validated'])
        self.assertEqual(self.storage.value['last_candidate']['history']['report'],report)
    async def test_late_frames_preserved(self):
        self.client.frames=[encode_blocks(bytes.fromhex('d155010123')),encode_blocks(bytes.fromhex('d155070018005e053100000000000000'))]
        result=await self.manager.run('version',enable=True,timeout=.1)
        self.assertEqual(len(result['capture']['frames_hex']),2)
        self.assertEqual(len(result['capture']['frame_times_ms']),2)
    async def test_disconnect_failure_preserves_capture(self):
        @asynccontextmanager
        async def connect():
            yield self.client
            raise TimeoutError('simulated disconnect failure')
        self.manager.connect=connect
        result=await self.manager.run('version',enable=True,timeout=.1)
        self.assertEqual(result['session_error'],'TimeoutError')
        self.assertTrue(result['capture']['frames_hex'])
    async def test_connection_failure_recorded(self):
        @asynccontextmanager
        async def connect():
            raise TimeoutError('simulated connection failure')
            yield
        self.manager.connect=connect
        result=await self.manager.run('version',enable=True,timeout=.1)
        self.assertEqual(result['capture']['outcome'],'session_error')
        self.assertEqual(result['session_error'],'TimeoutError')

    async def test_cancel_preserves_partial_and_previous_candidate(self):
        await self.manager.run('version',enable=True,timeout=.1)
        previous=self.manager.read('version',candidate=True)
        self.client.frames=[encode_blocks(bytes.fromhex('d155070018005e053100000000000000'))]
        task=asyncio.create_task(self.manager.run('version',enable=True,timeout=5))
        while len(self.client.operations)<5:
            await asyncio.sleep(.001)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        latest=self.storage.value['latest']['version']
        self.assertEqual(latest['capture']['outcome'],'cancelled')
        self.assertEqual(len(latest['capture']['frames_hex']),1)
        self.assertIsNone(latest['report']['decoded'])
        self.assertEqual(self.storage.value['last_candidate']['version'],previous)
        self.assertFalse(self.lock.locked())
        self.assertEqual(self.client.operations[-1],'unsubscribe')

    async def test_persistent_candidate_archive(self):
        from datetime import datetime, timezone
        self.client.frames=[encode_blocks(bytes.fromhex('d155050002')),
            encode_blocks(bytes.fromhex('5315e1805325e180fffefe'))]
        await self.manager.run('history',enable=True,history_records=2,timeout=.1)
        anchor=datetime(2026,12,14,16,4,tzinfo=timezone.utc)
        preview=await self.manager.reconcile_history(anchor,reference_source='fixture')
        self.assertFalse(preview['persisted'])
        self.assertEqual(self.manager.history_candidate,{})
        saved=await self.manager.reconcile_history(anchor,reference_source='fixture',commit=True)
        self.assertTrue(saved['persisted'])
        self.assertEqual(saved['inserted'],2)
        self.manager.history_candidate={}
        await self.manager.load()
        self.assertEqual(len(self.manager.history_candidate),2)
        duplicate=await self.manager.reconcile_history(anchor,reference_source='fixture',commit=True)
        self.assertEqual(duplicate['duplicates'],2)

    async def test_archive_pagination_and_planning_are_offline(self):
        from datetime import datetime, timezone, timedelta
        anchor = datetime(2026,12,14,16,4,tzinfo=timezone.utc)
        self.manager.history_candidate = {
            (anchor-timedelta(minutes=2*i)).isoformat():
                {'timestamp':(anchor-timedelta(minutes=2*i)).isoformat(),
                 'raw_hex':'5315e180','timestamps_hardware_validated':False}
            for i in range(3)}
        first = await self.manager.read_history_archive(limit=2)
        self.assertEqual(len(first['records']),2)
        self.assertEqual(first['archive_count'],3)
        second = await self.manager.read_history_archive(
            limit=2,before=datetime.fromisoformat(first['next_before']))
        self.assertEqual(len(second['records']),1)
        self.assertIsNone(second['next_before'])
        self.assertNotEqual(first['records'][-1],second['records'][0])
        plan = await self.manager.plan_history_sync(anchor+timedelta(minutes=6))
        self.assertEqual(plan['desired_count_candidate'],12)
        self.assertEqual(plan['requested_count'],10)
        self.assertFalse(plan['automatic_execution'])
        self.assertEqual(self.calls,[])
        with self.assertRaises(ValueError):
            await self.manager.plan_history_sync(anchor,cap=11)
        with self.assertRaises(ValueError):
            await self.manager.read_history_archive(limit=501)
        with self.assertRaises(ValueError):
            await self.manager.read_history_archive(before=datetime(2026,12,14))
        await self.manager.close()
        with self.assertRaises(RuntimeError):
            await self.manager.read_history_archive()

    async def test_empty_archive_plan(self):
        from datetime import datetime, timezone
        self.assertEqual((await self.manager.read_history_archive())['records'],[])
        plan = await self.manager.plan_history_sync(datetime(2026,12,14,tzinfo=timezone.utc))
        self.assertEqual(plan['desired_count_candidate'],51840)
        self.assertEqual(plan['requested_count'],10)
        self.assertIsNone(plan['latest_candidate_utc'])
        self.assertEqual(self.calls,[])

    async def test_schedule_requires_opt_in_and_stops(self):
        with self.assertRaises(PermissionError):
            await self.manager.start_history_schedule()
        with self.assertRaises(ValueError):
            await self.manager.start_history_schedule(enable=True,interval_seconds=899)
        result = await self.manager.start_history_schedule(enable=True)
        self.assertTrue(result['running'])
        self.assertFalse(result['automatic_import'])
        with self.assertRaises(RuntimeError):
            await self.manager.start_history_schedule(enable=True)
        await self.manager.close()
        self.assertFalse(self.manager.history_schedule_status()['running'])
        self.assertEqual(self.calls,[])

    async def test_journey_summary_requires_anchor(self):
        result = await self.manager.journey_summary()
        self.assertFalse(result['available'])
        self.manager.last_candidate['history'] = {'report':{'decoded':{
            'anchor_source':'caller_supplied','trips':[{'duration_seconds':120}]}}}
        result = await self.manager.journey_summary()
        self.assertEqual(result['journey_count_candidate'],1)
        self.assertEqual(result['total_duration_seconds_candidate'],120)
        self.assertFalse(result['timestamps_hardware_validated'])
        self.assertEqual(self.calls,[])

    async def test_journey_archive_survives_capture_and_reload(self):
        from datetime import datetime, timezone
        payload=bytes.fromhex('5325e1525325e1505325e15400030005')
        self.client.frames=[encode_blocks(bytes.fromhex('d155050003')),
            encode_blocks(payload+bytes.fromhex('fffefe'))]
        await self.manager.run('history',enable=True,history_records=10,timeout=.1)
        anchor=datetime(2026,1,1,tzinfo=timezone.utc)
        for _ in range(2):
            await self.manager.analyze_history(payload,first_timestamp=anchor,newest_first=False)
        self.assertEqual((await self.manager.journey_summary())['journey_count_candidate'],1)
        self.client.frames=[encode_blocks(bytes.fromhex('d155050000'))]
        await self.manager.run('history',enable=True,history_records=10,timeout=.1)
        self.manager.journey_candidate={}
        await self.manager.load()
        self.assertEqual((await self.manager.journey_summary())['journey_count_candidate'],1)

    async def test_capture_save_failure_rolls_back_memory(self):
        async def fail(data):
            raise OSError('fixture')
        self.storage.async_save=fail
        with self.assertRaises(OSError):
            await self.manager.run('version',enable=True,timeout=.1)
        self.assertEqual(self.manager.latest,{})
        self.assertEqual(self.manager.last_candidate,{})

    async def test_schedule_persistence_and_explicit_stop(self):
        await self.manager.start_history_schedule(enable=True,persist=True)
        self.assertTrue(self.manager.history_schedule_status()['restart_persistence'])
        await self.manager.close()
        self.assertIsNotNone(self.storage.value['history_schedule'])
        self.manager.reopen()
        await self.manager.load()
        await self.manager.restore_history_schedule()
        self.assertTrue(self.manager.history_schedule_status()['running'])
        await self.manager.stop_history_schedule()
        self.assertIsNone(self.storage.value['history_schedule'])
        self.assertEqual(self.calls,[])

    async def test_automatic_candidate_import_is_bounded_and_deduplicated(self):
        self.client.frames=[encode_blocks(bytes.fromhex('d155050002')),
            encode_blocks(bytes.fromhex('5315e1805325e180fffefe'))]
        await self.manager.start_history_schedule(enable=True,auto_import=True,reference_timezone='UTC')
        try:
            record=await self.manager.run('history',enable=True,history_records=10,timeout=.1)
            self.assertEqual(await self.manager._import_scheduled_record(record),'candidate_imported')
            self.assertEqual(len(self.manager.history_candidate),2)
            self.assertEqual(await self.manager._import_scheduled_record(record),'candidate_imported')
            self.assertEqual(len(self.manager.history_candidate),2)
            self.assertTrue(all(not r['timestamps_hardware_validated'] for r in self.manager.history_candidate.values()))
        finally:
            await self.manager.stop_history_schedule()

    async def test_coverage_reports_missing_slots_without_ble(self):
        self.manager.history_candidate = {
            '2026-12-14T16:00:00+00:00': {},
            '2026-12-14T16:06:00+00:00': {}}
        report = await self.manager.history_coverage()
        self.assertEqual(report['missing_slots_candidate'],2)
        self.assertFalse(report['coverage_guaranteed'])
        self.assertEqual(self.calls,[])

    async def test_journey_across_two_captures(self):
        from datetime import datetime,timezone,timedelta
        anchor=datetime(2026,1,1,tzinfo=timezone.utc)
        for payload,stamp in [(bytes.fromhex('5325e1525325e150'),anchor),
                              (bytes.fromhex('5325e1505325e15400030005'),anchor+timedelta(minutes=2))]:
            self.client.frames=[encode_blocks(bytes.fromhex('d155050002')),encode_blocks(payload+bytes.fromhex('fffefe'))]
            await self.manager.run('history',enable=True,history_records=10,timeout=.1)
            await self.manager.analyze_history(payload,first_timestamp=stamp,newest_first=False)
        self.assertEqual((await self.manager.journey_summary())['journey_count_candidate'],1)
        self.assertEqual((await self.manager.journey_summary())['total_duration_seconds_candidate'],240)

    async def test_legacy_scheduled_anchor_requires_review(self):
        from datetime import datetime,timezone
        stamp=datetime(2026,1,1,tzinfo=timezone.utc).isoformat()
        self.manager.history_candidate={stamp:{'raw_hex':'5315e180','reference_source':'scheduled_apk_request_time_candidate'}}
        self.client.frames=[encode_blocks(bytes.fromhex('d155050001')),encode_blocks(bytes.fromhex('5315e180fffefe'))]
        await self.manager.start_history_schedule(enable=True,auto_import=True,reference_timezone='UTC')
        try:
            record=await self.manager.run('history',enable=True,history_records=10,timeout=.1)
            self.assertEqual(await self.manager._import_scheduled_record(record),'legacy_anchor_review_required')
            self.assertEqual(len(self.manager.history_candidate),1)
        finally:
            await self.manager.stop_history_schedule()

    async def test_alarm_persistence_and_fresh_values(self):
        self.assertEqual(await self.manager.observe_soc_locked(50,now_epoch=1000),[])
        await self.manager.configure_alarms(enabled=True,thresholds=[60,80])
        async with self.lock:
            events=await self.manager.observe_soc_locked(75,now_epoch=1000)
            self.assertEqual([e['threshold_percent'] for e in events],[80])
            self.assertEqual(await self.manager.observe_soc_locked(75,now_epoch=1301),[])
            self.assertEqual(await self.manager.observe_soc_locked(None,now_epoch=1302),[])
            await self.manager.observe_soc_locked(90,now_epoch=1303)
        await self.manager.load()
        async with self.lock:
            self.assertEqual(len(await self.manager.observe_soc_locked(75,now_epoch=1304)),1)
        self.assertEqual(self.calls,[])

    async def test_guided_charging_sequence(self):
        with self.assertRaises(ValueError):
            await self.manager.run('charging_stage_2',enable=True,allow_active_test=True,guided=True)
        self.assertEqual(self.calls,[])
        for stage,raw in [(1,'d1550401'),(2,'d1550402'),(3,'d15504030005640578001f')]:
            self.client.frames=[encode_blocks(bytes.fromhex(raw))]
            record=await self.manager.run(f'charging_stage_{stage}',enable=True,
                allow_active_test=True,guided=True,timeout=.1)
            self.assertEqual(record['capture']['outcome'],'response_candidate')
            self.assertEqual(self.manager.guided_status()['next_stage'],stage+1 if stage<3 else 1)
        self.assertEqual(len(self.calls),6)
        self.assertEqual(record['report']['decoded']['ripple_mv'],31)

    async def test_guided_failure_resets(self):
        self.client.frames=[encode_blocks(bytes.fromhex('d1550401'))]
        await self.manager.run('charging_stage_1',enable=True,allow_active_test=True,guided=True,timeout=.1)
        self.client.frames=[]
        await self.manager.run('charging_stage_2',enable=True,allow_active_test=True,guided=True,timeout=.01)
        self.assertEqual(self.manager.guided_status()['next_stage'],1)

    async def test_offset_capture_requires_explicit_anchor(self):
        self.client.frames=[encode_blocks(bytes.fromhex('d155050001')),encode_blocks(bytes.fromhex('5325e150fffefe'))]
        record=await self.manager.run('history',enable=True,history_records=10,history_start_offset=720,timeout=.1)
        self.assertEqual(record['capture']['history_start_offset'],720)
        self.assertEqual(record['report']['capture']['history_start_offset'],720)
        self.assertNotIn('request_reference_candidate_utc',record['report']['decoded'])
        self.assertEqual(await self.manager._import_scheduled_record(record),'offset_capture_requires_manual_anchor')
        self.assertEqual(self.manager.history_candidate,{})

    async def test_configuration_attempt_persisted_and_interrupted_recovery(self):
        async def observe(): return {'profile':0x23}
        # Use the catalogued regular lead profile so both managers reach the precondition.
        options=dict(nominal_voltage=12,battery_type=1,lead_type=1,soc_type=1,
            scene=1,curve=None,expected_current_profile=0x22,confirm_profile=0x21,enable=True)
        r=await self.manager.configure_tracker(observe,**options)
        self.assertEqual(r['outcome'],'precondition_not_met')
        self.assertEqual(self.storage.value['configuration_attempt']['outcome'],'precondition_not_met')
        self.assertEqual(self.storage.value['configuration_attempt']['target_profile'],0x21)
        self.assertEqual(self.calls,[])
        self.storage.value['configuration_attempt']['outcome']='in_progress'
        await self.manager.load()
        self.assertEqual(self.manager.configuration_attempt['outcome'],'interrupted_state_unknown')

    async def test_periodic_notifications_persist_and_no_ble(self):
        await self.manager.configure_notifications(daily_enabled=True)
        async with self.lock:
            self.assertEqual(len(await self.manager.observe_periodic_locked(94,1,13.29,now_epoch=1000)),1)
            self.assertEqual(await self.manager.observe_periodic_locked(94,1,13.29,now_epoch=33400),[])
        self.manager.notification_state={}
        await self.manager.load()
        async with self.lock:
            self.assertEqual(await self.manager.observe_periodic_locked(94,1,13.29,now_epoch=33401,soc_alarm=True),[])
            self.assertEqual(len(await self.manager.observe_periodic_locked(94,1,13.29,now_epoch=33401)),1)
        self.assertEqual(self.calls,[])

    async def test_abnormal_cranking_event_only_once(self):
        await self.manager.configure_notifications(abnormal_enabled=True)
        payload=bytes.fromhex('d155030203e8007800000001fffffe3e8532200000fffefe')
        self.client.frames=[encode_blocks(payload)]
        record=await self.manager.run('cranking',enable=True,timeout=.1)
        self.assertEqual(record['capture']['outcome'],'end_marker_candidate')
        self.assertEqual(record['notification_events'][0]['kind'],'abnormal_cranking_candidate')
        self.assertEqual(record['notification_events'][0]['voltage_v'],10)
        record=await self.manager.run('cranking',enable=True,timeout=.1)
        self.assertNotIn('notification_events',record)

    async def test_scheduled_crank_read_no_advertisement(self):
        output=[]
        self.manager.notification_sink=output.append
        history={'capture':{'outcome':'end_marker_candidate'}}
        self.client.frames=[encode_blocks(bytes.fromhex('d155030203e8007800000001fffffe3e8532200000fffefe'))]
        await self.manager.configure_notifications(abnormal_enabled=True,scheduled_crank_enabled=True)
        # No schedule, no connection.
        await self.manager._scheduled_crank_after_history(history)
        self.assertEqual(self.calls,[])
        await self.manager.start_history_schedule(enable=True)
        try:
            await self.manager._scheduled_crank_after_history({'capture':{'outcome':'timeout'}})
            self.assertEqual(self.calls,[])
            async with self.lock:
                await self.manager._scheduled_crank_after_history(history)
            self.assertEqual(self.calls,[])
            await self.manager._scheduled_crank_after_history(history)
            self.assertEqual(self.calls,['connect','disconnect'])
            self.assertEqual(len(output),1)
            self.assertEqual(output[0]['voltage_v'],10)
            self.assertEqual(self.client.operations[1],('write',bytes.fromhex('d15503'),True))
            await self.manager._scheduled_crank_after_history(history)
            self.assertEqual(len(output),1)
            self.assertEqual(len(self.calls),4)
            self.manager._guided_next=2
            self.manager._guided_deadline=asyncio.get_running_loop().time()+100
            await self.manager._scheduled_crank_after_history(history)
            self.assertEqual(len(self.calls),4)
            await self.manager.reset_guided_charging()
            # Opt out explicitly. Partial updates preserve existing staged preferences.
            await self.manager.configure_notifications(abnormal_enabled=True,scheduled_crank_enabled=False)
            self.assertTrue(self.storage.value['notification_settings']['abnormal_enabled'])
            self.assertFalse(self.storage.value['notification_settings']['scheduled_crank_enabled'])
            await self.manager._scheduled_crank_after_history(history)
            self.assertEqual(len(self.calls),4)
        finally:
            await self.manager.stop_history_schedule()

    async def test_scheduled_crank_no_data_and_cleanup_failure(self):
        output=[]
        self.manager.notification_sink=output.append
        history={'capture':{'outcome':'no_data_candidate'}}
        await self.manager.configure_notifications(abnormal_enabled=True,scheduled_crank_enabled=True)
        await self.manager.start_history_schedule(enable=True)
        try:
            self.client.frames=[encode_blocks(bytes.fromhex('d15503ff'))]
            await self.manager._scheduled_crank_after_history(history)
            self.assertEqual(self.manager.notification_status()['scheduled_crank_result'],'no_data_candidate')
            self.assertEqual(output,[])
            self.client.frames=[encode_blocks(bytes.fromhex('d155030203e8007800000001fffffe3e8532200000fffefe'))]
            async def fail(uuid): raise OSError('fixture')
            self.client.stop_notify=fail
            await self.manager._scheduled_crank_after_history(history)
            self.assertEqual(self.manager.notification_status()['scheduled_crank_result'],'capture_error')
            self.assertEqual(output,[])
        finally:
            await self.manager.stop_history_schedule()
