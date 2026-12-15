"""Per-device experimental capture orchestration; independent of HA imports."""
import asyncio
import json
import logging
from datetime import datetime, timezone
from .capture import capture_session, capture_request, CaptureCancelled, REQUESTS, validate_raw_offset_probe
from .report import replay
from .reconcile import merge_ordinary
from .protocol import MAX_HISTORY_RECORDS

_LOGGER = logging.getLogger(__name__)

class AdvancedManager:
    def __init__(self, lock, connect, storage, *, settle_seconds=0, notification_sink=None):
        self.lock = lock
        self.connect = connect
        self.storage = storage
        self.settle_seconds = settle_seconds
        self.notification_sink = notification_sink
        self._scheduled_crank_result = None
        self.latest = {}
        self.offset_observation = None
        self.last_candidate = {}
        self.history_candidate = {}
        self._listeners = set()
        self._closed = False
        self._history_task = None
        self._history_interval = None
        self._history_result = None
        self.scheduled_attempts = []
        self.scheduled_attempts_dropped = 0
        self._history_ledger_dirty = False
        self._history_ledger_save_error = None
        self._history_schedule_saved = None
        self._history_zone = None
        self._history_auto_import = False
        self._schedule_lock = asyncio.Lock()
        self.journey_candidate = {}
        self.journey_points = {}
        self.journey_barriers = {}
        self.alarm_settings = {'enabled':False,'thresholds':[60,80]}
        self.alarm_sent = {}
        self.configuration_attempt = None
        from .notifications import DEFAULTS
        self.notification_settings = dict(DEFAULTS)
        self.notification_state = {}
        self._guided_next = 1
        self._guided_deadline = 0.0

    async def load(self):
        data = await self.storage.async_load()
        if isinstance(data, dict):
            from .alarms import validate_settings
            try:
                settings = data.get('alarm_settings', self.alarm_settings)
                self.alarm_settings = validate_settings(settings['enabled'], settings['thresholds'])
                sent = data.get('alarm_sent', {})
                if isinstance(sent,dict):
                    self.alarm_sent = {k:v for k,v in sent.items() if k in ('0','1') and type(v) in (int,float) and -1e12 < v < 1e12}
            except (ValueError,KeyError,TypeError):
                self.alarm_settings = {'enabled':False,'thresholds':[60,80]}
                self.alarm_sent = {}
            from .notifications import settings,restore_state,DEFAULTS
            try:
                self.notification_settings=settings(**data.get('notification_settings',DEFAULTS))
                self.notification_state=restore_state(data.get('notification_state'))
            except (ValueError,TypeError):
                self.notification_settings=dict(DEFAULTS)
                self.notification_state={}
            attempt=data.get('configuration_attempt')
            if isinstance(attempt,dict):
                self.configuration_attempt=attempt
                if attempt.get('outcome')=='in_progress':
                    self.configuration_attempt={**attempt,'outcome':'interrupted_state_unknown'}
            barriers = data.get('journey_barriers', {})
            self.journey_barriers = {k:v for k,v in barriers.items() if isinstance(k,str) and isinstance(v,dict)} if isinstance(barriers,dict) and len(barriers)<=MAX_HISTORY_RECORDS else {}
            points = data.get('journey_points', {})
            if isinstance(points,dict) and len(points)<=MAX_HISTORY_RECORDS:
                self.journey_points = points
            observation=data.get('offset_observation')
            self.offset_observation=observation if isinstance(observation,dict) else None
            latest = data.get('latest', data)
            candidates = data.get('last_candidate', {})
            latest = latest if isinstance(latest, dict) else {}
            candidates = candidates if isinstance(candidates, dict) else {}
            journeys = data.get('journey_candidate', {})
            if isinstance(journeys, dict) and len(journeys) <= MAX_HISTORY_RECORDS:
                self.journey_candidate = {k:v for k,v in journeys.items() if isinstance(v,dict)}
            self.latest = {k:v for k,v in latest.items() if k in REQUESTS and isinstance(v,dict)}
            self.last_candidate = {k:v for k,v in candidates.items() if k in REQUESTS and isinstance(v,dict)}
            schedule = data.get('history_schedule')
            self._history_schedule_saved = schedule if isinstance(schedule, dict) else None
            from .history_ledger import restore
            self.scheduled_attempts,self.scheduled_attempts_dropped=restore(data.get('scheduled_attempts'),data.get('scheduled_attempts_dropped'))
            self._history_ledger_dirty=False
            self._history_ledger_save_error=None
            archive = data.get('history_candidate', {})
            if isinstance(archive,dict) and len(archive)<=MAX_HISTORY_RECORDS:
                self.history_candidate = archive

    def subscribe(self, callback):
        self._listeners.add(callback)
        return lambda: self._listeners.discard(callback)

    def notify(self):
        for callback in tuple(self._listeners):
            try:
                callback()
            except Exception:
                _LOGGER.exception('Experimental diagnostic listener failed')

    async def close(self):
        self._closed = True
        self._guided_next = 1
        self._guided_deadline = 0.0
        await self.stop_history_schedule(preserve=True)
        # Wait for an active capture to release its connection. Pending
        # requests recheck the closed flag inside the shared lock.
        async with self.lock:
            pass

    def reopen(self):
        self._closed = False

    async def run(self, kind, *, enable=False, allow_active_test=False, timeout=45, history_records=None, guided=False, history_start_offset=0, scheduled_crank=False, raw_offset_probe=False):
        if not enable:
            raise PermissionError('Experimental capture requires explicit opt-in')
        if kind not in REQUESTS:
            raise ValueError('Unsupported capture')
        if kind.startswith('charging_stage_') and not allow_active_test:
            raise PermissionError('Charging stage requires explicit active-test approval')
        if not 0 < timeout <= 120:
            raise ValueError('Invalid timeout')
        if type(raw_offset_probe) is not bool:
            raise ValueError('Invalid raw offset observation flag')
        if raw_offset_probe:
            validate_raw_offset_probe(kind,history_records,history_start_offset,timeout)
            if guided or scheduled_crank or allow_active_test:
                raise ValueError('Raw offset observation is standalone only')
        capture_request(kind, history_records,history_start_offset=history_start_offset)
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            if raw_offset_probe and self.guided_status()['next_stage'] != 1:
                raise RuntimeError('Guided charging sequence in progress')
            if scheduled_crank:
                if kind != 'cranking' or not self.scheduled_crank_allowed():
                    raise PermissionError('Scheduled crank read not enabled or charging test in progress')
            if guided and not kind.startswith('charging_stage_'):
                raise ValueError('Guided mode is only for charging')
            if kind.startswith('charging_stage_'):
                stage = int(kind[-1])
                if guided:
                    expected = self.guided_status()['next_stage']
                    if stage != expected:
                        raise ValueError(f'Expected guided charging stage {expected}')
                # Any attempted charging command invalidates the previous sequence;
                # only a clean response can advance it.
                self._guided_next = 1
                self._guided_deadline = 0.0
            capture = None
            session_error = None
            cancelled = None
            try:
                async with self.connect() as client:
                    capture = await capture_session(client, kind, explicitly_enabled=True,
                        allow_active_test=allow_active_test, timeout=timeout,
                        settle_seconds=self.settle_seconds, history_records=history_records,
                        history_start_offset=history_start_offset,raw_offset_probe=raw_offset_probe)
            except asyncio.CancelledError as exc:
                cancelled = exc
                if isinstance(exc, CaptureCancelled):
                    capture = exc.capture
                if capture is None:
                    capture = {'kind':kind,'frames_hex':[], 'hardware_validated':False}
                capture = {**capture, 'outcome':'cancelled'}
            except Exception as exc:
                session_error = type(exc).__name__
                if capture is None:
                    capture = {'kind':kind,'outcome':'session_error','frames_hex':[],
                               'hardware_validated':False}
            # Store raw capture before attempting decoding. Keep at most one
            # capture per command, bounded by capture_session's byte limit.
            record = {'received_at':datetime.now(timezone.utc).isoformat(), 'capture':capture,
                      'session_error':session_error}
            try:
                if capture['frames_hex']:
                    record['report'] = replay(capture)
            except (ValueError, KeyError, TypeError) as exc:
                record['decode_error'] = type(exc).__name__
            if raw_offset_probe:
                # Keep the evidence outside ordinary history and candidate storage.
                record['capture']['raw_offset_probe']=True
                previous=self.offset_observation
                self.offset_observation=record
                try:
                    await self._save()
                except BaseException:
                    self.offset_observation=previous
                    raise
                if cancelled is not None:
                    raise cancelled
                return record
            previous_latest = dict(self.latest)
            previous_candidates = dict(self.last_candidate)
            self.latest[kind] = record
            if (capture['outcome'] in ('response_candidate','end_marker_candidate','no_data_candidate')
                    and not session_error and not capture.get('transport_error')
                    and not capture.get('notification_cleanup_error') and not capture.get('invalid_frames')):
                self.last_candidate[kind] = record
            previous_notifications=self.notification_state
            if (kind=='cranking' and cancelled is None and not self._closed
                    and capture['outcome']=='end_marker_candidate' and not session_error
                    and not capture.get('transport_error') and not capture.get('notification_cleanup_error')
                    and not capture.get('invalid_frames')):
                from .notifications import abnormal
                events,self.notification_state=abnormal(self.notification_settings,
                    self.notification_state,(record.get('report') or {}).get('decoded'),
                    datetime.now(timezone.utc).timestamp())
                if events:
                    record['notification_events']=events
            try:
                await self._save()
            except BaseException:
                self.latest = previous_latest
                self.last_candidate = previous_candidates
                self.notification_state=previous_notifications
                raise
            if (guided and not self._closed and cancelled is None and not session_error
                    and capture['outcome']=='response_candidate' and not capture.get('transport_error')
                    and not capture.get('notification_cleanup_error') and not capture.get('invalid_frames')
                    and (stage != 3 or isinstance((record.get('report') or {}).get('decoded'),dict))):
                self._guided_next = stage+1 if stage<3 else 1
                self._guided_deadline = asyncio.get_running_loop().time()+180 if stage<3 else 0.0
            self.notify()
            if cancelled is not None:
                raise cancelled
            return record

    async def _save(self):
        await self.storage.async_save({'latest':self.latest,'last_candidate':self.last_candidate,'offset_observation':self.offset_observation,'history_candidate':self.history_candidate,'journey_candidate':self.journey_candidate,'journey_points':self.journey_points,'journey_barriers':self.journey_barriers,'history_schedule':self._history_schedule_saved,'alarm_settings':self.alarm_settings,'alarm_sent':self.alarm_sent,'configuration_attempt':self.configuration_attempt,'notification_settings':self.notification_settings,'notification_state':self.notification_state,'scheduled_attempts':self.scheduled_attempts,'scheduled_attempts_dropped':self.scheduled_attempts_dropped})

    def guided_status(self):
        remaining = max(0, self._guided_deadline-asyncio.get_running_loop().time())
        return {'next_stage':self._guided_next if remaining else 1,
                'expires_in_seconds':int(remaining),
                'app_countdown_emissions':7,'automatic_execution':False,
                'response_is_not_verified_success':True,'hardware_validated':False}

    async def reset_guided_charging(self):
        async with self.lock:
            self._guided_next = 1
            self._guided_deadline = 0.0
            return self.guided_status()

    async def configure_alarms(self, *, enabled, thresholds):
        from .alarms import validate_settings
        settings = validate_settings(enabled,thresholds)
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            previous, sent = self.alarm_settings,self.alarm_sent
            if settings != previous:
                self.alarm_settings,self.alarm_sent = settings,{}
                try:
                    await self._save()
                except BaseException:
                    self.alarm_settings,self.alarm_sent = previous,sent
                    raise
            return self.alarm_status()

    def alarm_status(self):
        return {'enabled':self.alarm_settings['enabled'],
                'thresholds':list(self.alarm_settings['thresholds']),
                'last_event_epoch':{k:(v if v>=0 else -v-1) for k,v in self.alarm_sent.items()},
                'rearmed_threshold_indices':[int(k)+1 for k,v in self.alarm_sent.items() if v<0],
                'cooldown_seconds':300,
                'source':'fresh_tracker_reported_soc','delivery':'ha_event_only'}

    async def observe_soc_locked(self, soc, *, now_epoch=None):
        """Called only under the coordinator operation lock, after fresh telemetry."""
        from .alarms import evaluate
        if self._closed or not self.alarm_settings['enabled']:
            return []
        now = datetime.now(timezone.utc).timestamp() if now_epoch is None else now_epoch
        events, updated = evaluate(self.alarm_settings,self.alarm_sent,soc,now)
        if updated != self.alarm_sent:
            previous = self.alarm_sent
            self.alarm_sent = updated
            try:
                await self._save()
            except BaseException:
                self.alarm_sent = previous
                raise
        return events

    def notification_status(self):
        from .notifications import INTERVALS
        return {**self.notification_settings,'state':dict(self.notification_state),
                'interval_options_hours':list(INTERVALS),'delivery':'ha_event_only',
                'scheduled_crank_result':self._scheduled_crank_result,
                'scheduled_crank_requires_history_schedule':True,
                'scheduled_crank_history_schedule_running':self.history_schedule_status()['running'],
                'hardware_validated':False}

    async def configure_notifications(self, **options):
        from .notifications import settings
        cfg=settings(**options)
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            previous=self.notification_settings
            self.notification_settings=cfg
            try:
                await self._save()
            except BaseException:
                self.notification_settings=previous
                raise
            self.notify()
            return self.notification_status()

    async def observe_periodic_locked(self,soc,status,voltage,*,soc_alarm=False,now_epoch=None):
        from .notifications import periodic
        if self._closed:
            return []
        now=datetime.now(timezone.utc).timestamp() if now_epoch is None else now_epoch
        events,updated=periodic(self.notification_settings,self.notification_state,
            soc,status,voltage,now,soc_alarm=soc_alarm)
        if updated!=self.notification_state:
            previous=self.notification_state
            self.notification_state=updated
            try:
                await self._save()
            except BaseException:
                self.notification_state=previous
                raise
        return events

    async def read_profile(self, observe):
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            if self.guided_status()['next_stage'] != 1:
                raise RuntimeError('Guided charging sequence in progress')
            return await observe()

    async def configure_tracker(self, observe, **options):
        from .configuration import prepare_write,configuration_transaction
        packets=prepare_write(**options)
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            if self.guided_status()['next_stage'] != 1:
                raise RuntimeError('Guided charging sequence in progress')
            previous=self.configuration_attempt
            attempt={'started_at':datetime.now(timezone.utc).isoformat(),
                     'expected_current_profile':options['expected_current_profile'],
                     'target_profile':packets[0][3],'packet_count':len(packets),
                     'outcome':'in_progress','configuration_verified':False}
            self.configuration_attempt=attempt
            try:
                await self._save()
            except BaseException:
                self.configuration_attempt=previous
                raise
            try:
                result=await configuration_transaction(self.connect,observe,packets,
                    options['expected_current_profile'])
            except BaseException:
                self.configuration_attempt={**attempt,'outcome':'interrupted_state_unknown'}
                try:
                    await self._save()
                except Exception:
                    _LOGGER.exception('Could not persist uncertain configuration attempt')
                raise
            self.configuration_attempt={**attempt,**result}
            try:
                await self._save()
            except Exception as exc:
                _LOGGER.exception('Could not persist configuration result')
                return {**self.configuration_attempt,'audit_persistence_error':type(exc).__name__}
            return self.configuration_attempt

    def read(self, kind, *, candidate=False):
        return (self.last_candidate if candidate else self.latest).get(kind)

    async def analyze_history(self, payload, *, first_timestamp=None, newest_first=True):
        if not payload or len(payload)>1048576:
            raise ValueError('Invalid history payload size')
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            record=self.last_candidate.get('history')
            if not record:
                raise ValueError('No candidate history capture available')
            report=replay(record['capture'],history_payload=payload,
                first_timestamp=first_timestamp,newest_first=newest_first)
            # HA Store requires JSON-compatible values. Timestamp anchors
            # remain explicitly caller-supplied, never hardware-validated.
            report=json.loads(json.dumps(report,default=lambda x:x.isoformat()))
            if not isinstance(report.get('decoded'),dict):
                raise ValueError('No usable decoded history')
            previous_latest = dict(self.latest)
            previous_candidates = dict(self.last_candidate)
            previous_journeys = self.journey_candidate
            previous_points = self.journey_points
            previous_barriers = self.journey_barriers
            barriers = dict(previous_barriers)
            points = dict(previous_points)
            journeys = dict(previous_journeys)
            if first_timestamp is not None:
                from .history import Record,reconstruct_trips
                from dataclasses import asdict
                last_stamp = None
                for row in report['decoded']['records']:
                    stamp = row.get('timestamp')
                    if stamp is None:
                        # Preserve an unresolved physical-order discontinuity at
                        # its last known adjacent timestamp. Do not invent a time
                        # for the marker or silently remove it on later captures.
                        if last_stamp is not None:
                            side='before' if newest_first else 'after'
                            key=last_stamp+'/'+side
                            barriers[key]={'adjacent_timestamp':last_stamp,'side':side,'kind':row['kind']}
                        continue
                    last_stamp=stamp
                    existing = points.get(stamp)
                    if existing is not None and existing['raw_hex'] != row['raw_hex']:
                        raise ValueError('Conflicting journey candidate timestamp')
                    points[stamp] = row
                if len(barriers)>MAX_HISTORY_RECORDS:
                    raise ValueError('Journey discontinuity archive capacity exceeded')
                if len(points)>MAX_HISTORY_RECORDS:
                    raise ValueError('Journey point archive capacity exceeded')
                ordered = []
                for stamp,row in sorted(points.items()):
                    fields = dict(row)
                    fields['timestamp'] = datetime.fromisoformat(stamp)
                    if fields.get('gap_timestamp_candidate'):
                        fields['gap_timestamp_candidate'] = datetime.fromisoformat(fields['gap_timestamp_candidate'])
                    if stamp+'/before' in barriers:
                        ordered.append(Record(-1,'','unresolved_discontinuity'))
                    ordered.append(Record(**fields))
                    if stamp+'/after' in barriers:
                        ordered.append(Record(-1,'','unresolved_discontinuity'))
                all_trips = json.loads(json.dumps([asdict(t) for t in reconstruct_trips(tuple(ordered))],default=lambda x:x.isoformat()))
                journeys = {}
                for trip in all_trips:
                    key = trip['start'] + '/' + trip['end']
                    journeys[key] = previous_journeys.get(key,{**trip, 'source_capture':record.get('received_at'),
                        'timestamps_hardware_validated':False})
                if len(journeys) > MAX_HISTORY_RECORDS:
                    raise ValueError('Candidate journey archive capacity exceeded')
            self.journey_candidate = journeys
            self.journey_points = points
            self.journey_barriers = barriers
            updated={**record,'report':report}
            self.last_candidate['history']=updated
            if self.latest.get('history') == record:
                self.latest['history']=updated
            try:
                await self._save()
            except BaseException:
                self.latest = previous_latest
                self.last_candidate = previous_candidates
                self.journey_candidate = previous_journeys
                self.journey_points = previous_points
                self.journey_barriers = previous_barriers
                raise
            self.notify()
            return report

    async def reconcile_history(self, reference, *, reference_source, commit=False):
        """Explicit offline import of ordinary candidate records."""
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            record = self.last_candidate.get('history')
            if not record or record.get('session_error'):
                raise ValueError('No usable candidate history capture')
            result = merge_ordinary(self.history_candidate, record['capture'], reference,
                                    reference_source=reference_source)
            rows = result.pop('records')
            accepted = result.pop('committed')
            if len(rows) > MAX_HISTORY_RECORDS:
                raise ValueError('Candidate archive capacity exceeded')
            if accepted and commit:
                previous = self.history_candidate
                self.history_candidate = rows
                try:
                    await self._save()
                except BaseException:
                    self.history_candidate = previous
                    raise
                self.notify()
            return {**result, 'accepted':accepted, 'persisted':bool(accepted and commit),
                    'candidate_record_count':len(rows), 'timestamps_hardware_validated':False}


    async def read_history_archive(self, *, limit=100, before=None):
        """Return a bounded newest-first page; before is an exclusive UTC cursor."""
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError('Limit must be an integer from 1 to 500')
        if before is not None and before.utcoffset() is None:
            raise ValueError('Cursor must include a timezone')
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            rows = []
            for key, row in self.history_candidate.items():
                stamp = datetime.fromisoformat(key)
                if stamp.utcoffset() is None or not isinstance(row, dict):
                    raise ValueError('Invalid candidate archive record')
                if before is None or stamp < before:
                    rows.append((stamp, row))
            rows.sort(key=lambda pair: pair[0], reverse=True)
            page = rows[:limit]
            return {'records': [dict(row) for _, row in page],
                    'archive_count': len(self.history_candidate),
                    'next_before': page[-1][0].astimezone(timezone.utc).isoformat()
                        if len(rows) > limit else None,
                    'timestamps_hardware_validated': False}

    async def plan_history_sync(self, now, *, cap=10):
        """Preview the APK-derived count calculation without sending a request."""
        from .sync import plan_history,preview_backfill
        if type(cap) is not int or not 1 <= cap <= 10:
            raise ValueError('Experimental planning cap must be 1 to 10')
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            latest = max((datetime.fromisoformat(k) for k in self.history_candidate),
                         default=None)
            result = plan_history(now, latest, cap=cap)
            return {**result, 'backfill_preview':preview_backfill(now,[datetime.fromisoformat(k) for k in self.history_candidate],cap=cap),
                    'archive_count': len(self.history_candidate),
                    'latest_candidate_utc': latest.astimezone(timezone.utc).isoformat()
                        if latest is not None else None,
                    'archive_timestamps_hardware_validated': False}


    def history_schedule_status(self):
        task = self._history_task
        return {'running': task is not None and not task.done(),
                'interval_seconds': self._history_interval,
                'last_result': self._history_result,
                'scheduled_attempts_retained':len(self.scheduled_attempts),
                'scheduled_attempts_dropped':self.scheduled_attempts_dropped,
                'scheduled_attempts_save_error':self._history_ledger_save_error,
                'automatic_import': self._history_auto_import,
                'restart_persistence': self._history_schedule_saved is not None,
                'timestamps_hardware_validated': False, 'coverage_guaranteed': False}

    async def start_history_schedule(self, *, enable=False, interval_seconds=900,
                                     persist=False, auto_import=False, reference_timezone=None):
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        if enable is not True:
            raise PermissionError('Scheduled candidate acquisition requires explicit opt-in')
        if type(interval_seconds) is not int or not 900 <= interval_seconds <= 86400:
            raise ValueError('Interval must be 900 to 86400 seconds')
        if type(persist) is not bool or type(auto_import) is not bool:
            raise ValueError('Schedule options must be boolean')
        zone = None
        if auto_import:
            if not reference_timezone or interval_seconds != 900:
                raise ValueError('Candidate auto-import requires an explicit reference timezone and 900-second interval')
            try:
                zone = ZoneInfo(reference_timezone)
            except (ValueError, ZoneInfoNotFoundError, TypeError) as exc:
                raise ValueError('Invalid reference timezone') from exc
        async with self._schedule_lock:
            async with self.lock:
                if self._closed:
                    raise RuntimeError('Capture manager is closed')
                if self._history_task is not None and not self._history_task.done():
                    raise RuntimeError('History schedule already running')
                previous = self._history_schedule_saved
                self._history_schedule_saved = ({'interval_seconds':interval_seconds,
                    'auto_import':auto_import,'reference_timezone':reference_timezone} if persist else None)
                try:
                    if previous != self._history_schedule_saved:
                        await self._save()
                except BaseException:
                    self._history_schedule_saved = previous
                    raise
                self._history_interval = interval_seconds
                self._history_auto_import = auto_import
                self._history_zone = zone
                self._history_result = 'waiting'
                self._history_task = asyncio.create_task(self._history_loop())
        return self.history_schedule_status()

    async def restore_history_schedule(self):
        if self._history_schedule_saved is not None:
            return await self.start_history_schedule(enable=True,persist=True,
                **self._history_schedule_saved)

    async def stop_history_schedule(self, *, preserve=False):
        async with self._schedule_lock:
            task = self._history_task
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                if self._history_task is task:
                    self._history_task = None
            self._history_auto_import = False
            async with self.lock:
                await self._flush_history_attempts_locked()
            if not preserve:
                async with self.lock:
                    previous = self._history_schedule_saved
                    self._history_schedule_saved = None
                    try:
                        if previous is not None:
                            await self._save()
                    except BaseException:
                        self._history_schedule_saved = previous
                        raise
        return self.history_schedule_status()

    def scheduled_crank_allowed(self):
        task=self._history_task
        return (not self._closed and task is not None and not task.done()
                and self.notification_settings['abnormal_enabled']
                and self.notification_settings.get('scheduled_crank_enabled',False)
                and self.guided_status()['next_stage']==1)

    async def _scheduled_crank_after_history(self, history_record):
        """One optional existing D15503 request after a successful scheduled history read.

        Uses the shared operation lock via run; no advertisement dependency, no
        extra timer, no automatic active tests or configuration. No retry on failure.
        """
        if not self.scheduled_crank_allowed():
            return
        cap=history_record.get('capture',{})
        if (history_record.get('session_error') or cap.get('transport_error')
                or cap.get('notification_cleanup_error') or cap.get('invalid_frames')
                or cap.get('outcome') not in ('end_marker_candidate','no_data_candidate')):
            self._scheduled_crank_result='history_not_clean_skipped'
            return
        if self.lock.locked():
            self._scheduled_crank_result='busy_skipped'
            return
        try:
            record=await self.run('cranking',enable=True,scheduled_crank=True)
            capture=record['capture']
            if (record.get('session_error') or capture.get('transport_error')
                    or capture.get('notification_cleanup_error') or capture.get('invalid_frames')):
                self._scheduled_crank_result='capture_error'
                return
            self._scheduled_crank_result=capture['outcome']
            if self.notification_sink is not None and not self._closed:
                for event in record.get('notification_events',[]):
                    self.notification_sink(event)
        except PermissionError:
            self._scheduled_crank_result='disabled_or_guided_skipped'
        except Exception as exc:
            self._scheduled_crank_result=type(exc).__name__
            _LOGGER.warning('Scheduled crank read failed',exc_info=True)

    def _append_history_attempt(self,start,end,outcome,requested_count=None):
        from .history_ledger import attempt,append_attempt
        row=attempt(start,end,outcome,requested_count)
        self.scheduled_attempts,self.scheduled_attempts_dropped=append_attempt(
            self.scheduled_attempts,self.scheduled_attempts_dropped,row)
        self._history_ledger_dirty=True

    async def _flush_history_attempts_locked(self):
        if not self._history_ledger_dirty:
            return
        try:
            await self._save()
        except Exception as exc:
            self._history_ledger_save_error=type(exc).__name__
            _LOGGER.warning('Could not persist scheduled acquisition evidence',exc_info=True)
        else:
            self._history_ledger_dirty=False
            self._history_ledger_save_error=None

    async def _history_tick(self,window_start,window_end):
        # A busy tick is not a measurement and does not initiate a connection.
        count=None
        record=None
        if self._closed:
            self._history_result='closed_skipped'
        elif self.lock.locked():
            self._history_result='busy_skipped'
        elif self.guided_status()['next_stage']!=1:
            self._history_result='guided_skipped'
        else:
            try:
                # Existing opt-in experimental import is unchanged.
                # Capture-only schedules use the established ten-record request.
                count=10
                if self._history_auto_import and self.history_candidate:
                    from .sync import plan_history
                    now=datetime.now(self._history_zone)
                    latest=max(datetime.fromisoformat(k) for k in self.history_candidate)
                    count=plan_history(now,latest,cap=60)['requested_count']
                record=await self.run('history',enable=True,history_records=count)
                if self._history_auto_import:
                    self._history_result=await self._import_scheduled_record(record)
                else:
                    self._history_result=('session_error' if record.get('session_error')
                        else 'cleanup_or_transport_error' if (record['capture'].get('notification_cleanup_error')
                            or record['capture'].get('transport_error') or record['capture'].get('invalid_frames'))
                        else record['capture']['outcome'])
            except asyncio.CancelledError:
                self._history_result='cancelled'
                self._append_history_attempt(window_start,window_end,self._history_result,count)
                # Stop flushes the pending row under the shared lock.
                raise
            except Exception as exc:
                self._history_result=type(exc).__name__
                _LOGGER.warning('Scheduled candidate history capture failed',exc_info=True)
        self._append_history_attempt(window_start,window_end,self._history_result,count)
        async with self.lock:
            await self._flush_history_attempts_locked()
        self.notify()
        if record is not None:
            await self._scheduled_crank_after_history(record)

    async def _history_loop(self):
        # Window covers the actual wait, not a claimed span of tracker records.
        # No catch-up bursts or fabricated points.
        while not self._closed:
            start=datetime.now(timezone.utc)
            await asyncio.sleep(self._history_interval)
            if self._closed:
                break
            await self._history_tick(start,datetime.now(timezone.utc))

    async def _import_scheduled_record(self, record):
        """Archive ordinary complete frames only, using an unverified request-time anchor."""
        from .sync import apk_request_reference
        capture = record.get('capture', {})
        if (record.get('session_error') or capture.get('transport_error')
                or capture.get('notification_cleanup_error') or capture.get('invalid_frames')):
            return 'capture_error'
        if capture.get('history_start_offset',0):
            return 'offset_capture_requires_manual_anchor'
        if capture.get('outcome') == 'no_data_candidate':
            return 'no_data_candidate'
        if capture.get('outcome') != 'end_marker_candidate' or not capture.get('command_started_at'):
            return 'capture_not_importable'
        if self._history_zone is None:
            return 'reference_timezone_missing'
        stamp = datetime.fromisoformat(capture['command_started_at'])
        if stamp.utcoffset() is None:
            return 'reference_timezone_missing'
        reference = apk_request_reference(stamp.astimezone(self._history_zone))
        async with self.lock:
            if self._closed:
                return 'closed'
            # Prior candidates used the opposite minute parity. Never mix those
            # automatically with corrected anchors or change saved timestamps.
            if any(row.get('reference_source') == 'scheduled_apk_request_time_candidate'
                   for row in self.history_candidate.values()):
                return 'legacy_anchor_review_required'
            try:
                result = merge_ordinary(self.history_candidate,capture,reference,
                    reference_source='scheduled_apk_request_time_even_minute_v2')
            except ValueError:
                return 'mixed_or_unresolved_history'
            if not result['committed']:
                return 'candidate_conflict'
            if len(result['records']) > MAX_HISTORY_RECORDS:
                return 'archive_capacity'
            previous = self.history_candidate
            self.history_candidate = result['records']
            try:
                await self._save()
            except BaseException:
                self.history_candidate = previous
                raise
            self.notify()
            return 'candidate_imported'

    async def history_coverage(self, *, through=None):
        """Identify missing nominal slots between archived candidate timestamps."""
        from datetime import timedelta
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            stamps = sorted(datetime.fromisoformat(k) for k in self.history_candidate)
            gaps = []
            missing = 0
            irregular = 0
            for older,newer in zip(stamps,stamps[1:]):
                delta = (newer-older).total_seconds()
                if delta <= 0 or delta % 120:
                    irregular += 1
                    continue
                count = int(delta // 120) - 1
                if count:
                    missing += count
                    if len(gaps) < 100:
                        gaps.append({'first_missing':(older+timedelta(minutes=2)).isoformat(),
                            'last_missing':(newer-timedelta(minutes=2)).isoformat(),
                            'missing_slots_candidate':count})
            from .history_ledger import trailing_uncovered
            return {'archive_count':len(stamps),'missing_slots_candidate':missing,
                    'trailing_uncovered':trailing_uncovered(stamps,through),
                    'scheduled_attempts':[dict(row) for row in self.scheduled_attempts],
                    'scheduled_attempts_dropped':self.scheduled_attempts_dropped,
                    'scheduled_attempts_save_error':self._history_ledger_save_error,
                    'scheduled_windows_are_record_coverage':False,
                    'interior_gaps_truncated':len(gaps)==100 and missing>sum(row['missing_slots_candidate'] for row in gaps),
                    'irregular_intervals':irregular,'gaps':gaps,
                    'coverage_guaranteed':False,'timestamps_hardware_validated':False}

    async def journey_summary(self):
        """Summarize the most recent explicitly analyzed capture, not a trip database."""
        async with self.lock:
            if self._closed:
                raise RuntimeError('Capture manager is closed')
            record = self.last_candidate.get('history') or {}
            decoded = (record.get('report') or {}).get('decoded') or {}
            if not self.journey_points and not self.journey_candidate and decoded.get('anchor_source') != 'caller_supplied':
                return {'available': False, 'reason': 'explicit_timestamp_anchor_required',
                        'timestamps_hardware_validated': False}
            trips = sorted(self.journey_candidate.values(), key=lambda t:t['start'])
            # Existing beta 10 analyses can still be viewed before re-analysis.
            source = 'persistent_candidate_archive'
            if not trips and not self.journey_points:
                trips = decoded.get('trips', [])
                source = 'single_candidate_capture'
            return {'available': True, 'capture_received_at': record.get('received_at'),
                    'journey_count_candidate': len(trips),
                    'total_duration_seconds_candidate': sum(t['duration_seconds'] for t in trips),
                    'journeys': trips[-100:], 'truncated': len(trips) > 100,
                    'source': source, 'unresolved_discontinuities':list(self.journey_barriers.values())[-100:],
                    'unresolved_discontinuity_count':len(self.journey_barriers),
                    'timestamps_hardware_validated': False}

    def summary(self):
        return {kind:{'received_at':record.get('received_at'),
                      'outcome':record.get('capture',{}).get('outcome'),
                      'hardware_validated':False}
                for kind,record in self.latest.items()}
