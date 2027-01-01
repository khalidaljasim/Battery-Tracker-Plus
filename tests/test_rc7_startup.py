"""Offline setup using independent synthetic notification streams."""
import asyncio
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


class PairedStartupTests(unittest.IsolatedAsyncioTestCase):
    """Simulate the provider boundary. No network, radio or lock commands."""

    async def bike(self, flag):
        radio = SetupLink()
        radio.version_reply = f"d155010201{flag:02x}"
        await radio.manager.save_named_profile(
            nominal_voltage=12, profile="lifepo4", scene=1, commit=True
        )
        return radio

    async def apply(self, radio, provider):
        setup = radio.manager.startup
        setup._provider = provider
        review = await setup.request("owner", "review", "profile")
        return await setup.request("owner", "apply", "profile", review["token"])

    async def test_pending_decision_cannot_release_profile_or_block_other_bike(self):
        # Android can attempt an action before the online decision. Model an
        # early tracker reply independently of the later vendor outcome.
        for name, peer in (("Ducati", "Honda"), ("Honda", "Ducati")):
            with self.subTest(refused=name):
                # Exercise both flag values on each outcome. These flags are
                # test inputs, not observations of either bike.
                bikes = {"Ducati": await self.bike(0), "Honda": await self.bike(1)}
                waiting, other = bikes[name], bikes[peer]
                pending = asyncio.Event()
                release = asyncio.Event()

                async def decline(session):
                    self.assertIs(session.client, waiting)
                    waiting.emit("d1550200")
                    pending.set()
                    await release.wait()
                    return False

                async def approve(session):
                    self.assertIs(session.client, other)
                    other.emit("d1550200")
                    return True

                async with asyncio.timeout(3), asyncio.TaskGroup() as group:
                    refused = group.create_task(self.apply(waiting, decline))
                    await pending.wait()
                    result = await self.apply(other, approve)
                    self.assertEqual(result["outcome"], "profile_response_sync_finished")
                    self.assertEqual(result["live_return"], "measurement_received")
                    self.assertEqual(len(other.manager.test_archive), 1)
                    self.assertEqual(waiting.trace, ["open", "subscribe", "d15501", "d15509"])
                    release.set()

                self.assertEqual(refused.result()["outcome"], "authorization_denied")
                self.assertNotIn("d15508", waiting.trace)
                self.assertFalse(waiting.commands)
                self.assertFalse(waiting.manager.test_archive)
                for radio, flag in ((bikes["Ducati"], "zero"), (bikes["Honda"], "nonzero")):
                    self.assertEqual(radio.manager.startup.last_session["version_byte_5"], flag)
                    self.assertEqual(radio.trace[-2:], ["unsubscribe", "close"])
                    self.assertFalse(radio.manager.lock.locked())

    async def test_identical_crank_reply_with_and_without_setup(self):
        # Hold the synthetic tracker reply fixed. This tests HA classification,
        # never whether a real tracker would return the same data.
        for flag in (0, 1):
            for frames in (("d15503ff",), CRANK):
                with self.subTest(flag=flag, empty=frames != CRANK):
                    normal, reviewed = await self.bike(flag), await self.bike(flag)
                    normal.crank = reviewed.crank = frames

                    async def approve(session):
                        self.assertIs(session.client, reviewed)
                        reviewed.emit("d1550200")
                        return True

                    await normal.cycle()
                    result = await self.apply(reviewed, approve)
                    self.assertEqual(result["outcome"], "profile_response_sync_finished")
                    self.assertEqual(result["crank_outcome"],
                                     normal.manager.history_schedule_status()["last_scheduled_crank"])
                    if frames != CRANK:
                        self.assertEqual(result["crank_outcome"], "no_data_candidate")
                    for radio in (normal, reviewed):
                        self.assertEqual(len(radio.manager.test_archive), int(frames == CRANK))
                        self.assertEqual(radio.manager.last_live_return, "measurement_received")
                        self.assertEqual(radio.commands, [10, "crank"])
                    self.assertFalse(normal.changes)
                    self.assertEqual(reviewed.trace[3:5], ["d15509", "d15508"])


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
