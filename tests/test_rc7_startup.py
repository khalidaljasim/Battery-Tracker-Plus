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
            self.emit("d1550200")  # unsolicited, clock alone must never authorize
        elif self.reject:
            return False
        elif self.respond or len(self.changes) == 2:
            self.emit("d15508ff")


class StartupTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.link = SetupLink()
        self.m = self.link.manager
        self.request = self.m.startup.request

        async def simulated_provider(link):
            self.assertIs(link.client, self.link)
            self.link.trace.append("authorization")
            for frame in self.link.auth:
                self.link.emit(frame)
            return True

        self.m.startup._provider = simulated_provider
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
            self.assertEqual(self.link.trace, ["open", "subscribe", "d15501", "d15509", "authorization"] +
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

    async def test_unavailable_provider_never_changes_clock_or_profile(self):
        self.m.startup._provider = None
        review = await self.request("a", "review", "profile")
        self.assertFalse(review["can_apply"])
        self.assertIsNone(review["token"])
        with self.assertRaises(ValueError):
            await self.request("a", "apply", "profile", "a" * 32)
        self.assertFalse(self.link.trace)

    async def test_provider_refusal_wins_over_zero_reply(self):
        async def refuse(link):
            self.link.emit("d1550200")
            return False
        self.m.startup._provider = refuse
        self.assertEqual((await self.apply())["outcome"], "authorization_denied")
        self.assertNotIn("d15508", self.link.trace)
        self.assertFalse(self.link.commands)

    async def test_observations_never_grant_permission(self):
        self.m.startup._provider = None
        await self.apply("clock")
        raw = "d15501020101" + "00" * 10
        self.m.last_candidate["version"] = {"report":{"decoded":{"version_response_raw_hex":raw}}}
        review = await self.request("a", "review", "profile")
        self.assertFalse(review["can_apply"])
        obs = review["observations"]
        self.assertEqual(obs["cached_version_byte_5"], "nonzero")
        self.assertEqual(obs["last_session"]["version_byte_5"], "zero")
        self.assertEqual(obs["last_session"]["authorization_status_seen"], "zero")
        self.assertNotIn(raw, str(obs))

    async def test_contradictory_status_stops_custom_continuation(self):
        await self.save("lithium_custom_intelligent")
        async def revoked(_):
            self.link.emit("d1550201")
        with patch.object(startup.asyncio, "sleep", revoked):
            self.assertEqual((await self.apply())["outcome"], "authorization_lost")
        self.assertEqual(self.link.trace.count("d15508"), 1)
        self.assertFalse(self.link.commands)
