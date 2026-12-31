"""Offline BLE boundary for the same controller used by the administrator action."""

import asyncio
import unittest
from unittest.mock import patch

from test_rc7_sync import CRANK, POSITIVE, ZERO, Link, protocol
from advanced_toolkit import charging, session

FINAL = "d155040301056705460003"


class Charger(Link):
    def __init__(self, reply=None):
        super().__init__(ZERO)
        self.reply = reply

    def deliver(self, frame):
        self.callbacks[-1](None, protocol.encrypt_command(bytes.fromhex(frame)))

    async def write_gatt_char(self, char, data, *, response):
        cmd = protocol.decrypt_notification(data)[:4].hex()
        if cmd.startswith("d15504"):
            self.commands.append(cmd)
            if cmd.endswith("03") and self.reply:
                asyncio.get_running_loop().call_later(0.003, self.deliver, self.reply)
            return
        await super().write_gatt_char(char, data, response=response)


class GuidedTests(unittest.IsolatedAsyncioTestCase):
    async def begin(self, link):
        ctrl = link.manager.charging
        self.addAsyncCleanup(ctrl.close)
        token = (await ctrl.request("local", "connect"))["token"]
        self.assertEqual(link.commands, [])
        return lambda action: ctrl.request("local", action, token)

    async def test_final_only_and_independent_other_tracker(self):
        with patch.object(charging, "STEP_SECONDS", 0), patch.object(charging, "FINAL_GRACE", 0.05):
            for frame, outcome in [(FINAL, "archived_candidate"), (None, "no_final"),
                                   ("d155040300", "invalid_response")]:
                link = Charger(frame)
                other = Link(ZERO, CRANK)
                send = await self.begin(link)
                await send("step_1")
                await other.cycle()
                self.assertEqual(len(other.manager.test_archive), 1)
                self.assertEqual(link.commands, ["d1550401"])
                await send("step_2")
                self.assertFalse(link.manager.test_archive)
                self.assertEqual((await send("step_3"))["state"], outcome)
                self.assertEqual(link.commands, ["d1550401", "d1550402", "d1550403"])
                self.assertFalse(link.manager.lock.locked())
                self.assertEqual(len(link.manager.test_archive), int(frame == FINAL))
                link.deliver(FINAL)
                self.assertEqual(len(link.manager.test_archive), int(frame == FINAL))
                self.assertEqual(link.trace.count("subscribe"), 1)
                self.assertEqual(link.trace[-2:], ["unsubscribe", "close"])

    async def test_disconnect_stop_idle_expiry_and_unload(self):
        for how in ("disconnect", "stop", "expire", "unload"):
            link = Charger()
            with patch.object(charging, "IDLE_SECONDS", 0.02 if how == "expire" else 120):
                send = await self.begin(link)
                if how == "disconnect":
                    link.is_connected = False
                    with self.assertRaises(RuntimeError):
                        await send("step_1")
                elif how == "stop":
                    await send("stop")
                elif how == "unload":
                    await link.manager.close()
                else:
                    await asyncio.wait_for(link.manager.charging.task, 1)
                self.assertFalse(link.manager.lock.locked())
                self.assertFalse(link.commands or link.manager.test_archive)
                self.assertEqual(link.trace[-1], "close")
                with self.assertRaises(RuntimeError):
                    await send("step_1")

    async def test_early_final_is_independent_of_missing_final(self):
        link = Charger()
        with patch.object(charging, "STEP_SECONDS", 0), patch.object(charging, "FINAL_GRACE", 0.01):
            send = await self.begin(link)
            link.deliver(FINAL)
            await send("step_1")
            await send("step_2")
            self.assertEqual((await send("step_3"))["state"], "no_final")
        self.assertEqual(len(link.manager.test_archive), 1)

    async def test_manual_rollover_and_live_interleaving(self):
        link = Link(POSITIVE, CRANK)
        link.followup = (POSITIVE[0], "d15507", POSITIVE[1])
        for _ in range(2):
            result = await link.manager.synchronize_crank()
            self.assertFalse(result.get("scheduled_crank"))
        self.assertEqual(link.commands, [10, 51840, "crank", 10, 10, "crank"])
        self.assertEqual(len(link.manager.test_archive), 1)
        self.assertEqual(link.trace.count("d15507"), 2)
        self.assertEqual(link.trace.count("subscribe"), 2)

    async def test_silent_read_ceiling_and_unsubscribe_failure(self):
        link = Link(ZERO)
        client = session.Session(link)
        client.active = True
        attempts = []
        async def silent(*args, **kwargs):
            attempts.append(True)
        wait = asyncio.wait_for
        with patch.object(link, "write_gatt_char", silent), patch.object(
            asyncio, "wait_for", lambda future, delay: wait(future, 0.001)
        ), self.assertRaises(TimeoutError):
            await client.send(bytes.fromhex("d15501"), wait=True)
        self.assertEqual(len(attempts), 4)
        link.fail = "unsubscribe"
        with self.assertRaises(OSError):
            await link.manager.synchronize_crank()
        self.assertFalse(link.manager.lock.locked())
        self.assertEqual(link.commands, [10, "crank"])
        self.assertEqual(link.trace[-1], "close")
