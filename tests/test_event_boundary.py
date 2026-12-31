"""Offline RC7 regression for the RC7 review. No HA instance or radio."""

import asyncio
import sys
import unittest
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7"))
from advanced_toolkit import manager, protocol

HEADER = "d15503010384012c00000001fffffe38"
TAIL = "438efffefe"


class EventBoundary(unittest.IsolatedAsyncioTestCase):
    async def test_schedule_boundary(self):
        for alarm, opt_in, history, expected in (
            (True, True, "d155050000", True),
            (False, True, "d155050000", True),
            (True, False, "d155050000", False),
            (False, False, "d155050000", False),
            (True, True, "d15505000b", False),
        ):
            with self.subTest(alarm=alarm, opt_in=opt_in, history=history):
                radio = ScriptedRadio()
                unit = radio.unit()
                unit._history_task = asyncio.current_task()
                await unit.configure_notifications(
                    abnormal_enabled=alarm, scheduled_crank_enabled=opt_in
                )
                radio.history = history
                now = datetime.now(UTC)
                await unit._history_tick(now, now)
                self.assertEqual(radio.calls, [["d15505"]] + ([["d15503"]] if expected else []))
                self.assertEqual(len(unit.test_archive), int(expected))
                if history.endswith("0b"):
                    self.assertEqual(unit._scheduled_crank_result, "history_not_clean_skipped")

    async def test_options_do_not_start_reads_or_change_alerts(self):
        radio = ScriptedRadio()
        unit = radio.unit()
        await unit.configure_notifications(scheduled_crank_enabled=True)
        self.assertTrue(unit.notification_settings["scheduled_crank_enabled"])
        self.assertFalse(unit.notification_settings["abnormal_enabled"])
        self.assertFalse(unit.scheduled_crank_allowed())
        self.assertEqual(radio.calls, [])

    async def test_stale_callback_and_other_client_failure(self):
        first, second = ScriptedRadio(), ScriptedRadio()
        a, b = first.unit(), second.unit()
        # A callback that belongs to a closed request must stay disarmed.
        first.replies = [HEADER]
        partial = await a.run("cranking", enable=True, timeout=0.05)
        self.assertEqual(partial["capture"]["outcome"], "timeout")
        stale = first.notify
        first.replies = ["d15503ff"]
        first.before = lambda: stale(None, frame(TAIL))
        second.busy = True
        result, busy = await asyncio.gather(
            a.run("cranking", enable=True), b.run("cranking", enable=True)
        )
        self.assertEqual(result["capture"]["outcome"], "no_data_candidate")
        self.assertEqual(busy["capture"]["outcome"], "transport_error")
        self.assertFalse(a.test_archive or b.test_archive)
        second.busy = False
        await b.run("cranking", enable=True)
        self.assertEqual(len(b.test_archive), 1)
        self.assertFalse(a.test_archive)
        self.assertEqual(first.calls, [["d15503"], ["d15503"]])
        self.assertEqual(second.calls, [["d15503"], ["d15503"]])


def frame(body):
    return protocol.encrypt_command(bytes.fromhex(body))


class ScriptedRadio:
    def __init__(self):
        self.calls = []
        self.replies = [HEADER, TAIL]
        self.history = "d155050000"
        self.busy = False
        self.before = None

    def unit(self):
        unit = manager.AdvancedManager(asyncio.Lock(), self.connect, AsyncMock())
        unit.report_radio = Mock()
        return unit

    @asynccontextmanager
    async def connect(self):
        sent = []
        self.calls.append(sent)
        client = Mock(is_connected=True)
        client.services.get_characteristic.return_value.properties = ["write"]
        client.start_notify = AsyncMock()
        client.stop_notify = AsyncMock()

        async def write(char, data, **kwargs):
            cmd = protocol.decrypt_notification(data)[:3].hex()
            sent.append(cmd)
            if self.busy:
                raise OSError("simulated busy transport")
            self.notify = client.start_notify.call_args.args[1]
            if self.before:
                self.before()
            for reply in {"d15505": [self.history], "d15503": self.replies}[cmd]:
                await asyncio.sleep(0)
                self.notify(None, frame(reply))

        client.write_gatt_char = write
        yield client
