"""Offline setup using independent synthetic notification streams."""
import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from test_rc7_sync import Link, ZERO, CRANK, protocol
from advanced_toolkit import startup
from advanced_toolkit.authorization import VendorAuthorization


class SetupLink(Link):
    address = "test-entry"
    auth = ("d1550200",)
    respond = True
    reject = False

    def __init__(self):
        super().__init__(ZERO, CRANK)
        self.changes = []

    def bind(self, device, *, reconnect_profile_sha256=None):
        self.http = MagicMock()
        self.response = self.http.post.return_value.__aenter__.return_value
        self.response.status = 200
        self.response.json = AsyncMock(return_value={"code": 0})
        self.device = AsyncMock(side_effect=device)
        return self.manager.startup.bind_vendor(VendorAuthorization(
            self.address, self.http, "https://vendor.invalid/check", "test", self.device
        ), reconnect_profile_sha256=reconnect_profile_sha256)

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

    async def apply(self, radio, provider, decision=None):
        setup = radio.manager.startup
        radio.bind(provider)
        if decision:
            radio.response.json.side_effect = decision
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
                waiting.address, other.address = name, peer
                pending = asyncio.Event()
                release = asyncio.Event()

                async def decline():
                    waiting.emit("d1550200")
                    pending.set()
                    await release.wait()
                    return {"code": 1, "valid": "1"}

                async def approve(client, flag):
                    self.assertIs(client, other)
                    other.emit("d1550200")
                    return True

                async with asyncio.timeout(3), asyncio.TaskGroup() as group:
                    refused = group.create_task(self.apply(waiting, approve, decline))
                    await pending.wait()
                    result = await self.apply(other, approve)
                    self.assertEqual(result["outcome"], "profile_response_sync_finished")
                    self.assertEqual(result["live_return"], "measurement_received")
                    self.assertEqual(len(other.manager.test_archive), 1)
                    self.assertEqual(waiting.trace, ["open", "subscribe", "d15501", "d15509"])
                    release.set()

                self.assertEqual(refused.result()["outcome"], "authorization_denied")
                waiting.device.assert_not_awaited()
                self.assertEqual(waiting.http.post.call_args.kwargs["params"]["mac"], name)
                self.assertEqual(other.http.post.call_args.kwargs["params"]["mac"], peer)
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

                    async def approve(client, flag):
                        self.assertIs(client, reviewed)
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

        async def simulated_provider(client, flag):
            self.assertIs(client, self.link)
            self.link.trace.append("authorization")
            for frame in self.link.auth:
                self.link.emit(frame)
            return True

        self.remove = self.link.bind(simulated_provider)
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

    async def test_connected_check_not_enrollment_and_one_transport_retry(self):
        self.link.response.json.side_effect = [OSError(), {"code": 0, "valid": "0"}]
        result = await self.apply()
        self.assertEqual(result["vendor_check"], "approved")
        self.assertEqual(result["outcome"], "profile_response_sync_finished")
        self.assertEqual(self.link.http.post.call_count, 2)
        self.link.http.post.assert_called_with(
            "https://vendor.invalid/check", allow_redirects=False,
            params={"mac": self.link.address, "method": "checkMac", "typeCode": "test"},
        )
        self.link.device.assert_awaited_once_with(self.link, "zero")
        self.assertEqual(self.link.trace.count("d15509"), 1)

    async def test_invalid_responses_do_not_reach_device_adapter(self):
        for status, body in ((200, {}), (200, {"code": False}), (200, {"code": "0"}),
                             (302, {"code": 0}), (401, {"code": 0}), (500, {})):
            self.link.response.status = status
            self.link.response.json.return_value = body
            self.assertEqual((await self.apply())["outcome"], "authorization_unavailable")
        self.link.response.status = 200
        self.link.response.json.side_effect = OSError("private")
        self.link.http.post.reset_mock()
        result = await self.apply()
        self.assertEqual(result["outcome"], "authorization_unavailable")
        self.assertEqual(self.link.http.post.call_count, 2)
        self.assertNotIn("private", repr(result))
        self.link.device.assert_not_awaited()
        self.assertNotIn("d15508", self.link.trace)

    async def test_early_status_cannot_satisfy_post_decision_wait(self):
        async def decision():
            self.link.emit("d1550200")
            return {"code": 0}

        self.link.response.json.side_effect = decision
        self.link.auth = ()
        self.assertEqual((await self.apply())["outcome"], "authorization_missing")
        self.assertNotIn("d15508", self.link.trace)

    async def test_wrong_tracker_stops_before_clock_and_http(self):
        self.link.address = "other-entry"
        self.assertEqual((await self.apply())["outcome"], "authorization_unavailable")
        self.assertFalse(self.link.changes)
        self.link.http.post.assert_not_called()

    async def test_provider_removal_during_check(self):
        async def decision():
            self.remove()
            return {"code": 0}

        self.link.response.json.side_effect = decision
        self.assertEqual((await self.apply())["outcome"], "authorization_lost")
        self.link.device.assert_not_awaited()
        self.assertFalse(self.m.startup.observations()["provider_available"])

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
        self.remove()
        review = await self.request("a", "review", "profile")
        self.assertFalse(review["can_apply"])
        self.assertIsNone(review["token"])
        with self.assertRaises(ValueError):
            await self.request("a", "apply", "profile", "a" * 32)
        self.assertFalse(self.link.trace)

    async def test_provider_refusal_wins_over_zero_reply(self):
        async def refuse(client, flag):
            self.link.emit("d1550200")
            return False
        self.link.device.side_effect = refuse
        self.assertEqual((await self.apply())["outcome"], "authorization_denied")
        self.assertNotIn("d15508", self.link.trace)
        self.assertFalse(self.link.commands)

    async def test_observations_never_grant_permission(self):
        self.remove()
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


