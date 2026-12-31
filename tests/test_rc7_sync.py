"""RC7.2 scheduled sync at the notification boundary. No HA or radio."""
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

    def __init__(self, history, crank=("d15503ff",), fail=None):
        self.services = self
        self.history, self.crank, self.fail = history, crank, fail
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
        if raw.startswith(bytes.fromhex("d15505")):
            cmd = int.from_bytes(raw[6:9], "big")
            frames = self.history
        elif raw.startswith(bytes.fromhex("d15503")):
            cmd, frames = "crank", self.crank
            # Delayed callback from previous subscription must be inert.
            self.callbacks[0](None, protocol.encrypt_command(bytes.fromhex("d15503ff")))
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
    async def test_zero_and_positive_scheduled_traces(self):
        for history in (ZERO, POSITIVE):
            with self.subTest(history=history):
                link = Link(history)
                await link.cycle()
                self.assertEqual(link.trace, [
                    "open", "subscribe", 10, "unsubscribe", "subscribe",
                    "crank", "unsubscribe", "close",
                ])
                self.assertFalse(link.manager.test_archive)
                self.assertEqual(link.manager.history_schedule_status()["last_scheduled_crank"],
                                 "no_data_candidate")

    async def test_persistence_duplicate_and_timestamps(self):
        link = Link(POSITIVE, CRANK)
        await link.cycle(repeat=2)
        m = link.manager
        self.assertEqual(link.commands, [10, "crank"] * 2)
        self.assertEqual(len(m.test_archive), 1)
        self.assertEqual(m.latest["cranking"]["test_archive_outcome"], "duplicate")
        self.assertFalse(m.history_candidate)
        capture = m.latest["history"]["capture"]
        rows = sync.ordinary_timestamp_candidate(capture, REFERENCE)
        self.assertEqual([row.timestamp for row in rows], [REFERENCE, REFERENCE - timedelta(minutes=2)])
        self.assertEqual(m.storage.async_save.call_args.args[0]["test_archive"], m.test_archive)

    async def test_failed_or_over_limit_history_does_not_send_crank(self):
        for failure in ("subscribe", "write", "unsubscribe", "bound"):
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

    def test_planner_boundary_counts(self):
        for minutes, expected in [(None, 51840), (0, 10), (1, 10), (2, 11), (30, 25), (110000, 51840)]:
            latest = None if minutes is None else REFERENCE - timedelta(minutes=minutes)
            plan = sync.plan_history(NOW, latest, cap=51840)
            self.assertEqual(plan["requested_count"], expected)
            self.assertEqual(plan["aligned_reference_utc"], REFERENCE.isoformat())
            self.assertFalse(plan["automatic_execution"])
