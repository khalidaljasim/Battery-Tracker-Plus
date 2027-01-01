"""RC7 scheduled sync at the notification boundary. No HA or radio."""
import asyncio
import sys
import unittest
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7"))
from advanced_toolkit import protocol, sync
from advanced_toolkit.manager import AdvancedManager

NOW = datetime(2026, 1, 2, 12, 0, 59, tzinfo=UTC)
REFERENCE = datetime(2026, 1, 2, 11, 59, tzinfo=UTC)
POSITIVE = ("d155050002", "4b03214050032650fffefe")
ZERO = ("d155050000",)
CRANK = ("d1550302044c012c6553f100fffffe38", "438efffefe")


class Link:
    properties = ("write",)
    is_connected = True
    version_reply = "d155010201"

    def __init__(self, history, crank=("d15503ff",), fail=None):
        self.services = self
        self.history, self.crank, self.fail = history, crank, fail
        self.followup = history
        self.trace = []
        self.commands = []
        self.callbacks = []
        self.started = asyncio.Event()
        self.manager = AdvancedManager(asyncio.Lock(), self.connect, AsyncMock())

    @asynccontextmanager
    async def connect(self):
        self.trace.append("open")
        try:
            yield self
        finally:
            self.trace.append("close")

    def get_characteristic(self, name):
        return self if name == "FFF3" else None

    async def start_notify(self, name, callback):
        assert name == "FFF4"
        self.trace.append("subscribe")
        if self.fail == "subscribe":
            raise OSError
        self.callbacks.append(callback)

    async def stop_notify(self, name):
        assert name == "FFF4"
        self.trace.append("unsubscribe")
        if self.fail == "unsubscribe":
            raise OSError

    async def write_gatt_char(self, char, data, *, response):
        assert char is self and response
        raw = protocol.decrypt_notification(data)
        if raw[:3].hex() in ("d15501", "d15507"):
            self.trace.append(raw[:3].hex())
            reply = self.version_reply if raw[2] == 1 else "d155070015005e053200000000000000"
            self.callbacks[-1](None, protocol.encrypt_command(bytes.fromhex(reply)))
            return
        if raw.startswith(bytes.fromhex("d15505")):
            cmd = int.from_bytes(raw[6:9], "big")
            frames = self.history if self.trace[-1] == "d15501" else self.followup
        elif raw.startswith(bytes.fromhex("d15503")):
            cmd, frames = "crank", self.crank
            if len(self.callbacks) > 1:
                self.callbacks[-2](None, protocol.encrypt_command(bytes.fromhex("d15503ff")))
        else:
            raise AssertionError(raw.hex())
        self.trace.append(cmd)
        self.commands.append(cmd)
        self.started.set()
        if self.fail == "hang":
            await asyncio.Event().wait()
        if self.fail == "write":
            raise OSError
        for frame in frames:
            self.callbacks[-1](None, protocol.encrypt_command(bytes.fromhex(frame)))

    async def cycle(self, repeat=1):
        m = self.manager

        async def ticks():
            for _ in range(repeat):
                await m._history_tick(NOW, NOW)

        with patch.object(m, "_history_loop", ticks):
            await m.start_history_schedule(enable=True, persist=True, rolling=True)
            await asyncio.wait_for(m._history_task, timeout=3)
        assert not m.lock.locked()


