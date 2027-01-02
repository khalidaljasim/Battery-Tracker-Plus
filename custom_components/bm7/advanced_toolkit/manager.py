"""Per-device experimental capture orchestration; independent of HA imports."""

import asyncio
import json
import logging
from collections import deque
from contextlib import nullcontext
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from itertools import pairwise

from .capture import (
    REQUESTS,
    CaptureCancelled,
    capture_request,
    capture_session,
    validate_raw_offset_probe,
)
from .protocol import MAX_HISTORY_RECORDS
from .session import connected
from .charging import Charging
from .startup import ReconnectStopped, Startup
from .sync_diagnostics import history_step, timestamp
from .reconcile import attributed, attributed_view, merge_ordinary
from .report import replay
from .result_archive import digest, stamp

MAX_PENDING = 8
MAX_ROLLING = 96

_LOGGER = logging.getLogger(__name__)


def _restore_version(record):
    """Use retained notification bytes as the version source on every reload."""
    if (
        not isinstance(record, dict)
        or record.get("session_error")
        or record.get("decode_error")
    ):
        return None
    cap = record.get("capture")
    if (
        not isinstance(cap, dict)
        or cap.get("kind") != "version"
        or cap.get("outcome") != "response_candidate"
    ):
        return None
    try:
        stamp(record["received_at"])
        result = replay(cap)
        if (
            result["reconstructed_outcome"] != "response_candidate"
            or result["capture"]["invalid_frames"]
            or not (result.get("decoded") or {}).get("version_candidate")
        ):
            return None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return {**record, "report": result}


def crank_outcome(record):
    cap = record.get("capture") or {}
    if (record.get("session_error") or record.get("decode_error")
            or cap.get("transport_error") or cap.get("invalid_frames")
            or cap.get("notification_cleanup_error")):
        return "incomplete"
    return cap.get("outcome") or "unknown"


def crank_fields(record):
    """Public attempt metadata only. Never publish payloads or assume retention."""
    cap = record.get("capture") or {}
    frames = cap.get("frames_hex")
    payload = cap.get("candidate_payload_hex")
    return {
        "crank_attempt": record.get("received_at"),
        "crank_scheduled": record.get("scheduled_crank") is True,
        "crank_result": crank_outcome(record),
        "crank_capture": cap.get("outcome") or "unknown",
        "crank_frames": len(frames) if isinstance(frames, list) else None,
        "crank_header": (
            payload.lower().startswith("d15503") if isinstance(payload, str) else None
        ),
        "crank_archive": record.get("test_archive_outcome") or "unknown",
    }