class ReconnectTests(unittest.IsolatedAsyncioTestCase):
    async def saved(self, name="Ducati", flag=0, *, reconnect=True, auth=("d1550200",)):
        bike = SetupLink()
        bike.address = name
        bike.version_reply = f"d155010201{flag:02x}"
        m = bike.manager
        await m.save_named_profile(nominal_voltage=12, profile="lifepo4", scene=1, commit=True)

        async def adapter(client, observed):
            self.assertIs(client, bike)
            self.assertEqual(observed, "nonzero" if flag else "zero")
            bike.trace.append("adapter")
            for frame in auth:
                bike.emit(frame)
            return True

        digest = m.app_profile_settings["confirmation_sha256"] if reconnect else None
        bike.remove = bike.bind(adapter, reconnect_profile_sha256=digest)
        return bike

    async def test_reconnect_every_cycle_for_both_version_flags(self):
        for name, flag in (("Ducati", 0), ("Honda", 1)):
            bike = await self.saved(name, flag)

            async def approve():
                bike.trace.append("check")
                return {"code": 0, "valid": "0"}

            bike.response.json.side_effect = approve
            await bike.cycle(repeat=2)
            self.assertEqual(bike.trace, [
                "open", "subscribe", "d15501", "d15509", "check", "adapter", "d15508",
                10, "crank", "d15507", "unsubscribe", "close",
            ] * 2)
            self.assertEqual(bike.http.post.call_count, 2)
            self.assertEqual(bike.device.await_count, 2)
            m = bike.manager
            self.assertEqual(m.recent_syncs[-1]["startup"], "profile_response")
            self.assertEqual(m.recent_syncs[-1]["vendor_check"], "approved")
            self.assertNotIn(name, repr(m.recent_syncs))
            self.assertFalse(m.configuration_attempt["configuration_verified"])

    async def test_manual_sync_retries_http_error_once_without_repeating_clock(self):
        bike = await self.saved()
        bike.response.status = 503

        async def enter():
            if bike.http.post.call_count == 2:
                bike.response.status = 200
            return bike.response

        bike.http.post.return_value.__aenter__.side_effect = enter
        await bike.manager.synchronize_crank()
        self.assertEqual(bike.http.post.call_count, 2)
        self.assertEqual(bike.trace.count("d15509"), 1)
        self.assertEqual(bike.trace.count("adapter"), 1)
        self.assertEqual(bike.commands, [10, "crank"])

    async def test_refusal_is_terminal_while_peer_completes(self):
        refused, peer = await self.saved(), await self.saved("Honda", 1)
        refused.response.json.return_value = {"code": 1, "valid": "1"}
        await asyncio.gather(refused.cycle(), peer.cycle())
        self.assertEqual(refused.http.post.call_count, 1)
        refused.device.assert_not_awaited()
        self.assertFalse(refused.commands)
        self.assertNotIn("d15508", refused.trace)
        m = refused.manager
        self.assertEqual(m.recent_syncs[-1]["startup"], "authorization_denied")
        self.assertEqual(m.scheduled_attempts[-1]["outcome"], "authorization_denied")
        self.assertIsNone(m.scheduled_attempts[-1]["requested_count"])
        self.assertEqual(peer.commands, [10, "crank"])

    async def test_no_implicit_device_changes_for_manual_only_provider(self):
        bike = await self.saved(reconnect=False)
        await bike.cycle()
        self.assertEqual(bike.commands, [10, "crank"])
        self.assertEqual(bike.manager.recent_syncs[-1]["startup"], "read_only")
        bike.http.post.assert_not_called()
        self.assertFalse(bike.changes)

    async def test_disconnect_or_revocation_prevents_retry(self):
        for revoke in (False, True):
            bike = await self.saved()

            async def offline():
                if revoke:
                    bike.remove()
                else:
                    bike.is_connected = False
                raise OSError("private")

            bike.response.json.side_effect = offline
            await bike.cycle()
            self.assertEqual(bike.http.post.call_count, 1)
            self.assertFalse(bike.commands)
            bike.device.assert_not_awaited()

    async def test_changed_profile_stops_before_clock_and_address_disclosure(self):
        bike = await self.saved()
        m = bike.manager
        await m.save_named_profile(nominal_voltage=12, profile="agm", scene=1, commit=True)
        await bike.cycle()
        self.assertEqual(m.recent_syncs[-1]["startup"], "profile_review_required")
        self.assertFalse(bike.changes)
        self.assertFalse(bike.commands)
        bike.http.post.assert_not_called()

    async def test_terminal_network_error_cannot_advance(self):
        bike = await self.saved()
        bike.response.json.side_effect = OSError("private")
        await bike.cycle()
        self.assertEqual(bike.http.post.call_count, 2)
        self.assertEqual(bike.manager.recent_syncs[-1]["vendor_check"], "unavailable")
        self.assertNotIn("private", repr(bike.manager.recent_syncs))
        self.assertFalse(bike.commands)
        bike.device.assert_not_awaited()

    async def test_missing_or_refused_device_reply_blocks_history(self):
        for responses, outcome in (((), "authorization_missing"),
                                   (("d1550201",), "authorization_denied")):
            bike = await self.saved(auth=responses)
            with patch.object(startup, "RESPONSE_SECONDS", .05):
                await bike.cycle()
            self.assertEqual(bike.manager.recent_syncs[-1]["startup"], outcome)
            self.assertNotIn("d15508", bike.trace)
            self.assertFalse(bike.commands)

    async def test_invalid_binding_and_removal_do_not_arm_next_cycle(self):
        bike = await self.saved()
        bike.remove()
        with self.assertRaises(ValueError):
            bike.bind(AsyncMock(), reconnect_profile_sha256="0" * 64)
        self.assertFalse(bike.manager.startup.observations()["reconnect_bound"])
        await bike.cycle()
        self.assertFalse(bike.changes)
        bike.http.post.assert_not_called()

    async def test_adapter_error_does_not_disclose_its_message(self):
        bike = await self.saved()
        bike.device.side_effect = OSError("private")
        await bike.cycle()
        self.assertNotIn("private", repr(bike.manager.recent_syncs))
        self.assertEqual(bike.manager.recent_syncs[-1]["startup"], "authorization_unavailable")
        self.assertFalse(bike.commands)

    async def test_saved_reconnect_device_reply_order_relative_to_server(self):
        """Move the same single status across the web decision, keeping all else fixed."""
        for flag in (0, 1):
            for early in (True, False):
                with self.subTest(version_flag=flag, before_server=early):
                    bike = await self.saved(flag=flag, auth=())
                    # Suppress SetupLink's unsolicited fixtures. Exactly one status
                    # arrives, during the HTTP wait or after adapter submission.
                    original = bike.emit
                    delivered = []

                    def deliver():
                        delivered.append("status")
                        bike.trace.append("status")
                        original("d1550200")

                    def emit(frame):
                        if not frame.startswith("d15502"):
                            original(frame)

                    async def server():
                        bike.trace.append("web_start")
                        if early:
                            deliver()
                            await asyncio.sleep(0)
                            self.assertNotIn("d15508", bike.trace)
                        bike.trace.append("web_approved")
                        return {"code": 0}

                    async def adapter(client, observed):
                        bike.trace.append("adapter")
                        if not early:
                            asyncio.get_running_loop().call_soon(deliver)
                        return True

                    bike.response.json.side_effect = server
                    bike.device.side_effect = adapter
                    with patch.object(bike, "emit", emit), patch.object(startup, "RESPONSE_SECONDS", .1):
                        await bike.cycle()
                    trace = bike.manager.recent_syncs[-1]
                    self.assertEqual(delivered, ["status"])
                    self.assertEqual(trace["vendor_check"], "approved")
                    self.assertEqual(trace["authorization_status_seen"], "zero")
                    self.assertEqual(bike.trace[4:8], ["web_start", "status", "web_approved", "adapter"]
                                     if early else ["web_start", "web_approved", "adapter", "status"])
                    self.assertEqual(trace["startup"], "authorization_missing" if early else "profile_response")
                    self.assertEqual(bike.commands, [] if early else [10, "crank"])
                    self.assertEqual(len(bike.manager.test_archive), 0 if early else 1)
                    self.assertEqual(bike.trace[-2:], ["unsubscribe", "close"])