class SyncTests(unittest.IsolatedAsyncioTestCase):
    async def test_mixed_history_cursor_survives_reload_without_calendar_import(self):
        import json
        link = Link(POSITIVE)
        link.followup = ("d155050006", "4b0321404b0321440002000750032658", "4b0321424b132140fffefe")
        await link.cycle()
        self.assertEqual(link.commands, [10, 51840, "crank"])
        saved = json.loads(json.dumps(link.manager.storage.async_save.call_args.args[0]))
        other = Link(POSITIVE)
        other.manager.storage.async_load.return_value = saved
        await other.manager.load()
        item, = other.manager.pending_history.values()
        self.assertFalse(item["eligible"])
        self.assertIn("mixed_sync_reference_utc", item)
        self.assertNotIn("newest_candidate_utc", item)
        await other.cycle()
        self.assertEqual(other.commands, [10, 10, "crank"])
        self.assertFalse(other.manager.history_candidate)

    async def test_gap_and_truncated_event_do_not_advance_cursor(self):
        for tail in ("4b032141", "4b032144", "4b032146", "00000000"):
            link = Link(POSITIVE)
            link.followup = ("d155050002", "4b032140" + tail + "fffefe")
            await link.cycle(repeat=2)
            self.assertEqual(link.commands.count(51840), 2)
            self.assertFalse(any("mixed_sync_reference_utc" in row
                                 for row in link.manager.pending_history.values()))

    async def test_live_return_requires_fresh_telemetry(self):
        from advanced_toolkit.session import Session
        link = Link(ZERO)
        session = Session(link)
        session.active = True
        def feed(frame):
            session.notify(None, protocol.encrypt_command(bytes.fromhex(frame)))
        feed("d155070015005e0532")
        async def unrelated(*args, **kwargs):
            for frame in ("d15507", "d15507ff", "d15503ff", "d15507001500ff0532"):
                feed(frame)
        with patch.object(session, "send", unrelated), self.assertRaises(TimeoutError):
            await asyncio.wait_for(session.return_to_live(), 0.03)
        await link.cycle()
        self.assertEqual(link.manager.last_live_return, "measurement_received")
        with patch.object(Session, "return_to_live", side_effect=TimeoutError):
            result = await link.manager.synchronize_crank()
        self.assertEqual(result["live_return_error"], "TimeoutError")
        self.assertEqual(result["capture"]["outcome"], "no_data_candidate")
        self.assertEqual(link.commands.count("crank"), 2)

    async def test_zero_and_positive_scheduled_traces(self):
        for history in (ZERO, POSITIVE):
            with self.subTest(history=history):
                link = Link(history)
                await link.cycle()
                self.assertEqual(link.trace, [
                    "open", "subscribe", "d15501", 10,
                    *([51840] if history == POSITIVE else []),
                    "crank", "d15507", "unsubscribe", "close",
                ])
                self.assertFalse(link.manager.test_archive)
                self.assertEqual(link.manager.history_schedule_status()["last_scheduled_crank"],
                                 "no_data_candidate")

    async def test_passive_final_isolated_and_persisted(self):
        final = "d155040301056705460003"
        link = Link(("d1550401", "d1550402", final, final, *ZERO), CRANK)
        await link.cycle()
        self.assertEqual(link.commands, [10, "crank"])
        m = link.manager
        self.assertEqual(len(m.test_archive), 2)
        restored = Link(ZERO).manager
        restored.storage.async_load.return_value = m.storage.async_save.call_args.args[0]
        await restored.load()
        result = await restored.read_test_archive(kind="charging_stage_3")
        charge, = result["records"]
        self.assertEqual(charge["source"], "passive_notification")
        data = charge["decoded_summary"]
        self.assertEqual((data["no_load_v"], data["load_v"], data["ripple_mv"]), (13.83, 13.5, 3))
        self.assertIsNone(charge["device_timestamp_candidate_utc"])
        link.callbacks[0](None, protocol.encrypt_command(bytes.fromhex(final)))
        self.assertEqual(len(m.test_archive), 2)
        for stage in (1, 2, 3):
            with self.assertRaises(PermissionError):
                await m.run(f"charging_stage_{stage}", enable=True)
        self.assertEqual(link.commands, [10, "crank"])

    async def test_charge_after_history_terminator_does_not_block_crank(self):
        final = "d155040301056705460003"
        for stage in ("history", "followup", "crank"):
            with self.subTest(stage=stage):
                link = Link(POSITIVE, CRANK)
                setattr(link, stage, getattr(link, stage) + (final, final))
                await link.cycle()
                self.assertEqual(link.commands, [10, 51840, "crank"])
                self.assertEqual(len(link.manager.pending_history), 1)
                self.assertCountEqual(
                    [r["kind"] for r in link.manager.test_archive.values()],
                    ["charging_stage_3", "cranking"],
                )
                self.assertEqual(link.manager.latest["history"]["capture"]["invalid_frames"], 0)
                self.assertEqual(link.manager.history_schedule_status()["last_result"], "end_marker_candidate")

    async def test_reject_stage_noise_and_embedded_header(self):
        for frames in [
            ("d1550401", "d1550402", "d1550403ff", *ZERO),
            ("d155050001", "d155040301056705460003", "fffefe"),
        ]:
            link = Link(frames)
            await link.cycle()
            self.assertFalse(link.manager.test_archive)

    async def test_passive_archive_save_failure_rolls_back(self):
        m = Link(ZERO).manager
        m.storage.async_save.side_effect = OSError
        raw = protocol.encrypt_command(bytes.fromhex("d155040301056705460003"))
        with self.assertLogs("advanced_toolkit.manager", level="WARNING"):
            async with m.lock:
                await m.receive_charge_locked({raw: NOW.isoformat()})
        self.assertFalse(m.test_archive)
        self.assertEqual(m.last_passive_charge, "save_failed")

    async def test_interrupted_second_transfer_then_recovery(self):
        link = Link(POSITIVE)
        write = link.write_gatt_char

        async def interrupt(char, data, *, response):
            if link.commands == [10]:
                link.fail = "write"
            await write(char, data, response=response)

        with patch.object(link, "write_gatt_char", interrupt):
            await link.cycle()
        self.assertEqual(link.commands, [10, 51840])
        self.assertEqual(link.trace[-2:], ["unsubscribe", "close"])
        self.assertFalse(link.manager.pending_history)
        self.assertEqual(link.manager.history_schedule_status()["last_scheduled_crank"],
                         "history_not_clean_skipped")
        link.fail = None
        await link.cycle()
        self.assertEqual(link.commands, [10, 51840, 10, 51840, "crank"])

    async def test_second_transfer_gates_crank(self):
        for reply in (ZERO, ("d15505ca81",), ("d155050002", "50032140fffefe")):
            link = Link(POSITIVE)
            link.followup = reply
            await link.cycle()
            self.assertEqual(link.commands, [10, 51840] + (["crank"] if reply == ZERO else []))
            self.assertFalse(link.manager.pending_history)

    async def test_persistence_duplicate_and_timestamps(self):
        link = Link(POSITIVE, CRANK)
        await link.cycle(repeat=2)
        m = link.manager
        self.assertEqual(link.commands, [10, 51840, "crank", 10, 10, "crank"])
        self.assertEqual(len(m.test_archive), 1)
        self.assertEqual(m.latest["cranking"]["test_archive_outcome"], "duplicate")
        self.assertFalse(m.history_candidate)
        self.assertEqual(len(m.pending_history), 2)
        for item in m.pending_history.values():
            self.assertEqual(datetime.fromisoformat(item["newest_candidate_utc"]) -
                             datetime.fromisoformat(item["oldest_candidate_utc"]), timedelta(minutes=2))
        capture = m.latest["history"]["capture"]
        rows = sync.ordinary_timestamp_candidate(capture, REFERENCE)
        self.assertEqual([row.timestamp for row in rows], [REFERENCE, REFERENCE - timedelta(minutes=2)])
        self.assertEqual(m.storage.async_save.call_args.args[0]["test_archive"], m.test_archive)

    async def test_failed_or_over_limit_history_does_not_send_crank(self):
        for failure in ("subscribe", "write", "bound"):
            with self.subTest(failure=failure):
                link = Link(("d15505000b",) if failure == "bound" else POSITIVE, fail=failure)
                await link.cycle()
                self.assertEqual(link.commands, [] if failure == "subscribe" else [10])
                self.assertFalse(link.manager.pending_history)
                self.assertEqual(link.trace[-1], "close")
                self.assertFalse(link.manager.lock.locked())

    async def test_cancel_releases_same_bike_and_other_bike_progresses(self):
        blocked, other = Link(POSITIVE, fail="hang"), Link(ZERO, CRANK)
        job = asyncio.create_task(blocked.cycle())
        await asyncio.wait_for(blocked.started.wait(), 1)
        async def poll():
            async with blocked.manager.lock:
                return True
        waiter = asyncio.create_task(poll())
        await other.cycle()
        self.assertEqual(len(other.manager.test_archive), 1)
        self.assertFalse(waiter.done())
        await blocked.manager.stop_history_schedule()
        with self.assertRaises(asyncio.CancelledError):
            await job
        self.assertTrue(await asyncio.wait_for(waiter, 1))
        self.assertEqual(blocked.trace[-2:], ["unsubscribe", "close"])
        self.assertEqual(blocked.commands, [10])

    async def test_write_deadline_then_normal_recovery(self):
        link = Link(ZERO, CRANK, fail="hang")
        timeout = asyncio.timeout
        def accelerated(seconds):
            # Only scale the capture write deadline, never the outer test guard.
            return timeout(0.02 if seconds == 10 else seconds)

        with patch.object(asyncio, "timeout", accelerated):
            await link.cycle()
        self.assertEqual(link.commands, [10])
        self.assertEqual(link.manager.latest["history"]["capture"]["transport_error"], "TimeoutError")
        self.assertEqual(link.trace[-2:], ["unsubscribe", "close"])
        link.fail = None
        await link.cycle()
        self.assertEqual(link.commands, [10, 10, "crank"])
        self.assertEqual(len(link.manager.test_archive), 1)

    def test_mode_one_decisions(self):
        for count in (0, 2):
            for chart in (True, False):
                for trip in (True, False):
                    plan, route = sync.after_preflight(count, NOW, chart=chart, trip=trip)
                    self.assertEqual(bool(plan), bool(count))
                    self.assertEqual(route, "skip" if count and chart else "trip" if trip else "crank")
        self.assertEqual(sync.after_preflight(0, NOW, suppress=True, trip=True), (None, "skip"))
        self.assertEqual(sync.after_preflight(2, NOW, busy=True), (None, "busy"))
        for count in (-1, 11, None):
            with self.assertRaises(ValueError):
                sync.after_preflight(count, NOW)
        plan, _ = sync.after_preflight(1, NOW)
        self.assertEqual((plan["desired_count_candidate"], plan["requested_count"]), (51840, 51840))

    def test_planner_boundary_counts(self):
        for minutes, expected in [(None, 51840), (0, 10), (1, 10), (2, 11), (30, 25), (110000, 51840)]:
            latest = None if minutes is None else REFERENCE - timedelta(minutes=minutes)
            plan = sync.plan_history(NOW, latest, cap=51840)
            self.assertEqual(plan["requested_count"], expected)
            self.assertEqual(plan["aligned_reference_utc"], REFERENCE.isoformat())
            self.assertFalse(plan["automatic_execution"])