class AdvancedManager:
    def __init__(
        self, lock, connect, storage, *, settle_seconds=0, notification_sink=None
    ):
        self.radio_session = lambda kind, deadline: nullcontext()
        self.report_radio = lambda **fields: None
        self.lock = lock
        self.connect = connect
        self._sync_owner = None
        self.charging = Charging(self)
        self.startup = Startup(self)
        self.recent_syncs = deque(maxlen=8)
        self.storage = storage
        self.settle_seconds = settle_seconds
        self.notification_sink = notification_sink
        self.persistent_alerts = False
        self.last_alert_delivery = None
        self._scheduled_crank_result = None
        self.latest = {}
        self.offset_observation = None
        self.profile_observation = None
        self.app_profile_settings = None
        self.app_profile_legacy_review = None
        self.app_device_settings = {}
        self.app_trip_metadata = {}
        self.parking_timer = None
        self._parking_task = None
        self.last_candidate = {}
        self.version_legacy_review = None
        self.test_archive = {}
        self.test_archive_error = None
        self._test_archive_unparsed = None
        self.history_candidate = {}
        self.pending_history = {}
        self.history_progress = {"phase": "idle", "bytes_received": 0}
        self._listeners = set()
        self._closed = False
        self._history_task = None
        self._history_before_close = None
        self._history_interval = None
        self._history_result = None
        self.last_passive_charge = None
        self.last_live_return = None
        self._sync_plan = None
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
        self.alarm_settings = {"enabled": False, "thresholds": [60, 80]}
        self.alarm_sent = {}
        self.configuration_attempt = None
        from .notifications import DEFAULTS

        self.notification_settings = dict(DEFAULTS)
        self.notification_state = {}

    async def load(self, *, initial_sync=False):
        data = await self.storage.async_load()
        # Only a newly configured tracker can seed the schedule. A stopped
        # schedule in an existing store must survive every subsequent reload.
        if data is None and initial_sync:
            self.notification_settings["scheduled_crank_enabled"] = True
            self._history_schedule_saved = {"interval_seconds": 900, "rolling": True}
            await self._save()
        if isinstance(data, dict):
            self.persistent_alerts = data.get("persistent_alerts") is True
            from .alarms import validate_settings

            try:
                settings = data.get("alarm_settings", self.alarm_settings)
                self.alarm_settings = validate_settings(
                    settings["enabled"],
                    settings["thresholds"],
                    existing=settings["thresholds"],
                )
                sent = data.get("alarm_sent", {})
                if isinstance(sent, dict):
                    self.alarm_sent = {
                        k: v
                        for k, v in sent.items()
                        if k in ("0", "1")
                        and type(v) in (int, float)
                        and -1e12 < v < 1e12
                    }
            except (ValueError, KeyError, TypeError):
                self.alarm_settings = {"enabled": False, "thresholds": [60, 80]}
                self.alarm_sent = {}
            from .notifications import DEFAULTS, restore_state, settings

            try:
                self.notification_settings = settings(
                    **data.get("notification_settings", DEFAULTS)
                )
                self.notification_state = restore_state(data.get("notification_state"))
            except (ValueError, TypeError):
                self.notification_settings = dict(DEFAULTS)
                self.notification_state = {}
            attempt = data.get("configuration_attempt")
            self.configuration_attempt = attempt if isinstance(attempt, dict) else None
            if self.configuration_attempt and attempt.get("outcome") in (
                "in_progress",
                "interrupted_state_unknown",
            ):
                self.configuration_attempt = {
                    **attempt,
                    "outcome": "interrupted_state_unknown",
                    "configuration_verified": False,
                }
            barriers = data.get("journey_barriers", {})
            self.journey_barriers = (
                {
                    k: v
                    for k, v in barriers.items()
                    if isinstance(k, str) and isinstance(v, dict)
                }
                if isinstance(barriers, dict) and len(barriers) <= MAX_HISTORY_RECORDS
                else {}
            )
            points = data.get("journey_points", {})
            if isinstance(points, dict) and len(points) <= MAX_HISTORY_RECORDS:
                self.journey_points = points
            observation = data.get("offset_observation")
            self.offset_observation = (
                observation if isinstance(observation, dict) else None
            )
            profile = data.get("profile_observation")
            self.profile_observation = profile if isinstance(profile, dict) else None
            saved_profile = data.get("app_profile_settings")
            legacy = data.get("app_profile_legacy_review")
            self.app_profile_legacy_review = (
                legacy if isinstance(legacy, dict) else None
            )
            if isinstance(saved_profile, dict):
                from .app_catalog import validate_curve
                from .app_profile import profile_settings

                try:
                    curve = saved_profile.get("stored_curve_v")
                    if curve is not None:
                        curve = validate_curve(
                            saved_profile["nominal_voltage"], curve, legacy_float32=True
                        )
                    self.app_profile_settings = profile_settings(
                        None,
                        **{
                            k: saved_profile[k]
                            for k in (
                                "nominal_voltage",
                                "battery_type",
                                "lead_type",
                                "soc_type",
                                "scene",
                            )
                        },
                        curve=curve,
                    )
                except (ValueError, KeyError, TypeError):
                    # Preserve invalid earlier local settings for review rather
                    # than silently remapping a profile or discarding a curve.
                    self.app_profile_settings = None
                    self.app_profile_legacy_review = saved_profile
            # Keep legacy values on disk without enabling unrelated timers or actions.
            self.app_device_settings = data.get("app_device_settings", {})
            self.parking_timer = data.get("parking_timer")
            self.app_trip_metadata = data.get("app_trip_metadata", {})
            latest = data.get("latest", data)
            candidates = data.get("last_candidate", {})
            latest = latest if isinstance(latest, dict) else {}
            candidates = candidates if isinstance(candidates, dict) else {}
            journeys = data.get("journey_candidate", {})
            if isinstance(journeys, dict) and len(journeys) <= MAX_HISTORY_RECORDS:
                self.journey_candidate = {
                    k: v for k, v in journeys.items() if isinstance(v, dict)
                }
            self.latest = {
                k: v for k, v in latest.items() if k in REQUESTS and isinstance(v, dict)
            }
            self.last_candidate = {
                k: v
                for k, v in candidates.items()
                if k in REQUESTS and isinstance(v, dict)
            }
            self.version_legacy_review = data.get("version_legacy_review")
            saved = self.last_candidate.pop("version", None)
            restored = _restore_version(saved)
            if saved is not None and restored is None:
                self.version_legacy_review = saved
            if restored is None:
                restored = _restore_version(self.latest.get("version"))
            if restored is not None:
                self.last_candidate["version"] = restored

            from . import result_archive as tests

            if "test_archive" in data:
                try:
                    self.test_archive = tests.restore(data["test_archive"])
                except (ValueError, TypeError, KeyError, OverflowError):
                    # Preserve unreadable store bytes on later unrelated saves.
                    self._test_archive_unparsed = data["test_archive"]
                    self.test_archive_error = "stored_archive_requires_review"
            else:
                # Only retained clean positive captures are recoverable. No
                # retrospective configuration or fabricated history.
                for kind in tests.KINDS:
                    for record in (
                        self.last_candidate.get(kind),
                        self.latest.get(kind),
                    ):
                        self.test_archive, _ = tests.add(
                            self.test_archive, tests.candidate(record, legacy=True)
                        )

            schedule = data.get("history_schedule")
            self._history_schedule_saved = (
                schedule if isinstance(schedule, dict) else None
            )
            from .history_ledger import restore

            self.scheduled_attempts, self.scheduled_attempts_dropped = restore(
                data.get("scheduled_attempts"), data.get("scheduled_attempts_dropped")
            )
            self._history_ledger_dirty = False
            self._history_ledger_save_error = None
            pending = data.get("pending_history", {})
            if not isinstance(pending, dict) or len(pending) > MAX_PENDING + MAX_ROLLING:
                raise ValueError("Invalid pending history store")
            for key, item in pending.items():
                if (
                    not isinstance(item, dict)
                    or item.get("purpose") != "ordinary"
                    or type(item.get("rolling", False)) is not bool
                    or (item.get("rolling") and item.get("samples_imported"))
                    or digest(item) != key
                ):
                    raise ValueError("Pending history needs review")
            rolling_count = sum(item.get("rolling", False) for item in pending.values())
            if rolling_count > MAX_ROLLING or len(pending) - rolling_count > MAX_PENDING:
                raise ValueError("Invalid history queue sizes")
            self.pending_history = pending
            if "pending_history" not in data:
                # Keep one previously retained ordinary capture when migrating.
                record = self.last_candidate.get("history")
                if record:
                    self._retain_history(record)
            archive = data.get("history_candidate", {})
            if (
                not isinstance(archive, dict)
                or len(archive) > MAX_HISTORY_RECORDS
                or any(not isinstance(row, dict) for row in archive.values())
            ):
                raise ValueError(
                    "Invalid history archive. Keep stored evidence for review."
                )
            self.history_candidate = archive

    def subscribe(self, callback):
        self._listeners.add(callback)
        return lambda: self._listeners.discard(callback)

    def notify(self):
        for callback in tuple(self._listeners):
            try:
                callback()
            except Exception:
                _LOGGER.exception("Experimental diagnostic listener failed")

    async def close(self):
        # Snapshot a running schedule for refused or interrupted unload.
        if not self._closed:
            self._history_before_close = None
            if self._history_task is not None and not self._history_task.done():
                self._history_before_close = (
                    self._history_interval,
                    self._history_auto_import,
                    self._history_zone,
                )
        self.startup.unbind_vendor()
        await self.charging.close()
        self._closed = True

        await self.stop_history_schedule(preserve=True)
        # Wait for an active capture to release its connection. Pending
        # requests recheck the closed flag inside the shared lock.
        async with self.lock:
            pass

    def reopen(self, *, rollback=False):
        previous, self._history_before_close = self._history_before_close, None
        self._closed = False
        if (
            rollback
            and previous
            and (self._history_task is None or self._history_task.done())
        ):
            self._history_interval, self._history_auto_import, self._history_zone = (
                previous
            )
            # Resume the existing opt-in after a full interval, without touching storage.
            self._history_task = asyncio.create_task(self._history_loop())

    async def run(
        self,
        kind,
        *,
        enable=False,
        allow_active_test=False,
        timeout=45,
        history_records=None,
        guided=False,
        history_start_offset=0,
        scheduled_crank=False,
        raw_offset_probe=False,
        _sync_client=None,
        _preflight=False,
    ):
        if not enable:
            raise PermissionError("Experimental capture requires explicit opt-in")
        if kind not in REQUESTS:
            raise ValueError("Unsupported capture")
        if kind.startswith("charging_stage_") or allow_active_test:
            raise PermissionError("Use the guided charging action for each test stage")
        if not 0 < timeout <= 120:
            raise ValueError("Invalid timeout")
        if type(raw_offset_probe) is not bool:
            raise ValueError("Invalid raw offset observation flag")
        if raw_offset_probe:
            validate_raw_offset_probe(
                kind, history_records, history_start_offset, timeout
            )
            if guided or scheduled_crank or allow_active_test:
                raise ValueError("Raw offset observation is standalone only")
        capture_request(
            kind, history_records, history_start_offset=history_start_offset
        )
        shared = _sync_client is not None
        if _preflight and not (shared and kind == "history" and history_records == 10):
            raise ValueError("Preflight requires the scheduled ten-point request")
        if shared and not (
            self._sync_owner == (asyncio.current_task(), _sync_client)
            and self.lock.locked() and kind in ("history", "cranking")
        ):
            raise PermissionError("Shared session requires the active synchronization task")
        async with nullcontext() if shared else self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            if raw_offset_probe and self.charging.active:
                raise RuntimeError("Guided charging sequence in progress")
            if kind == "cranking" and self.crank_profile() == "ineligible":
                raise ValueError("Crank reads unavailable for a 6 V or energy storage profile")
            if scheduled_crank and (
                kind != "cranking" or not self.scheduled_crank_allowed()
            ):
                raise PermissionError(
                    "Scheduled crank read not enabled or charging test in progress"
                )
            if guided and not kind.startswith("charging_stage_"):
                raise ValueError("Guided mode is only for charging")
            from . import result_archive as tests

            if kind == "cranking" or kind.startswith("charging_stage_"):
                if (
                    self.test_archive_error
                    or not tests.capacity(self.test_archive)["can_capture"]
                ):
                    raise RuntimeError(
                        "Test archive requires review or has reached capacity; existing evidence retained"
                    )
                if any(
                    (self.latest.get(k) or {}).get("test_archive_outcome")
                    == "archive_capacity"
                    for k in tests.KINDS
                ):
                    raise RuntimeError(
                        "Unarchived test evidence requires review before another capture"
                    )
            ordinary = (
                kind == "history" and not raw_offset_probe and not history_start_offset
            )
            rolling = ordinary and shared
            if ordinary and not rolling and self.manual_full:
                raise RuntimeError("Review pending history before another acquisition")
            if ordinary:
                self._progress("acquiring", 0)
            capture = None
            session_error = None
            cancelled = None
            try:
                radio = nullcontext() if shared else self.radio_session(kind, 55 + timeout)
                connection = nullcontext(_sync_client) if shared else self.connect()
                async with radio, connection as client:
                    capture = await capture_session(
                        client,
                        kind,
                        explicitly_enabled=True,
                        progress=self._progress if ordinary else None,
                        allow_active_test=allow_active_test,
                        timeout=900 if rolling and history_records > 120 else timeout,
                        settle_seconds=0 if shared else self.settle_seconds,
                        history_records=history_records,
                        history_start_offset=history_start_offset,
                        raw_offset_probe=raw_offset_probe,
                    )
            except asyncio.CancelledError as exc:
                cancelled = exc
                if isinstance(exc, CaptureCancelled):
                    capture = exc.capture
                if capture is None:
                    capture = {
                        "kind": kind,
                        "frames_hex": [],
                        "hardware_validated": False,
                    }
                capture = {**capture, "outcome": "cancelled"}
            except Exception as exc:  # noqa: BLE001 - retain backend failure type with raw evidence
                session_error = type(exc).__name__
                if capture is None:
                    capture = {
                        "kind": kind,
                        "outcome": "session_error",
                        "frames_hex": [],
                        "hardware_validated": False,
                    }
            finals = capture.pop("charge_finals", {})
            if finals:
                await self.receive_charge_locked({bytes.fromhex(k): v for k, v in finals.items()})
            if ordinary:
                self._progress("processing", self.history_progress["bytes_received"])
            # Store raw capture before attempting decoding. Keep at most one
            # capture per command, bounded by capture_session's byte limit.
            record = {
                "received_at": datetime.now(UTC).isoformat(),
                "capture": capture,
                "session_error": session_error,
            }
            try:
                if capture["frames_hex"]:
                    record["report"] = (await asyncio.to_thread(replay, capture)
                                        if rolling else replay(capture))
            except (ValueError, KeyError, TypeError) as exc:
                record["decode_error"] = type(exc).__name__
            if raw_offset_probe:
                # Keep the evidence outside ordinary history and candidate storage.
                record["capture"]["raw_offset_probe"] = True
                previous = self.offset_observation
                self.offset_observation = record
                try:
                    await self._save()
                except BaseException:
                    self.offset_observation = previous
                    raise
                self.notify()
                if cancelled is not None:
                    raise cancelled
                return record
            previous_pending = self.pending_history
            if rolling and self._clean_history(record) and capture["outcome"] == "end_marker_candidate":
                from .sync import _counted_span

                if await asyncio.to_thread(_counted_span, capture) is None:
                    record["decode_error"] = "history_count_mismatch"
            if ordinary and not _preflight:
                if rolling:
                    prepared = await asyncio.to_thread(self._prepare_history, record, rolling=True)
                    self._retain_history(record, rolling=True, prepared=prepared)
                else:
                    self._retain_history(record)
                self._progress(
                    "pending_review" if "pending_id" in record else "no_import",
                    self.history_progress["bytes_received"],
                )
            if _preflight:
                self._progress("preflight_complete" if self._clean_history(record) else "preflight_failed",
                               self.history_progress["bytes_received"])
            if scheduled_crank:
                record["scheduled_crank"] = True
            previous_latest = dict(self.latest)
            previous_candidates = dict(self.last_candidate)
            self.latest[kind] = record
            if (
                capture["outcome"]
                in ("response_candidate", "end_marker_candidate", "no_data_candidate")
                and (
                    kind != "version"
                    or (
                        capture["outcome"] == "response_candidate"
                        and not record.get("decode_error")
                        and (record.get("report") or {})
                        .get("decoded", {})
                        .get("version_candidate")
                    )
                )
                and not _preflight
                and not record.get("decode_error")
                and not session_error
                and not capture.get("transport_error")
                and not capture.get("notification_cleanup_error")
                and not capture.get("invalid_frames")
            ):
                self.last_candidate[kind] = record
            previous_test_archive = self.test_archive
            if kind in tests.KINDS:
                archived = tests.candidate(record, profile=self.app_profile_settings)
                self.test_archive, record["test_archive_outcome"] = tests.add(
                    self.test_archive, archived
                )
            previous_notifications = self.notification_state
            if (
                kind == "cranking"
                and record.get("test_archive_outcome") == "archived_candidate"
                and cancelled is None
                and not self._closed
                and capture["outcome"] == "end_marker_candidate"
                and not session_error
                and not capture.get("transport_error")
                and not capture.get("notification_cleanup_error")
                and not capture.get("invalid_frames")
            ):
                from .notifications import abnormal

                events, self.notification_state = abnormal(
                    self.notification_settings,
                    self.notification_state,
                    (record.get("report") or {}).get("decoded"),
                    datetime.now(UTC).timestamp(),
                )
                if events:
                    record["notification_events"] = events
            try:
                await self._save()
            except BaseException:
                self.pending_history = previous_pending
                if ordinary:
                    self._progress(
                        "save_failed", self.history_progress["bytes_received"]
                    )
                self.latest = previous_latest
                self.last_candidate = previous_candidates
                self.test_archive = previous_test_archive
                self.notification_state = previous_notifications
                if kind == "cranking":
                    self.report_radio(**crank_fields({**record, "test_archive_outcome": "save_failed"}))
                raise
            if kind == "cranking":
                self.report_radio(**crank_fields(record))
            self.notify()
            if self.notification_sink is not None and not self._closed:
                for event in record.get("notification_events", []):
                    self.notification_sink(event)
            if cancelled is not None:
                raise cancelled
            return record

    async def _save(self):
        await self.storage.async_save(
            {
                "pending_history": self.pending_history,
                "test_archive": self._test_archive_unparsed
                if self.test_archive_error
                else self.test_archive,
                "latest": self.latest,
                "last_candidate": self.last_candidate,
                "version_legacy_review": self.version_legacy_review,
                "offset_observation": self.offset_observation,
                "profile_observation": self.profile_observation,
                "app_profile_settings": self.app_profile_settings,
                "app_profile_legacy_review": self.app_profile_legacy_review,
                "app_device_settings": self.app_device_settings,
                "app_trip_metadata": self.app_trip_metadata,
                "parking_timer": self.parking_timer,
                "history_candidate": self.history_candidate,
                "journey_candidate": self.journey_candidate,
                "journey_points": self.journey_points,
                "journey_barriers": self.journey_barriers,
                "history_schedule": self._history_schedule_saved,
                "alarm_settings": self.alarm_settings,
                "alarm_sent": self.alarm_sent,
                "persistent_alerts": self.persistent_alerts,
                "configuration_attempt": self.configuration_attempt,
                "notification_settings": self.notification_settings,
                "notification_state": self.notification_state,
                "scheduled_attempts": self.scheduled_attempts,
                "scheduled_attempts_dropped": self.scheduled_attempts_dropped,
            }
        )

    async def receive_charge_locked(self, finals, *, guided=False):
        """Handle independent FFF4 finals while the entry operation owns the lock."""
        from . import result_archive as tests

        if not self.lock.locked():
            raise RuntimeError("Entry lock required")
        if self._closed or self.test_archive_error:
            self.last_passive_charge = "archive_unavailable"
            return
        previous = self.test_archive
        updated = previous
        for raw, received in finals.items():
            if len(raw) != 16:
                continue
            capture = {
                "kind": "charging_stage_3", "frames_hex": [raw.hex()],
                "outcome": "response_candidate", "invalid_frames": 0,
                "frame_times_ms": [0],
            }
            row = tests.candidate({"capture": capture, "received_at": received},
                                  profile=self.app_profile_settings)
            if row is None:
                self.last_passive_charge = "invalid_response"
                continue
            row["source"] = "guided_notification" if guided else "passive_notification"
            updated, self.last_passive_charge = tests.add(updated, row)
        if updated is previous:
            return
        self.test_archive = updated
        try:
            await self._save()
        except BaseException as exc:
            self.test_archive = previous
            self.last_passive_charge = "save_failed"
            if not isinstance(exc, Exception):
                raise
            _LOGGER.warning("Could not save unsolicited charging result (%s)", type(exc).__name__)
            return
        self.notify()

    async def import_charge(self, encrypted_frame, received_at):
        """Replay a recorded final response. No device access or inferred test profile."""
        from . import result_archive as tests
        from .protocol import decrypt_notification

        when = stamp(received_at)
        if when > datetime.now(UTC) or len(encrypted_frame) != 32:
            raise ValueError(
                "Expected an existing capture and its original receipt time"
            )
        raw = bytes.fromhex(encrypted_frame)
        if len(raw) != 16 or not decrypt_notification(raw).startswith(
            bytes.fromhex("d1550403")
        ):
            raise ValueError("Expected one final charging response")
        capture = {
            "kind": "charging_stage_3",
            "frames_hex": [raw.hex()],
            "outcome": "response_candidate",
            "invalid_frames": 0,
            "frame_times_ms": [0],
        }
        row = tests.candidate({"capture": capture, "received_at": when.isoformat()})
        if row is None:
            raise ValueError("No supported charging result")
        row["source"] = "imported_response"
        async with self.lock:
            if self._closed or self.test_archive_error:
                raise RuntimeError("Archive unavailable")
            previous = self.test_archive
            updated, state = tests.add(previous, row)
            if state == "archive_capacity":
                raise ValueError("Archive capacity reached")
            if state == "archived_candidate":
                self.test_archive = updated
                try:
                    await self._save()
                except BaseException:
                    self.test_archive = previous
                    raise
                self.notify()
            return {"id": row["id"], "outcome": state, "hardware_validated": False}

    async def read_test_archive(self, **options):
        from . import result_archive as tests

        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            if self.test_archive_error:
                raise ValueError("Stored test archive requires review")
            return tests.page(self.test_archive, **options)

    def guided_status(self):
        remaining = max(0, self.charging.deadline - asyncio.get_running_loop().time())
        return {
            "active": self.charging.active,
            "next_stage": self.charging.step if self.charging.active else 1,
            "expires_in_seconds": int(remaining),
            "app_countdown_emissions": 7,
            "automatic_execution": False,
            "response_is_not_verified_success": True,
            "hardware_validated": False,
        }

    async def reset_guided_charging(self):
        await self.charging.close()
        return self.guided_status()

    async def configure_alarms(
        self,
        *,
        enabled=None,
        thresholds=None,
        lower_threshold=None,
        upper_threshold=None,
    ):
        from .alarms import validate_settings

        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            previous, sent = self.alarm_settings, self.alarm_sent
            if thresholds is not None and (
                lower_threshold is not None or upper_threshold is not None
            ):
                raise ValueError(
                    "Choose either threshold pair or individual threshold updates"
                )
            if thresholds is None:
                thresholds = [
                    previous["thresholds"][0]
                    if lower_threshold is None
                    else lower_threshold,
                    previous["thresholds"][1]
                    if upper_threshold is None
                    else upper_threshold,
                ]
            settings = validate_settings(
                previous["enabled"] if enabled is None else enabled,
                thresholds,
                existing=previous["thresholds"],
            )
            if settings != previous:
                self.alarm_settings, self.alarm_sent = settings, {}
                try:
                    await self._save()
                except BaseException:
                    self.alarm_settings, self.alarm_sent = previous, sent
                    raise
            return self.alarm_status()

    def alarm_status(self):
        return {
            "enabled": self.alarm_settings["enabled"],
            "thresholds": list(self.alarm_settings["thresholds"]),
            "last_event_epoch": {
                k: (v if v >= 0 else -v - 1) for k, v in self.alarm_sent.items()
            },
            "rearmed_threshold_indices": [
                int(k) + 1 for k, v in self.alarm_sent.items() if v < 0
            ],
            "cooldown_seconds": 300,
            "source": "fresh_tracker_reported_soc",
            "delivery": "ha_event_only",
        }

    async def observe_soc_locked(self, soc, *, now_epoch=None):
        """Called only under the coordinator operation lock, after fresh telemetry."""
        from .alarms import evaluate

        if self._closed or not self.alarm_settings["enabled"]:
            return []
        now = datetime.now(UTC).timestamp() if now_epoch is None else now_epoch
        events, updated = evaluate(self.alarm_settings, self.alarm_sent, soc, now)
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

        return {
            **self.notification_settings,
            "state": dict(self.notification_state),
            "interval_options_hours": list(INTERVALS),
            "delivery": "ha_event_only",
            "scheduled_crank_result": self._scheduled_crank_result,
            "scheduled_crank_requires_history_schedule": True,
            "scheduled_crank_history_schedule_running": self.history_schedule_status()[
                "running"
            ],
            "hardware_validated": False,
        }

    async def configure_notifications(self, **options):
        from .notifications import settings

        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            previous = self.notification_settings
            # An omitted field is not consent to change an existing preference.
            merged = {**previous, **options}
            cfg = settings(**merged)
            self.notification_settings = cfg
            try:
                await self._save()
            except BaseException:
                self.notification_settings = previous
                raise
            self.notify()
            return self.notification_status()

    async def save_app_alerts(
        self,
        *,
        daily_enabled,
        daily_hours,
        abnormal_enabled,
        abnormal_hours,
        scheduled_crank_enabled,
        alarm_enabled,
        lower_threshold,
        upper_threshold,
        persistent_alerts=None,
    ):
        """Atomically save the native options form; never start a schedule."""
        from .alarms import validate_settings
        from .notifications import settings

        new_notifications = settings(
            daily_enabled=daily_enabled,
            daily_hours=daily_hours,
            abnormal_enabled=abnormal_enabled,
            abnormal_hours=abnormal_hours,
            scheduled_crank_enabled=scheduled_crank_enabled,
        )
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            new_alarms = validate_settings(
                alarm_enabled,
                [lower_threshold, upper_threshold],
                existing=self.alarm_settings["thresholds"],
            )
            old_alarms, old_sent, old_notifications = (
                self.alarm_settings,
                self.alarm_sent,
                self.notification_settings,
            )
            previous_destination = self.persistent_alerts
            if persistent_alerts is not None:
                if type(persistent_alerts) is not bool:
                    raise ValueError("Expected a boolean notification preference")
                self.persistent_alerts = persistent_alerts
            self.alarm_settings = new_alarms
            self.alarm_sent = {} if new_alarms != old_alarms else old_sent
            self.notification_settings = new_notifications
            try:
                await self._save()
            except BaseException:
                self.persistent_alerts = previous_destination
                self.alarm_settings, self.alarm_sent, self.notification_settings = (
                    old_alarms,
                    old_sent,
                    old_notifications,
                )
                raise
            self.notify()
            return {
                "notification_settings": self.notification_status(),
                "soc_alarm_settings": self.alarm_status(),
            }

    async def observe_periodic_locked(
        self, soc, status, voltage, *, soc_alarm=False, now_epoch=None
    ):
        from .notifications import periodic

        if self._closed:
            return []
        now = datetime.now(UTC).timestamp() if now_epoch is None else now_epoch
        events, updated = periodic(
            self.notification_settings,
            self.notification_state,
            soc,
            status,
            voltage,
            now,
            soc_alarm=soc_alarm,
        )
        if updated != self.notification_state:
            previous = self.notification_state
            self.notification_state = updated
            try:
                await self._save()
            except BaseException:
                self.notification_state = previous
                raise
        return events

    def read(self, kind, *, candidate=False):
        return (self.last_candidate if candidate else self.latest).get(kind)

    async def analyze_history(
        self, payload, *, first_timestamp=None, newest_first=True
    ):
        """Legacy offline candidate analysis only. Never import calendar samples."""
        if (
            not isinstance(payload, bytes)
            or not payload
            or type(newest_first) is not bool
        ):
            raise ValueError("Explicit history bytes and direction required")
        if (
            not isinstance(first_timestamp, datetime)
            or first_timestamp.utcoffset() is None
        ):
            raise ValueError("Independent timezone-aware point anchor required")
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            record = self.last_candidate.get("history")
            if not record or record.get("session_error") or record.get("decode_error"):
                raise ValueError("No usable history candidate")
            result, points, journeys = await asyncio.to_thread(
                _analyze_points,
                record,
                payload,
                first_timestamp,
                newest_first,
                self.journey_points,
                self.journey_barriers,
                self.journey_candidate,
            )
            old = (
                self.latest,
                self.last_candidate,
                self.journey_points,
                self.journey_candidate,
            )
            updated = {**record, "report": result}
            if self.latest.get("history") == record:
                self.latest = {**self.latest, "history": updated}
            self.last_candidate = {**self.last_candidate, "history": updated}
            self.journey_points, self.journey_candidate = points, journeys
            try:
                await self._save()
            except BaseException:
                (
                    self.latest,
                    self.last_candidate,
                    self.journey_points,
                    self.journey_candidate,
                ) = old
                raise
            self.notify()
            return deepcopy(result)

    async def journey_summary(self):
        """Read previously attributed candidate intervals without contacting a device."""
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            record = self.last_candidate.get("history") or {}
            decoded = (record.get("report") or {}).get("decoded") or {}
            if (
                not self.journey_points
                and not self.journey_candidate
                and decoded.get("anchor_source") != "caller_supplied"
            ):
                return {
                    "available": False,
                    "reason": "explicit_timestamp_anchor_required",
                    "timestamps_hardware_validated": False,
                }
            trips = sorted(
                self.journey_candidate.values(), key=lambda t: t.get("start", "")
            )
            # Existing beta 10 analyses can still be viewed before re-analysis.
            source = "persistent_candidate_archive"
            if not trips and not self.journey_points:
                trips = decoded.get("trips", [])
                source = "single_candidate_capture"
            journeys = []
            for trip in trips[-100:]:
                # Legacy summaries may have only a duration. Never invent an ID.
                start, end = trip.get("start"), trip.get("end")
                key = (
                    start + "/" + end
                    if isinstance(start, str) and start and isinstance(end, str) and end
                    else None
                )
                journeys.append(
                    {
                        **trip,
                        "journey_id": key,
                        "metadata": deepcopy(self.app_trip_metadata.get(key))
                        if key
                        else None,
                    }
                )
            return {
                "available": True,
                "capture_received_at": record.get("received_at"),
                "journey_count_candidate": len(trips),
                "total_duration_seconds_candidate": sum(
                    t["duration_seconds"] for t in trips
                ),
                "journeys": journeys,
                "truncated": len(trips) > 100,
                "source": source,
                "unresolved_discontinuities": deepcopy(
                    list(self.journey_barriers.values())[-100:]
                ),
                "unresolved_discontinuity_count": len(self.journey_barriers),
                "timestamps_hardware_validated": False,
            }

    def summary(self):
        return {
            kind: {
                "received_at": record.get("received_at"),
                "outcome": record.get("capture", {}).get("outcome"),
                "hardware_validated": False,
            }
            for kind, record in self.latest.items()
        }

    def _progress(self, phase, count, estimate=None):
        previous = self.history_progress
        self.history_progress = {"phase": phase, "bytes_received": count}
        if estimate is not None:
            self.history_progress["percent_candidate"] = estimate
        if (
            phase != previous["phase"]
            or estimate is not None
            and estimate // 10 != previous.get("percent_candidate", -10) // 10
            or count // 4096 != previous["bytes_received"] // 4096
        ):
            self.notify()

    @property
    def rolling_sync(self):
        return (self._history_schedule_saved or {}).get("rolling") is True

    @property
    def manual_full(self):
        return sum(not row.get("rolling") for row in self.pending_history.values()) >= MAX_PENDING

    def _prepare_history(self, record, *, rolling):
        from .sync import ordinary_history_span

        cap = record.get("capture", {})
        if (
            cap.get("kind") != "history"
            or cap.get("history_start_offset", 0)
            or cap.get("raw_offset_probe")
            or not cap.get("frames_hex")
            or not record.get("received_at")
        ):
            return
        try:
            eligible = (
                not record.get("session_error")
                and not record.get("decode_error")
                and ordinary_history_span(cap) is not None
            )
        except (TypeError, ValueError, KeyError):
            eligible = False
        if cap.get("outcome") == "no_data_candidate":
            return
        if rolling and not self._clean_history(record):
            # Keep the failed attempt in latest and the ledger. It must
            # never evict a previously complete automatic capture.
            return
        item = {
            "capture": cap,
            "received_at": record["received_at"],
            "eligible": eligible,
            "purpose": "ordinary",
            "session_error": record.get("session_error"),
        }
        if record.get("decode_error"):
            item["decode_error"] = record["decode_error"]
        if rolling:
            item["rolling"] = True
            if eligible and cap.get("command_started_at"):
                from .sync import apk_request_reference, ordinary_timestamp_candidate

                reference = apk_request_reference(stamp(cap["command_started_at"]))
                samples = ordinary_timestamp_candidate(cap, reference)
                if samples:
                    item["newest_candidate_utc"] = samples[0].timestamp.isoformat()
                    item["oldest_candidate_utc"] = samples[-1].timestamp.isoformat()
            elif not eligible and cap.get("command_started_at"):
                # Lbg.d stores qualifying event rows as well as ordinary
                # samples. The first accepted slot is the request reference.
                # Keep this cursor separate from manual calendar evidence.
                from .sync import apk_request_reference, mixed_sample_slots

                try:
                    mixed_sample_slots(cap)
                    reference = apk_request_reference(stamp(cap["command_started_at"]))
                except (KeyError, TypeError, ValueError, OverflowError):
                    pass  # Unknown markers and gaps cannot advance this cursor.
                else:
                    item["mixed_sync_reference_utc"] = reference.isoformat()
        return digest(item), item

    def _retain_history(self, record, *, rolling=False, prepared=None):
        if not rolling:
            prepared = self._prepare_history(record, rolling=False)
        if not prepared:
            return
        key, item = prepared
        pending = {**self.pending_history, key: item}
        if rolling:
            # Persisted insertion order is receipt order, independent of clock corrections.
            recent = [k for k, row in pending.items() if row.get("rolling")]
            if len(recent) > MAX_ROLLING:
                del pending[recent[0]]
        self.pending_history = pending
        record["pending_id"] = key

    @staticmethod
    def pending_summary(key, item):
        """Classify a snapshot without changing old inbox keys or raw captures."""
        from .sync import mixed_sample_slots

        imported = bool(item.get("samples_imported"))
        mixed = False
        details = {}
        if not (
            item["eligible"]
            or imported
            or item.get("session_error")
            or item.get("decode_error")
        ):
            try:
                samples, events = mixed_sample_slots(item["capture"])
            except (KeyError, TypeError, ValueError, OverflowError):
                pass
            else:
                mixed = True
                details = {
                    "anchor_word_index": samples[0][1].index,
                    "recoverable_samples": len(samples),
                    "event_records_held": events,
                }
        cap = item["capture"]
        return {
            "pending_id": key,
            "rolling": item.get("rolling", False),
            "newest_candidate_utc": item.get("newest_candidate_utc"),
            "oldest_candidate_utc": item.get("oldest_candidate_utc"),
            "received_at": item["received_at"],
            "can_anchor": item["eligible"] or mixed,
            "samples_only": mixed,
            "samples_imported": imported,
            "outcome": cap["outcome"],
            "advertised_count": cap.get(
                "advertised_count_candidate", cap.get("advertised_count")
            ),
            **details,
        }

    async def discard_history_capture(self, pending_id):
        """Forget one explicitly selected inbox item, never an imported sample."""
        async with self.lock:
            if self._closed or pending_id not in self.pending_history:
                raise ValueError("Capture is no longer pending")
            previous = self.pending_history
            self.pending_history = {
                k: v for k, v in previous.items() if k != pending_id
            }
            try:
                await self._save()
            except BaseException:
                self.pending_history = previous
                raise
            self.notify()

    async def reconcile_history(
        self,
        reference,
        *,
        reference_source,
        pending_id,
        commit=False,
        samples_only=False,
        nominal_voltage=None,
        battery_type=None,
        profile_source=None,
    ):
        """Explicit offline import of ordinary candidate records."""
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            record = self.pending_history.get(pending_id)
            if (
                not record
                or digest(record) != pending_id
                or record.get("samples_imported")
                or record.get("decode_error")
                or record.get("session_error")
            ):
                raise ValueError("Unknown or ineligible ordinary capture")
            if (
                reference.utcoffset() is None
                or reference > stamp(record["received_at"])
                or not isinstance(reference_source, str)
                or len(reference_source) > 256
            ):
                raise ValueError(
                    "Independent timezone-aware reference at or before receipt required"
                )
            if not commit:
                samples_only = not record["eligible"]
            if samples_only != (not record["eligible"]):
                raise ValueError("Use import_samples only for a reviewed mixed capture")
            result = await asyncio.to_thread(
                merge_ordinary,
                self.history_candidate,
                record["capture"],
                reference,
                reference_source=reference_source,
                nominal_voltage=nominal_voltage,
                battery_type=battery_type,
                profile_source=profile_source,
                samples_only=samples_only,
            )
            # An ordinary anchor cannot imply a newer event after receipt.
            if samples_only and reference.astimezone(UTC) + timedelta(
                minutes=2 * result["newer_event_slots"]
            ) > stamp(record["received_at"]):
                raise ValueError("Anchor places newer events after capture")
            rows = result.pop("records")
            accepted = result.pop("committed")
            if len(rows) > MAX_HISTORY_RECORDS:
                raise ValueError("Candidate archive capacity exceeded")
            if not result["inserted"] and not result["duplicates"]:
                accepted = False
            if accepted and commit:
                if samples_only and record.get("rolling") and self.manual_full:
                    raise ValueError("Make room for retained event evidence before importing")
                previous_pending = self.pending_history
                self.pending_history = {
                    k: v for k, v in self.pending_history.items() if k != pending_id
                }
                if samples_only:
                    # Keep the original event evidence inside the same inbox
                    # bound. A fresh digest prevents replay at another anchor.
                    held = {
                        **record,
                        "samples_imported": True,
                        "sample_anchor": reference.isoformat(),
                    }
                    held.pop("rolling", None)
                    retained_id = digest(held)
                    self.pending_history[retained_id] = held
                    result["retained_pending_id"] = retained_id
                previous = self.history_candidate
                self.history_candidate = rows
                try:
                    await self._save()
                except BaseException:
                    self.history_candidate = previous
                    self.pending_history = previous_pending
                    raise
                self.notify()
            return {
                **result,
                "accepted": accepted,
                "persisted": bool(accepted and commit),
                "candidate_record_count": len(rows),
                "timestamps_hardware_validated": False,
            }

    def local_preferences(self):
        from .preferences import device_settings

        return {
            "settings": device_settings(None, **self.app_device_settings),
            "scope": "per_entry_HA_adaptation",
            "gps_collection_active": False,
            "language_source": "HA_frontend",
            "temperature_source": "existing_HA_entity_settings",
            "tracker_write_performed": False,
            "notification_settings": self.notification_status(),
            "soc_alarm_settings": self.alarm_status(),
        }

    async def save_local_preferences(self, *, commit=False, **options):
        from .preferences import device_settings

        if type(commit) is not bool:
            raise ValueError("Explicit commit flag required")
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            previous = self.app_device_settings
            updated = device_settings(previous, **options)
            if commit:
                self.app_device_settings = updated
                try:
                    await self._save()
                except BaseException:
                    self.app_device_settings = previous
                    raise
                self.notify()
            return {
                "settings": updated,
                "persisted_locally": commit,
                "tracker_write_performed": False,
                "gps_collection_active": False,
                "scope": "per_entry_HA_adaptation",
            }

    def app_profile_status(self):
        from .app_profile import profile_status

        return {
            **profile_status(self.app_profile_settings, self.profile_observation),
            "legacy_settings_require_review": self.app_profile_legacy_review
            is not None,
            "legacy_settings": self.app_profile_legacy_review,
        }

    async def save_basic_battery(self, application, profile, name, expected):
        """Commit name and profile in a single store update, preserving other preferences."""
        from .app_catalog import named_profile, PROFILES
        from .app_profile import profile_settings
        from .preferences import device_settings

        voltage, scene = map(int, application.split("/"))
        async with self.lock:
            previous = self.app_profile_settings, self.app_device_settings
            if self._closed or previous != expected:
                raise RuntimeError("Settings changed")
            saved = self.app_profile_settings or {}
            if saved.get("custom_curve_payload_branch") or PROFILES[profile]["custom"]:
                if (profile, voltage, scene) != (
                    saved.get("profile_id"), saved.get("nominal_voltage"), saved.get("scene")
                ):
                    raise ValueError("Use advanced settings to change a custom curve")
                updated = saved
            else:
                updated = profile_settings(saved, **named_profile(voltage, profile, scene))
            preferences = device_settings(self.app_device_settings, device_name=name)
            self.app_profile_settings, self.app_device_settings = updated, preferences
            try:
                await self._save()
            except BaseException:
                self.app_profile_settings, self.app_device_settings = previous
                raise
            self.report_radio(crank_profile=self.crank_profile())
            self.notify()

    async def save_app_profile(
        self, *, commit=False, expected_preview_sha256=None, **options
    ):
        from .app_profile import profile_settings, profile_status

        if type(commit) is not bool:
            raise ValueError("Explicit commit flag required")
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            updated = profile_settings(self.app_profile_settings, **options)
            if expected_preview_sha256 is not None:
                import hmac

                if not isinstance(
                    expected_preview_sha256, str
                ) or not hmac.compare_digest(
                    expected_preview_sha256, updated["local_preview_sha256"]
                ):
                    raise ValueError("Local profile changed since preview")
            if commit:
                previous = self.app_profile_settings
                self.app_profile_settings = updated
                try:
                    await self._save()
                except BaseException:
                    self.app_profile_settings = previous
                    raise
                self.report_radio(crank_profile=self.crank_profile())
                self.notify()
            return {
                **profile_status(updated, self.profile_observation),
                "persisted_locally": commit,
            }

    async def save_named_profile(
        self,
        *,
        nominal_voltage,
        profile,
        scene,
        commit=False,
        curve=None,
        reset_curve=False,
        expected_preview_sha256=None,
    ):
        from .app_catalog import named_profile

        return await self.save_app_profile(
            **named_profile(nominal_voltage, profile, scene),
            curve=curve,
            reset_curve=reset_curve,
            commit=commit,
            expected_preview_sha256=expected_preview_sha256,
        )

    async def edit_soc_point(self, *, soc_percent, voltage, commit=False):
        from .app_profile import profile_settings, profile_status

        if (
            type(commit) is not bool
            or type(soc_percent) is not int
            or soc_percent not in range(0, 101, 10)
        ):
            raise ValueError("Choose one of the 11 SOC points and explicit commit flag")
        async with self.lock:
            if self._closed or self.app_profile_settings is None:
                raise RuntimeError("Save a named local profile first")
            previous = self.app_profile_settings
            if not previous["custom_curve_payload_branch"]:
                raise ValueError(
                    "Select a custom battery profile to edit the SOC curve"
                )
            curve = list(previous["effective_curve_v"])
            curve[(100 - soc_percent) // 10] = voltage
            options = {
                k: previous[k]
                for k in (
                    "nominal_voltage",
                    "battery_type",
                    "lead_type",
                    "soc_type",
                    "scene",
                )
            }
            updated = profile_settings(previous, **options, curve=curve)
            if commit:
                self.app_profile_settings = updated
                try:
                    await self._save()
                except BaseException:
                    self.app_profile_settings = previous
                    raise
                self.report_radio(crank_profile=self.crank_profile())
                self.notify()
            return {
                **profile_status(updated, self.profile_observation),
                "persisted_locally": commit,
            }

    def assessment_preview(self, nominal_voltage, battery_type):
        from .presentation import assessment

        def decoded(kind):
            record = self.read(kind) or {}
            cap = record.get("capture") or {}
            if (
                record.get("session_error")
                or record.get("decode_error")
                or cap.get("transport_error")
                or cap.get("notification_cleanup_error")
                or cap.get("invalid_frames")
                or cap.get("outcome")
                not in (
                    "end_marker_candidate",
                    "response_candidate",
                    "no_data_candidate",
                )
            ):
                return None
            return (record.get("report") or {}).get("decoded")

        return assessment(
            nominal_voltage,
            battery_type,
            crank=decoded("cranking"),
            charging=decoded("charging_stage_3"),
        )

    async def read_history_view(self, **options):
        """Calendar and chart projection of the candidate archive only."""
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            # ZoneInfo may read files. Keep timezone lookup and the archive walk
            # off the HA loop and work on one stable snapshot.
            return await asyncio.to_thread(
                attributed_view, self.history_candidate, **options
            )

    async def read_history_archive(self, *, limit=100, before=None):
        """Return a bounded newest-first page; before is an exclusive UTC cursor."""
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("Limit must be an integer from 1 to 500")
        if before is not None and before.utcoffset() is None:
            raise ValueError("Cursor must include a timezone")
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            rows = []
            for key, row in self.history_candidate.items():
                stamp = datetime.fromisoformat(key)
                if stamp.utcoffset() is None or not isinstance(row, dict):
                    raise ValueError("Invalid candidate archive record")
                if before is None or stamp < before:
                    rows.append((stamp, row))
            rows.sort(key=lambda pair: pair[0], reverse=True)
            page = rows[:limit]
            return {
                "records": [dict(row) for _, row in page],
                "archive_count": len(self.history_candidate),
                "next_before": page[-1][0].astimezone(UTC).isoformat()
                if len(rows) > limit
                else None,
                "timestamps_hardware_validated": False,
            }

    async def plan_history_sync(self, now, *, cap=10):
        """Preview the APK-derived count calculation without sending a request."""
        from .sync import plan_history, preview_backfill, recent_recovery_plan

        if type(cap) is not int or not 1 <= cap <= 10:
            raise ValueError("Experimental planning cap must be 1 to 10")
        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            latest = max(
                (datetime.fromisoformat(k) for k in self.history_candidate),
                default=None,
            )
            result = plan_history(now, latest, cap=cap)
            timestamps = [datetime.fromisoformat(k) for k in self.history_candidate]
            return {
                **result,
                "backfill_preview": preview_backfill(now, timestamps, cap=cap),
                "recent_recovery_preview": recent_recovery_plan(
                    now, timestamps, cap=cap
                ),
                "archive_count": len(self.history_candidate),
                "latest_candidate_utc": latest.astimezone(UTC).isoformat()
                if latest is not None
                else None,
                "archive_timestamps_hardware_validated": False,
            }

    def crank_profile(self):
        """Apply the app test chooser filter only to known saved settings."""
        profile = self.app_profile_settings or {}
        if profile.get("nominal_voltage") == 6 or profile.get("scene") == 7:
            return "ineligible"
        if profile.get("nominal_voltage") in (12, 24) and profile.get("scene"):
            return "eligible"
        return "unknown"

    def history_schedule_status(self):
        task = self._history_task
        last = self.latest.get("cranking") or {}
        attempt = None
        if last.get("scheduled_crank") is True and isinstance(last.get("capture"), dict):
            attempt = crank_fields(last)
        return {
            "latest_scheduled_attempt": attempt,
            "running": task is not None and not task.done(),
            "interval_seconds": self._history_interval,
            "last_result": self._history_result,
            "scheduled_attempts_retained": len(self.scheduled_attempts),
            "scheduled_attempts_dropped": self.scheduled_attempts_dropped,
            "scheduled_attempts_save_error": self._history_ledger_save_error,
            "crank_enabled": self.notification_settings.get("scheduled_crank_enabled", False),
            "rolling_supported": True,
            "last_history_plan": dict(self._sync_plan) if self._sync_plan else None,
            "last_passive_charge": self.last_passive_charge,
            "last_live_return": self.last_live_return,
            "rolling": self.rolling_sync,
            "rolling_count": sum(bool(x.get("rolling")) for x in self.pending_history.values()),
            "rolling_limit": MAX_ROLLING,
            "crank_ready": self.scheduled_crank_allowed() and (self.rolling_sync or not self.manual_full),
            "crank_alerts_enabled": self.notification_settings["abnormal_enabled"],
            "manual_inbox_full": self.manual_full,
            "history_inbox_full": self.manual_full and not self.rolling_sync,
            "crank_profile": self.crank_profile(),
            "last_scheduled_crank": self._scheduled_crank_result or (
                attempt["crank_result"] if attempt else None
            ),
            "automatic_import": False,
            "legacy_auto_import_requested": self._history_auto_import,
            "recent_zero_offset_recovery_candidate": self._history_auto_import,
            "automatic_nonzero_offset_recovery": False,
            "restart_persistence": self._history_schedule_saved is not None,
            "timestamps_hardware_validated": False,
            "coverage_guaranteed": False,
        }

    async def start_history_schedule(
        self,
        *,
        enable=False,
        interval_seconds=900,
        persist=False,
        auto_import=False,
        reference_timezone=None,
        rolling=False,
        _restoring=False,
    ):
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

        if enable is not True:
            raise PermissionError(
                "Scheduled candidate acquisition requires explicit opt-in"
            )
        if type(interval_seconds) is not int or not 900 <= interval_seconds <= 86400:
            raise ValueError("Interval must be 900 to 86400 seconds")
        if type(persist) is not bool or type(auto_import) is not bool:
            raise ValueError("Schedule options must be boolean")
        if type(rolling) is not bool or (rolling and (not persist or auto_import)):
            raise ValueError("Rolling synchronization requires persistent capture-only history")
        zone = None
        if auto_import:
            if not reference_timezone or interval_seconds != 900:
                raise ValueError(
                    "Candidate auto-import requires an explicit reference timezone and 900-second interval"
                )
            try:
                zone = ZoneInfo(reference_timezone)
            except (ValueError, ZoneInfoNotFoundError, TypeError) as exc:
                raise ValueError("Invalid reference timezone") from exc
        async with self._schedule_lock, self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            if self._history_task is not None and not self._history_task.done():
                raise RuntimeError("History schedule already running")
            previous = self._history_schedule_saved
            previous_settings = self.notification_settings
            if rolling and not _restoring:
                self.notification_settings = {**previous_settings, "scheduled_crank_enabled": True}
            self._history_schedule_saved = (
                {
                    "interval_seconds": interval_seconds,
                    **({"rolling": True} if rolling else {}),
                    "auto_import": auto_import,
                    "reference_timezone": reference_timezone,
                }
                if persist
                else None
            )
            try:
                if previous != self._history_schedule_saved or previous_settings != self.notification_settings:
                    await self._save()
            except BaseException:
                self._history_schedule_saved = previous
                self.notification_settings = previous_settings
                raise
            self._history_interval = interval_seconds
            self._history_auto_import = auto_import
            self._history_zone = zone
            self._history_result = "waiting"
            self._history_task = asyncio.create_task(self._history_loop())
        return self.history_schedule_status()

    async def restore_history_schedule(self):
        if self._history_schedule_saved is not None:
            return await self.start_history_schedule(
                enable=True, persist=True, _restoring=True, **self._history_schedule_saved
            )

    async def stop_history_schedule(self, *, preserve=False):
        async with self._schedule_lock:
            task = self._history_task
            if task is not None:
                if preserve and self._closed and not task.done():
                    self._history_before_close = (
                        self._history_interval,
                        self._history_auto_import,
                        self._history_zone,
                    )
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
        task = self._history_task
        return (
            not self._closed
            and task is not None
            and not task.done()
            and self.crank_profile() != "ineligible"
            and self.notification_settings.get("scheduled_crank_enabled", False)
            and not self.charging.active
        )

    @staticmethod
    def _clean_history(history_record):
        cap = history_record.get("capture", {})
        return not (
            history_record.get("decode_error")
            or history_record.get("session_error")
            or cap.get("transport_error")
            or cap.get("notification_cleanup_error")
            or cap.get("invalid_frames")
            or cap.get("outcome") not in ("end_marker_candidate", "no_data_candidate")
        )

    async def _scheduled_crank_after_history(self, history_record, *, client=None):
        """One optional existing D15503 request after a successful scheduled history read.

        Uses the shared operation lock via run; no advertisement dependency, no
        extra timer, no automatic active tests or configuration. No retry on failure.
        """
        if not self.scheduled_crank_allowed():
            if (self.crank_profile() == "ineligible"
                    and self.notification_settings.get("scheduled_crank_enabled")):
                self._scheduled_crank_result = "profile_ineligible"
            return
        if not self._clean_history(history_record):
            self._scheduled_crank_result = "history_not_clean_skipped"
            return
        if client is None and self.lock.locked():
            # Wait once for a short overlapping poll. Never queue another BLE
            # read behind a long operation or resurrect a stopped schedule.
            try:
                async with asyncio.timeout(5):
                    async with self.lock:
                        pass
            except TimeoutError:
                self._scheduled_crank_result = "busy_skipped"
                return
            if not self.scheduled_crank_allowed() or self.lock.locked():
                self._scheduled_crank_result = "disabled_or_busy"
                return
        try:
            if client is not None and getattr(client, "is_connected", True) is False:
                self._scheduled_crank_result = "link_lost"
                return
            record = await self.run(
                "cranking", enable=True, scheduled_crank=True,
                **({"_sync_client": client} if client is not None else {}),
            )
            capture = record["capture"]
            if (
                record.get("session_error")
                or capture.get("transport_error")
                or capture.get("notification_cleanup_error")
                or capture.get("invalid_frames")
            ):
                self._scheduled_crank_result = "capture_error"
                return
            self._scheduled_crank_result = crank_outcome(record)
            return record
        except ValueError:
            self._scheduled_crank_result = (
                "profile_ineligible" if self.crank_profile() == "ineligible" else "capture_error"
            )
        except PermissionError:
            self._scheduled_crank_result = "disabled_or_guided_skipped"
        except Exception as exc:
            self._scheduled_crank_result = type(exc).__name__
            _LOGGER.warning("Scheduled crank read failed", exc_info=True)

    def _append_history_attempt(self, start, end, outcome, requested_count=None):
        from .history_ledger import append_attempt, attempt

        row = attempt(start, end, outcome, requested_count)
        self.scheduled_attempts, self.scheduled_attempts_dropped = append_attempt(
            self.scheduled_attempts, self.scheduled_attempts_dropped, row
        )
        self._history_ledger_dirty = True

    async def _flush_history_attempts_locked(self):
        if not self._history_ledger_dirty:
            return
        try:
            await self._save()
        except Exception as exc:
            self._history_ledger_save_error = type(exc).__name__
            _LOGGER.warning(
                "Could not persist scheduled acquisition evidence", exc_info=True
            )
        else:
            self._history_ledger_dirty = False
            self._history_ledger_save_error = None

    def _plan_after_preflight(self, record):
        from .sync import after_preflight

        now = datetime.now(UTC)
        latest = None
        for key, row in self.history_candidate.items():
            if not attributed(row):
                continue
            try:
                sample = stamp(key)
            except (ValueError, TypeError, OverflowError):
                continue
            if sample <= now and (latest is None or sample > latest):
                latest = sample
        # APK keeps its newest ordinary reading as the next cursor. Use the
        # estimated slot only for overlap, never for calendar attribution.
        for item in self.pending_history.values():
            if not item.get("rolling"):
                continue
            key = "newest_candidate_utc" if item.get("eligible") else "mixed_sync_reference_utc"
            if item.get(key):
                sample = stamp(item[key])
                if sample <= now and (latest is None or sample > latest):
                    latest = sample
        # Rolling sync has no Android chart or pending trip context. Keep
        # those predicates separate from HA calendar browsing (local only).
        return after_preflight(record["capture"]["advertised_count_candidate"], now, latest)

    async def _sync_cycle(self, *, scheduled):
        """One version, preflight, optional ordinary read, crank and live return."""
        if self.lock.locked() or self.charging.active or self._closed:
            raise RuntimeError("Tracker busy or unloading")
        if not scheduled and self.crank_profile() == "ineligible":
            raise ValueError("Profile does not support cranking")
        trace = {"started_at": timestamp(), "scheduled": scheduled, "stage": "connection",
                 "crank": "not_reached", "live_return": "not_requested"}
        try:
            async with self.lock, self.radio_session("history_sync", 1100), connected(self, trace=trace) as client:
                self.last_live_return = None
                await self.startup.reconnect(client)
                result = await self._sync_on_link(client, scheduled=scheduled)
                trace["stage"] = "cleanup"
            trace["stage"] = "finished"
            return result
        except asyncio.CancelledError:
            trace["error"] = "cancelled"
            raise
        except Exception as exc:
            trace["error"] = type(exc).__name__
            if scheduled and isinstance(exc, ConnectionError):
                self._scheduled_crank_result = "link_lost"
            raise
        finally:
            trace["finished_at"] = timestamp()
            self.recent_syncs.append(trace)

    async def _sync_on_link(self, client, *, scheduled):
        """Run mode 1 while the caller owns the same entry lock and subscription."""
        trace = client.trace if client.trace is not None else {}
        trace["stage"] = "preflight"
        self._sync_plan = None
        count = 10
        crank = None
        self.last_live_return = None
        try:
            self._sync_owner = (asyncio.current_task(), client)
            record = await self.run(
                "history", enable=True, history_records=count,
                _sync_client=client, _preflight=True,
            )
            trace["preflight"] = history_step(record, count)
            route = "crank"
            if self._clean_history(record):
                plan, route = self._plan_after_preflight(record)
                if plan:
                    self._sync_plan = {k: plan[k] for k in (
                        "desired_count_candidate", "requested_count", "limited_by_cap"
                    )}
                    trace["stage"] = "history"
                    count = plan["requested_count"]
                    record = await self.run(
                        "history", enable=True, history_records=count, _sync_client=client
                    )
                    trace["history"] = history_step(record, count)
            if route == "crank" and self._clean_history(record):
                trace["stage"] = "cranking"
                trace["crank"] = "attempt_incomplete"
            if scheduled:
                if route == "crank":
                    crank = await self._scheduled_crank_after_history(record, client=client)
                else:
                    self._scheduled_crank_result = route
            elif route != "crank" or not self._clean_history(record):
                raise RuntimeError("History incomplete. Crank read skipped.")
            else:
                crank = await self.run("cranking", enable=True, _sync_client=client)
            if crank:
                trace["crank"] = crank_outcome(crank)
                trace["crank_frames"] = len(crank["capture"].get("frames_hex", []))
                trace["archive"] = crank.get("test_archive_outcome")
            elif scheduled:
                trace["crank"] = self._scheduled_crank_result or "skipped"
            if not self._closed and crank and crank_outcome(crank) in ("end_marker_candidate", "no_data_candidate"):
                trace["stage"] = "return_to_live"
                try:
                    await client.return_to_live()
                    self.last_live_return = "measurement_received"
                except Exception as exc:
                    self.last_live_return = type(exc).__name__
                    # A failed return to live data must not erase or retry a crank.
                    crank = {**crank, "live_return_error": type(exc).__name__}
                trace["live_return"] = self.last_live_return
            return record, count, crank
        finally:
            self._sync_owner = None

    async def synchronize_crank(self):
        _, _, result = await self._sync_cycle(scheduled=False)
        return result

    async def _history_tick(self, window_start, window_end):
        # A busy tick is not a measurement and does not initiate a connection.
        count = None
        record = None
        paired = self.rolling_sync and asyncio.current_task() is self._history_task
        if self._closed:
            self._history_result = "closed_skipped"
        elif self.manual_full and not self.rolling_sync:
            self._history_result = "inbox_full"
        elif self.lock.locked():
            self._history_result = "busy_skipped"
        elif self.charging.active:
            self._history_result = "guided_skipped"
        else:
            try:
                # A saved recovery preference may expand the read, never authorize import.
                # Rolling sync starts with ten records and follows the APK count.
                count = 10
                if self._history_auto_import and self.history_candidate:
                    from .sync import recent_recovery_plan

                    now = datetime.now(self._history_zone)
                    timestamps = [
                        datetime.fromisoformat(k) for k in self.history_candidate
                    ]
                    plan = recent_recovery_plan(now, timestamps, cap=60)
                    count = plan["requested_count"]
                if paired:
                    # One bounded connection. Each stage disarms its callback and
                    # persists its result before the next stage can start.
                    self._scheduled_crank_result = (
                        "history_not_completed" if self.scheduled_crank_allowed() else "disabled_or_ineligible"
                    )
                    self._sync_plan = None
                    record, count, _ = await self._sync_cycle(scheduled=True)
                else:
                    record = await self.run("history", enable=True, history_records=count)
                if self._history_auto_import:
                    self._history_result = await self._import_scheduled_record(record)
                else:
                    self._history_result = (
                        "decode_error"
                        if record.get("decode_error")
                        else "session_error"
                        if record.get("session_error")
                        else "cleanup_or_transport_error"
                        if (
                            record["capture"].get("notification_cleanup_error")
                            or record["capture"].get("transport_error")
                            or record["capture"].get("invalid_frames")
                        )
                        else record["capture"]["outcome"]
                    )
            except ReconnectStopped as exc:
                count = None
                self._history_result = self._scheduled_crank_result = str(exc)
            except asyncio.CancelledError:
                self._history_result = "cancelled"
                self._append_history_attempt(
                    window_start, window_end, self._history_result, count
                )
                # Stop flushes the pending row under the shared lock.
                raise
            except Exception as exc:
                self._history_result = type(exc).__name__
                _LOGGER.warning(
                    "Scheduled candidate history capture failed", exc_info=True
                )
        self._append_history_attempt(
            window_start, window_end, self._history_result, count
        )
        async with self.lock:
            await self._flush_history_attempts_locked()
        self.notify()
        if record is not None and not paired:
            await self._scheduled_crank_after_history(record)

    async def _history_loop(self):
        # Window covers the actual wait, not a claimed span of tracker records.
        # No catch-up bursts or fabricated points.
        while not self._closed:
            start = datetime.now(UTC)
            await asyncio.sleep(self._history_interval)
            if self._closed:
                break
            await self._history_tick(start, datetime.now(UTC))

    async def _import_scheduled_record(self, record):
        # Preserve earlier schedule settings without assuming the request clock
        # is a device timestamp. Ordinary captures await independent evidence.
        capture = record.get("capture", {})
        if (
            record.get("session_error")
            or record.get("decode_error")
            or capture.get("transport_error")
            or capture.get("notification_cleanup_error")
            or capture.get("invalid_frames")
        ):
            return "capture_error"
        if capture.get("raw_offset_probe"):
            return "raw_offset_observation_not_importable"
        if capture.get("history_start_offset"):
            return "offset_capture_requires_manual_anchor"
        if not record.get("pending_id"):
            return "no_import"
        if any(not attributed(row) for row in self.history_candidate.values()):
            return "legacy_anchor_review_required"
        return "anchor_required"

    async def history_coverage(self, *, through=None):
        """Identify missing nominal slots between archived candidate timestamps."""
        from datetime import timedelta

        async with self.lock:
            if self._closed:
                raise RuntimeError("Capture manager is closed")
            stamps = sorted(datetime.fromisoformat(k) for k in self.history_candidate)
            gaps = []
            missing = 0
            irregular = 0
            for older, newer in pairwise(stamps):
                delta = (newer - older).total_seconds()
                if delta <= 0 or delta % 120:
                    irregular += 1
                    continue
                count = int(delta // 120) - 1
                if count:
                    missing += count
                    if len(gaps) < 100:
                        gaps.append(
                            {
                                "first_missing": (
                                    older + timedelta(minutes=2)
                                ).isoformat(),
                                "last_missing": (
                                    newer - timedelta(minutes=2)
                                ).isoformat(),
                                "missing_slots_candidate": count,
                            }
                        )
            from .history_ledger import trailing_uncovered

            return {
                "archive_count": len(stamps),
                "missing_slots_candidate": missing,
                "trailing_uncovered": trailing_uncovered(stamps, through),
                "scheduled_attempts": [dict(row) for row in self.scheduled_attempts],
                "scheduled_attempts_dropped": self.scheduled_attempts_dropped,
                "scheduled_attempts_save_error": self._history_ledger_save_error,
                "scheduled_windows_are_record_coverage": False,
                "interior_gaps_truncated": len(gaps) == 100
                and missing > sum(row["missing_slots_candidate"] for row in gaps),
                "irregular_intervals": irregular,
                "gaps": gaps,
                "coverage_guaranteed": False,
                "timestamps_hardware_validated": False,
            }


def _analyze_points(record, payload, anchor, newest_first, prior, barriers, journeys):
    """Rebuild only from explicit points. Reject ambiguous or destructive merges."""
    from .history import (
        CRANK_CURVE_START,
        EMPTY,
        END,
        HISTORY_HEADER,
        Record,
        reconstruct_trips,
    )
    from .protocol import decrypt_notification

    cap = record["capture"]
    if (
        cap.get("kind") != "history"
        or cap.get("history_start_offset")
        or cap.get("raw_offset_probe")
        or cap.get("outcome") != "end_marker_candidate"
        or cap.get("rejected_notification_bytes")
        or len(payload) > MAX_HISTORY_RECORDS * 8
        or any(marker in payload for marker in (END, EMPTY, CRANK_CURVE_START))
        or any(payload.startswith(b"\xd1\x55", i) for i in range(0, len(payload), 4))
    ):
        raise ValueError("Ambiguous candidate framing")
    result = replay(
        cap, history_payload=payload, first_timestamp=anchor, newest_first=newest_first
    )
    decoded = result["decoded"]
    if not decoded or not decoded.get("records"):
        raise ValueError("No complete point capture")
    rows = decoded["records"]
    # Legacy explicit payload fixtures count logical rows. Require that exact
    # convention here. Never use it to relax the ordinary calendar guard.
    header = next(
        (
            f
            for f in (decrypt_notification(bytes.fromhex(h)) for h in cap["frames_hex"])
            if f.startswith(HISTORY_HEADER)
        ),
        b"",
    )
    if (
        len(header) != 16
        or int.from_bytes(header[3:5], "big") != len(rows)
        or len(rows) > cap["requested_records"]
    ):
        raise ValueError("Point count mismatch")
    received = stamp(record["received_at"])
    for row in rows:
        if (
            row["kind"] not in ("measurement", "engine_start", "engine_stop")
            or row["voltage_v"] < 3
            or row["timestamp"] is None
            or row["timestamp"] > received
        ):
            raise ValueError("Unresolved point or time boundary")
    result = json.loads(json.dumps(result, default=datetime.isoformat))
    rows = result["decoded"]["records"]
    previous = (record.get("report") or {}).get("decoded") or {}
    if (
        previous.get("anchor_source") == "caller_supplied"
        and previous.get("records") != rows
    ):
        raise ValueError("Existing point attribution requires review")
    points = dict(prior)
    for row in rows:
        key = row["timestamp"]
        if key in points and points[key].get("raw_hex") != row["raw_hex"]:
            raise ValueError("Conflicting journey candidate timestamp")
        points.setdefault(key, row)
    if len(points) > MAX_HISTORY_RECORDS:
        raise ValueError("Journey archive capacity exceeded")
    ordered = []
    for key, row in sorted(points.items()):
        when = stamp(key)
        if when.isoformat() != key or row.get("timestamp") != key:
            raise ValueError("Legacy point timestamp requires review")
        if key + "/before" in barriers:
            ordered.append(Record(-1, "", "unresolved_discontinuity"))
        ordered.append(Record(**{**row, "timestamp": when}))
        if key + "/after" in barriers:
            ordered.append(Record(-1, "", "unresolved_discontinuity"))
    rebuilt = {}
    for trip in reconstruct_trips(tuple(ordered)):
        start, end = trip.start.isoformat(), trip.end.isoformat()
        key = start + "/" + end
        rebuilt[key] = journeys.get(
            key,
            {
                "start": start,
                "end": end,
                "duration_seconds": trip.duration_seconds,
                "source_capture": record["received_at"],
                "timestamps_hardware_validated": False,
            },
        )
    if not journeys.keys() <= rebuilt.keys():
        raise ValueError("Existing journey evidence requires review")
    return result, points, rebuilt
