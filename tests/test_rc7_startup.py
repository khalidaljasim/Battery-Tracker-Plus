"""Offline setup using synthetic notifications on a single connection."""
import unittest
from unittest.mock import patch

from test_rc7_sync import Link, ZERO, CRANK, protocol
from advanced_toolkit import startup


class SetupLink(Link):
    auth = ("d1550200",)
    respond = True
    reject = False

    def __init__(self):
        super().__init__(ZERO, CRANK)
        self.changes = []

    def emit(self, frame):
        self.callbacks[-1](None, protocol.encrypt_command(bytes.fromhex(frame)))

    async def write_gatt_char(self, char, data, *, response):
        plain = protocol.decrypt_notification(data)
        opcode = plain[:3].hex()
        if opcode not in ("d15509", "d15508"):
            await super().write_gatt_char(char, data, response=response)
            if opcode == "d15501":
                self.emit("d1550200")  # stale, before the clock
            return
        self.trace.append(opcode)
        self.changes.append(plain)
        if opcode == "d15509":
            for frame in self.auth:
                self.emit(frame)
        elif self.reject:
            return False
        elif self.respond or len(self.changes) == 2:
            self.emit("d15508ff")


class StartupTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.link = SetupLink()
        self.m = self.link.manager
        self.request = self.m.startup.request
        await self.save("lifepo4")
        for attr, value in (("RESPONSE_SECONDS", .03), ("SEGMENT_DELAY", .01)):
            replacement = patch.object(startup, attr, value)
            replacement.start()
            self.addCleanup(replacement.stop)

    async def save(self, profile):
        await self.m.save_named_profile(nominal_voltage=12, profile=profile, scene=1, commit=True)

    async def apply(self, mode="profile"):
        review = await self.request("a", "review", mode)
        return await self.request("a", "apply", mode, review["token"])

    async def test_clock_only_once(self):
        review = await self.request("a", "review", "clock")
        self.assertFalse(self.link.trace)
        with patch.object(startup, "time", wraps=startup.time) as clock:
            clock.time.return_value = 1700000000
            result = await self.request("a", "apply", "clock", review["token"])
        self.assertEqual(result["outcome"], "clock_sent_unverified")
        self.assertEqual(self.link.changes[0][:7].hex(), "d155096553f100")
        with self.assertRaises(ValueError):
            await self.request("a", "apply", "clock", review["token"])
        self.assertEqual(len(self.link.changes), 1)

    async def test_denied_missing_and_stale(self):
        for auth, reason in [((), "missing"), (("d1550201", "d1550200"), "denied")]:
            self.link.auth = auth
            result = await self.apply()
            self.assertEqual(result["outcome"], "authorization_" + reason)
        self.assertNotIn("d15508", self.link.trace)
        self.assertFalse(self.link.commands)

    async def test_identity_and_expiry(self):
        key = (await self.request("a", "review", "profile"))["token"]
        with self.assertRaises(ValueError):
            await self.request("b", "apply", "profile", key)
        with patch.object(startup, "time", wraps=startup.time) as clock:
            clock.monotonic.return_value = float("inf")
            with self.assertRaises(ValueError):
                await self.request("a", "apply", "profile", key)
        await self.save("lithium_custom_intelligent")
        with self.assertRaises(ValueError):
            await self.request("a", "apply", "profile", key)
        self.assertFalse(self.link.trace)

    async def test_profile_sync_same_link(self):
        for profile, count in [("lifepo4", 1), ("lithium_custom_intelligent", 2)]:
            self.link.trace.clear()
            await self.save(profile)
            result = await self.apply()
            self.assertEqual(result["outcome"], "profile_response_sync_finished", result)
            self.assertFalse(result["configuration_verified"])
            self.assertEqual(self.link.trace, ["open", "subscribe", "d15501", "d15509"] +
                             ["d15508"] * count + [10, "crank", "d15507", "unsubscribe", "close"])

    async def test_custom_early_response_does_not_release_history(self):
        await self.save("lithium_custom_intelligent")
        self.link.respond = False
        self.assertEqual((await self.apply())["outcome"], "profile_response_missing")
        self.assertFalse(self.link.commands)

    async def test_rejected_first_segment(self):
        await self.save("lithium_custom_intelligent")
        self.link.reject = True
        self.assertEqual((await self.apply())["outcome"], "setup_interrupted_state_unknown")
        self.assertEqual(self.link.trace.count("d15508"), 1)
        self.assertFalse(self.link.commands)
