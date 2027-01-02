"""Run with HA installed and repository on PYTHONPATH. No HA startup or radio."""

import asyncio
import unittest
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from custom_components import bm7
from custom_components.bm7 import advanced, config_flow, coordinator, sensor
from custom_components.bm7.advanced_toolkit import capture, metrics, protocol


class Store:
    def __init__(self, hass, version, key):
        self.data = hass.stores
        self.key = key

    async def async_save(self, value):
        self.data[self.key] = deepcopy(value)

    async def async_load(self):
        return deepcopy(self.data.get(self.key))

    async def async_remove(self):
        self.data.pop(self.key, None)


class Client:
    properties = ("write",)

    def __init__(self):
        self.services = self
        self.frames = []
        self.sent = []

    def get_characteristic(self, uuid):
        assert uuid == "FFF3"
        return self

    async def start_notify(self, uuid, callback):
        assert uuid == "FFF4"
        self.callback = callback

    async def write_gatt_char(self, char, data, *, response):
        self.sent.append(protocol.decrypt_notification(data))
        if self.sent[-1][:3].hex() in ("d15501", "d15507") and getattr(self, "handshake", False):
            reply = bytes.fromhex("d155070015005e0532") if self.sent[-1][2] == 7 else bytes.fromhex("d155010201")
            self.callback(None, protocol.encrypt_command(reply))
            return
        for frame in self.frames:
            self.callback(None, frame)

    async def stop_notify(self, uuid):
        assert uuid == "FFF4"


class Component(unittest.IsolatedAsyncioTestCase):
    async def test_beta13_store_failure_keeps_evidence(self):
        key = "bm7.advanced.b"
        original = {
            "app_device_settings": {"device_name": "Keep"},
            "history_candidate": {"bad": None},
        }
        self.hass.stores[key] = deepcopy(original)
        with self.assertRaises(advanced.ConfigEntryNotReady):
            await self.setup_entry("b")
        self.assertEqual(self.hass.stores[key], original)
        self.assertNotIn("b", self.hass.data["bm7"])
        self.assertFalse(self.client.sent)
        self.assertFalse(self.a.runtime_data.coordinator.advanced_manager._closed)

    async def test_beta13_preferences(self):
        original = deepcopy((self.a.data, self.a.options))
        other = await self.setup_entry("b")
        m = self.a.runtime_data.coordinator.advanced_manager
        m.app_device_settings = {"fuel_price": "1.23", "chart_days": 3}
        flow = config_flow.BM7OptionsFlow(self.a)
        flow.hass = self.hass
        self.assertIn("app_preferences", (await flow.async_step_init())["menu_options"])
        page = await flow.async_step_app_preferences()
        fields = page["data_schema"]({})
        self.assertEqual(len(fields), 11)
        self.assertEqual(fields["chart_days"], "3")
        fields.update(currency="EUR", gps_preference=True, device_name="Local")
        result = await flow.async_step_app_preferences(fields)
        self.assertEqual(result["errors"]["base"], "app_confirm_cost_basis")
        self.assertNotIn("currency", m.app_device_settings)
        fields["confirm_cost_basis"] = True
        self.assertEqual(
            (await flow.async_step_app_preferences(fields))["reason"], "app_local_saved"
        )
        reloaded = (
            await self.setup_entry("a")
        ).runtime_data.coordinator.advanced_manager
        status = reloaded.local_preferences()
        self.assertEqual(status["settings"]["currency"], "EUR")
        self.assertEqual(status["settings"]["device_name"], "Local")
        self.assertTrue(status["settings"]["gps_preference"])
        self.assertFalse(status["gps_collection_active"])
        self.assertFalse(
            other.runtime_data.coordinator.advanced_manager.app_device_settings
        )
        self.assertEqual(original, (self.a.data, self.a.options))
        with (
            patch.object(reloaded, "_save", side_effect=OSError),
            self.assertRaises(OSError),
        ):
            await reloaded.save_local_preferences(device_name="Failed", commit=True)
        self.assertEqual(reloaded.local_preferences(), status)
        self.assertFalse(self.client.sent)

    async def asyncSetUp(self):
        self.hass = MagicMock()
        self.hass.data = {}
        self.hass.stores = {}
        self.hass.config_entries.async_forward_entry_setups = AsyncMock()
        self.hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
        self.client = Client()

        @asynccontextmanager
        async def connect(_):
            yield self.client

        self.enterContext(patch.object(advanced, "connect", connect))
        self.enterContext(patch.object(bm7, "EntityComponent", MagicMock()))
        for module in [coordinator, advanced]:
            self.enterContext(patch.object(module, "Store", Store))
        self.enterContext(patch("homeassistant.helpers.storage.Store", Store))
        self.a = await self.setup_entry("a")

    async def setup_entry(self, key, **settings):
        entry = SimpleNamespace(
            entry_id=key,
            async_on_unload=MagicMock(),
            add_update_listener=MagicMock(),
            data={
                "device_address": key,
                **settings,
                "state_algorithm": "by_device",
                "temperature_unit": "°C",
                "voltage_offset": 0,
                "temperature_offset": 0,
                "update_interval": 900,
            },
            options={"unrelated": True},
        )
        self.assertTrue(await bm7.async_setup_entry(self.hass, entry))
        c = entry.runtime_data.coordinator
        self.assertIs(c.config_entry, entry)
        c.advanced_manager.settle_seconds = 0
        self.addAsyncCleanup(c.advanced_manager.close)
        return entry

    async def test_discovery(self):
        flow = config_flow.BM7ConfigFlow()
        flow.hass = self.hass
        self.hass.async_add_executor_job = AsyncMock(
            side_effect=lambda fn, *args: fn(*args)
        )
        adv = SimpleNamespace(
            name="Battery Tracker+", address="a", service_uuids=[], manufacturer_data={}
        )
        self.assertTrue(await flow._is_valid_device(adv))
        adv.name = "unrelated"
        self.assertFalse(await flow._is_valid_device(adv))
        adv.name = "BM300-AB"
        self.assertTrue(await flow._is_valid_device(adv))
        with (
            patch.object(flow, "_async_current_ids", return_value={"a"}),
            patch.object(
                config_flow, "async_discovered_service_info", return_value=[adv]
            ),
        ):
            flow.hass = self.hass
            self.assertEqual(await flow._get_devices(), {})

    async def test_discovery_identity_case(self):
        flow = config_flow.BM7ConfigFlow()
        flow.hass = self.hass
        self.hass.async_add_executor_job = AsyncMock(
            side_effect=lambda fn, *args: fn(*args)
        )
        first = SimpleNamespace(
            address="AA:BB:CC:DD:EE:01",
            name="BM300",
            manufacturer_data={},
            service_uuids=[],
            service_data={},
            rssi=-67,
            source="fixture",
            connectable=True,
        )
        second = SimpleNamespace(
            address="AA:BB:CC:DD:EE:02",
            name="BM300",
            manufacturer_data={},
            service_uuids=[],
            service_data={},
            rssi=-67,
            source="fixture",
            connectable=True,
        )
        with (
            patch.object(
                flow, "_async_current_ids", return_value={first.address.lower()}
            ),
            patch.object(
                config_flow,
                "async_discovered_service_info",
                return_value=[first, second],
            ),
        ):
            self.assertEqual(list(await flow._get_devices()), [second.address])
            result = await flow.async_step_bluetooth(first)
            self.assertEqual(result["reason"], "already_configured")

    async def test_basic_battery(self):
        import json

        from homeassistant.helpers.data_entry_flow import _BaseFlowManagerView

        flow = config_flow.BM7OptionsFlow(self.a)
        flow.hass = self.hass
        m = self.a.runtime_data.coordinator.advanced_manager
        original = deepcopy((self.a.data, self.a.options))
        self.assertEqual(
            (await flow.async_step_init())["menu_options"][0], "basic_battery"
        )
        page = await flow.async_step_basic_battery()
        view = _BaseFlowManagerView(MagicMock())
        json.dumps(view._prepare_result_json(page)["data_schema"], allow_nan=False)
        values = page["data_schema"](
            {"application": "12/1", "profile": "lifepo4", "device_name": "Road"}
        )
        result = await flow.async_step_basic_battery(values)
        self.assertEqual(result["reason"], "app_local_saved")
        page = await flow.async_step_basic_battery()
        self.assertEqual(page["data_schema"]({}), values)
        self.assertEqual((self.a.data, self.a.options), original)
        before = deepcopy((m.app_profile_settings, m.app_device_settings))
        with patch.object(m, "_save", side_effect=OSError):
            self.assertEqual(
                (
                    await flow.async_step_basic_battery(
                        dict(values, profile="agm", device_name="Other")
                    )
                )["reason"],
                "app_settings_changed",
            )
        self.assertEqual((m.app_profile_settings, m.app_device_settings), before)
        await m.save_local_preferences(device_name="Newer", commit=True)
        self.assertEqual(
            (await flow.async_step_basic_battery(values))["reason"],
            "app_settings_changed",
        )
        self.assertEqual(m.app_device_settings["device_name"], "Newer")
        self.assertFalse(self.client.sent)

    async def test_radio_isolation_and_deadline(self):
        from homeassistant.exceptions import HomeAssistantError

        c = self.a.runtime_data.coordinator
        peer = (await self.setup_entry("b")).runtime_data.coordinator
        client = object()
        with self.assertRaises(TimeoutError):
            async with c.operation_lock, c.radio_session("cranking", 0.05):
                c.link_changed("connected", client)
                c.link_lost(object())
                self.assertEqual(c.radio["ble_state"], "connected")
                self.assertEqual(peer.radio["ble_state"], "idle")
                c.link_lost(client)
                self.assertEqual(c.radio["ble_state"], "disconnected")
                with self.assertRaises(HomeAssistantError):
                    await self.action("read_tracker", kind="cranking", synchronize=False)
                await asyncio.sleep(1)
        self.assertFalse(c.operation_lock.locked())
        self.assertIsNone(c.radio["operation"])
        self.assertFalse(self.client.sent)
        for expected in [30, 60, 120, 240, 900]:
            c.poll_stats.record(False, 1)
            c.poll_delay()
            self.assertEqual(c.update_interval.total_seconds(), expected)
        c.poll_stats.record(True, 1)
        c.poll_delay()
        self.assertEqual(c.update_interval.total_seconds(), 900)
        self.assertEqual(peer.poll_stats.failed, 0)

    async def test_crank_waits_once_for_short_poll(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        cap = {"capture": {"outcome": "end_marker_candidate"}}
        with patch.object(m, "run", AsyncMock(return_value=cap)) as run:
            await m._scheduled_crank_after_history(cap)
            run.assert_not_awaited()
            with patch.object(m, "scheduled_crank_allowed", return_value=True):
                await m._scheduled_crank_after_history({"session_error": "missing"})
                run.assert_not_awaited()
                async with m.lock:
                    task = asyncio.create_task(m._scheduled_crank_after_history(cap))
                    await asyncio.sleep(0)
                    run.assert_not_awaited()
                await task
                run.assert_awaited_once_with(
                    "cranking", enable=True, scheduled_crank=True
                )

    async def test_options_roundtrip(self):
        original = deepcopy((self.a.data, self.a.options))
        c = self.a.runtime_data.coordinator
        before = sensor.BM7VoltageSensor(c).unique_id
        flow = config_flow.BM7OptionsFlow(self.a)
        flow.hass = self.hass
        menu = await flow.async_step_init()
        self.assertIn("monitoring", menu["menu_options"])
        self.assertIn("app_profile", menu["menu_options"])
        page = await flow.async_step_app_profile({"nominal_voltage": "12"})
        self.assertEqual(page["step_id"], "app_profile_choice")
        page = await flow.async_step_app_profile_choice(
            {"profile": "lithium_custom_voltage", "scene": "1"}
        )
        self.assertEqual(page["step_id"], "app_curve")
        curve = page["data_schema"]({})
        curve["soc_100"] = 13.75
        page = await flow.async_step_app_curve(curve)
        self.assertEqual(page["step_id"], "app_profile_review")
        result = await flow.async_step_app_profile_review({"save_local": True})
        self.assertEqual(result["reason"], "app_local_saved")
        self.assertEqual(original, (self.a.data, self.a.options))
        await bm7.async_unload_entry(self.hass, self.a)
        self.a = await self.setup_entry("a")
        loaded = self.a.runtime_data.coordinator
        self.assertEqual(sensor.BM7VoltageSensor(loaded).unique_id, before)
        self.assertEqual(
            loaded.advanced_manager.app_profile_settings["stored_curve_v"][0], 13.75
        )
        flow = config_flow.BM7OptionsFlow(self.a)
        flow.hass = self.hass
        page = await flow.async_step_basic_battery()
        values = page["data_schema"]({})
        attempt = await flow.async_step_basic_battery(dict(values, profile="agm"))
        self.assertEqual(attempt["errors"]["base"], "basic_invalid")
        self.assertEqual(
            loaded.advanced_manager.app_profile_settings["stored_curve_v"][0], 13.75
        )
        self.assertFalse(self.client.sent)

    async def test_monitoring_http_forms(self):
        import json

        import voluptuous as vol
        from homeassistant.helpers.data_entry_flow import _BaseFlowManagerView

        view = _BaseFlowManagerView(MagicMock())
        flow = config_flow.BM7OptionsFlow(self.a)
        flow.hass = self.hass
        monitoring = await flow.async_step_monitoring()
        for step in config_flow.ConfigPage:
            for options in (True, False):
                with self.subTest(step=step, options=options):
                    schema = await config_flow.build_schema(
                        self.hass, self.a.data, {"a": "Tracker"}, options, step
                    )
                    page = dict(monitoring, data_schema=schema)
                    fields = view._prepare_result_json(page)["data_schema"]
                    json.dumps(fields, allow_nan=False)
                    self.assertEqual(len(fields), len(schema.schema))
                    if step == config_flow.ConfigPage.CUSTOM_VOLTAGE:
                        for key in schema.schema:
                            for invalid in ("nan", "inf", "-inf"):
                                with self.assertRaises(vol.Invalid):
                                    schema({str(key): invalid})

    async def test_monitoring_upgrade(self):
        flow = config_flow.BM7OptionsFlow(self.a)
        flow.hass = self.hass
        page = await flow.async_step_monitoring()
        submitted = page["data_schema"](
            {"voltage_offset": 0.15, "temperature_offset": -2.0}
        )
        await flow.async_step_monitoring(submitted)
        result = await flow.async_step_custom_calculation(
            {"battery_type": "agm", "battery_voltage": "12V"}
        )
        self.assertTrue(result["data"]["unrelated"])
        self.assertEqual(result["data"]["device_address"], "a")
        self.assertEqual(result["data"]["voltage_offset"], 0.15)
        self.assertEqual(result["data"]["temperature_offset"], -2.0)

    async def test_calibration(self):
        schema = await config_flow.build_schema(
            self.hass, self.a.data, None, True, config_flow.ConfigPage.MAIN
        )
        import voluptuous as vol

        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(vol.Invalid):
                schema({"voltage_offset": bad})
        c = self.a.runtime_data.coordinator
        c.data = {"voltage_corrected": 0.0, "voltage_device": 0.5}
        self.assertEqual(sensor.BM7VoltageSensor(c).native_value, 0.0)

    async def test_legacy_profile_review(self):
        invalid = {"nominal_voltage": 9, "scene": 1, "stored_curve_v": [3, 2, 1]}
        key = "bm7.advanced.b"
        self.hass.stores[key] = {"app_profile_settings": invalid}
        m = (await self.setup_entry("b")).runtime_data.coordinator.advanced_manager
        self.assertIsNone(m.app_profile_settings)
        await m._save()
        self.assertEqual(self.hass.stores[key]["app_profile_legacy_review"], invalid)
        self.assertIsNone(self.hass.stores[key]["app_profile_settings"])

    async def acquire(self, manager, payload="4b03214050032650", extra=()):
        self.client.frames = [
            protocol.encrypt_command(bytes.fromhex("d155050002")),
            protocol.encrypt_command(bytes.fromhex(payload + "fffefe")),
            *extra,
        ]
        return await manager.run("history", enable=True, history_records=2, timeout=0.1)

    async def test_history_inbox_and_calendar(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        record = await self.acquire(m)
        key = record["pending_id"]
        self.assertEqual(
            m.history_progress, {"phase": "pending_review", "bytes_received": 32}
        )
        self.assertEqual(await m._import_scheduled_record(record), "anchor_required")
        self.assertFalse(m.history_candidate)
        await bm7.async_unload_entry(self.hass, self.a)
        m = (await self.setup_entry("a")).runtime_data.coordinator.advanced_manager
        self.assertIn(key, m.pending_history)
        anchor = datetime.fromisoformat("2025-03-09T07:01:00+00:00")
        kwargs = {
            "pending_id": key,
            "reference_source": "synthetic matched sample",
            "nominal_voltage": 12,
            "battery_type": 1,
            "profile_source": "fixture",
        }
        for bad in (anchor.replace(tzinfo=None), anchor.replace(year=2099)):
            with self.assertRaises(ValueError):
                await m.reconcile_history(bad, **kwargs)
        preview = await m.reconcile_history(anchor, **kwargs)
        self.assertTrue(preview["accepted"])
        self.assertFalse(m.history_candidate)
        with (
            patch.object(m.storage, "async_save", side_effect=OSError),
            self.assertRaises(OSError),
        ):
            await m.reconcile_history(anchor, commit=True, **kwargs)
        self.assertIn(key, m.pending_history)
        self.assertFalse(m.history_candidate)
        await m.reconcile_history(anchor, commit=True, **kwargs)
        self.assertFalse(m.pending_history)
        self.assertEqual(len(m.history_candidate), 2)
        day = await m.read_history_view(
            month="2025-03", day="2025-03-09", timezone_name="America/New_York"
        )
        flags = day["days"][8]
        self.assertEqual(flags["eligible_count"], 2)
        for name in (
            "low_voltage_candidate",
            "apk_battery_vol_status",
            "high_temperature_candidate",
        ):
            self.assertTrue(flags[name])
            self.assertIsNone(day["days"][0][name])
        self.assertEqual(
            [p["timestamp"][11:16] for p in day["points"]], ["07:01", "06:59"]
        )
        duplicate = await self.acquire(m)
        kwargs.update(pending_id=duplicate["pending_id"])
        result = await m.reconcile_history(anchor, commit=True, **kwargs)
        self.assertEqual(result["duplicates"], 2)
        conflict = await self.acquire(m, "4b13214050032650")
        kwargs.update(pending_id=conflict["pending_id"])
        result = await m.reconcile_history(anchor, commit=True, **kwargs)
        self.assertFalse(result["persisted"])
        self.assertIn(kwargs["pending_id"], m.pending_history)
        self.assertEqual(m.history_candidate[anchor.isoformat()]["voltage_v"], 12.0)

    async def test_mixed_history_review(self):
        from homeassistant.exceptions import HomeAssistantError

        m = self.a.runtime_data.coordinator.advanced_manager
        other = (await self.setup_entry("b")).runtime_data.coordinator.advanced_manager
        # Stop at word 1, motion at 2, start at 4. One extension crosses no time slot.
        words = "4b0321404b03214400020007500326584b0321424b132140"
        self.client.frames = [
            protocol.encrypt_command(bytes.fromhex(frame))
            for frame in ["d155050006", words[:32], words[32:] + "fffefe"]
        ]
        received = await self.action("read_tracker", kind="history", records=6)
        key = received["pending_id"]
        saved = deepcopy(m.pending_history[key])
        self.assertFalse(saved["eligible"])
        self.assertFalse(m.history_candidate)
        await bm7.async_unload_entry(self.hass, self.a)
        self.a = await self.setup_entry("a")
        m = self.a.runtime_data.coordinator.advanced_manager
        (item,) = (await self.action("pending_history"))["pending"]
        self.assertTrue(item["can_anchor"])
        self.assertTrue(item["samples_only"])
        self.assertEqual(item["recoverable_samples"], 3)
        self.assertEqual(item["anchor_word_index"], 0)
        self.assertEqual(item["advertised_count"], 6)
        self.assertEqual(item["pending_id"], key)
        opts = {
            "pending_id": key,
            "anchor": "2025-01-01T00:05:00+00:00",
            "reference_source": "fixture",
        }
        with self.assertRaises(HomeAssistantError):
            await self.action("review_history", action="import", **opts)
        with self.assertRaises(ValueError):
            await other.reconcile_history(
                datetime.fromisoformat(opts["anchor"]),
                pending_id=key,
                reference_source="fixture",
                samples_only=True,
            )
        preview = await self.action("review_history", action="preview", **opts)
        self.assertEqual(preview["inserted"], 3)
        self.assertEqual(preview["event_records_held"], 2)
        self.assertFalse(preview["persisted"])
        self.assertFalse(m.history_candidate)
        with (
            patch.object(m.storage, "async_save", side_effect=OSError),
            self.assertRaises(OSError),
        ):
            await m.reconcile_history(
                datetime.fromisoformat(opts["anchor"]),
                pending_id=key,
                reference_source="fixture",
                samples_only=True,
                commit=True,
            )
        self.assertEqual(m.pending_history, {key: saved})
        self.assertFalse(m.history_candidate)
        result = await self.action("review_history", action="import_samples", **opts)
        self.assertTrue(result["persisted"])
        self.assertFalse(result["timestamps_hardware_validated"])
        self.assertEqual(
            sorted(m.history_candidate),
            [
                "2024-12-31T23:57:00+00:00",
                "2025-01-01T00:01:00+00:00",
                "2025-01-01T00:05:00+00:00",
            ],
        )
        self.assertEqual([r["index"] for r in m.history_candidate.values()], [0, 3, 5])
        self.assertFalse(m.journey_candidate)
        self.assertFalse(other.history_candidate)
        held = result["retained_pending_id"]
        self.assertNotIn(key, m.pending_history)
        self.assertEqual(m.pending_history[held]["capture"], saved["capture"])
        await bm7.async_unload_entry(self.hass, self.a)
        self.a = await self.setup_entry("a")
        m = self.a.runtime_data.coordinator.advanced_manager
        (item,) = (await self.action("pending_history"))["pending"]
        view = await self.action("history_calendar", month="2025-01", day="2025-01-01")
        self.assertEqual(view["days"][0]["eligible_count"], 2)
        self.assertEqual([point["value"] for point in view["points"]], [12.0, 12.8])
        self.assertTrue(all(point["mixed_capture"] for point in view["points"]))
        self.assertEqual(item["pending_id"], held)
        self.assertTrue(item["samples_imported"])
        self.assertFalse(item["can_anchor"])
        with self.assertRaises(HomeAssistantError):
            await self.action(
                "review_history",
                action="import_samples",
                **{**opts, "pending_id": held},
            )
        await self.action("review_history", action="discard", pending_id=held)
        self.assertFalse(m.pending_history)
        self.assertEqual(len(m.history_candidate), 3)
        self.assertEqual(len(self.client.sent), 1)

    async def test_mixed_history_timing_and_errors(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        record = await self.acquire(m, "4b0321424b032140")
        anchor = datetime.fromisoformat(record["received_at"])
        opts = {
            "pending_id": record["pending_id"],
            "reference_source": "fixture",
            "commit": True,
            "samples_only": True,
        }
        with self.assertRaisesRegex(ValueError, "newer events"):
            await m.reconcile_history(anchor, **opts)
        for field in ("session_error", "decode_error"):
            rejected = {**record, field: "fixture error"}
            m._retain_history(rejected)
            opts["pending_id"] = rejected["pending_id"]
            with self.assertRaises(ValueError):
                await m.reconcile_history(
                    datetime.fromisoformat("2024-01-01T00:00:00+00:00"), **opts
                )
        self.assertEqual(
            [
                item["can_anchor"]
                for item in (await self.action("pending_history"))["pending"]
            ],
            [True, False, False],
        )
        self.assertFalse(m.history_candidate)

    async def test_pending_bounds(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        for _ in range(8):
            record = await self.acquire(m, extra=[bytes(16)])
            self.assertFalse(m.pending_history[record["pending_id"]]["eligible"])
        with self.assertRaises(RuntimeError):
            await self.acquire(m)
        self.assertEqual(len(self.client.sent), 8)
        await m.discard_history_capture(record["pending_id"])
        self.assertEqual(len(m.pending_history), 7)
        self.assertFalse(m.history_candidate)

    async def action(self, service, admin=True, **options):
        from homeassistant.config_entries import ConfigEntryState

        from custom_components.bm7 import actions

        self.hass.auth.async_get_user = AsyncMock(
            return_value=SimpleNamespace(is_admin=admin)
        )
        self.hass.config.time_zone = "UTC"
        self.a.domain = "bm7"
        self.a.state = ConfigEntryState.LOADED
        self.hass.config_entries.async_get_entry.return_value = self.a
        self.hass.services.async_register.reset_mock()
        actions.register_actions(self.hass)
        registration = next(
            call
            for call in self.hass.services.async_register.call_args_list
            if call.args[1] == service
        )
        data = registration.kwargs["schema"]({"entry_id": "a", **options})
        return await registration.args[2](
            SimpleNamespace(
                data=data, service=service, context=SimpleNamespace(user_id="local")
            )
        )

    async def test_authorization_review_has_no_device_effect(self):
        from homeassistant.exceptions import HomeAssistantError

        manager = self.a.runtime_data.coordinator.advanced_manager
        await manager.save_named_profile(nominal_voltage=12, profile="lifepo4", scene=1, commit=True)
        review = await self.action("tracker_setup", action="review", mode="profile")
        self.assertFalse(review["can_apply"])
        self.assertIsNone(review["token"])
        with self.assertRaises(HomeAssistantError):
            await self.action("tracker_setup", action="apply", mode="profile", token="a" * 32)
        self.assertFalse(self.client.sent)
        self.assertIsNone(manager.configuration_attempt)

    async def test_vendor_binding_is_local_to_one_entry(self):
        other = await self.setup_entry("b")
        startup = other.runtime_data.coordinator.advanced_manager.startup
        manager = self.a.runtime_data.coordinator.advanced_manager
        await manager.save_named_profile(nominal_voltage=12, profile="lifepo4", scene=1, commit=True)
        self.client.handshake = True
        self.client.address = self.a.runtime_data.coordinator.device_address
        session, adapter = MagicMock(), AsyncMock()
        response = session.post.return_value.__aenter__.return_value
        response.status = 200
        response.json = AsyncMock(return_value={"code": 1, "valid": "1"})
        remove = advanced.register_vendor_client(
            self.a, session=session, endpoint="https://vendor.invalid/check",
            type_code="test", authorize_device=adapter,
        )
        self.assertFalse(startup.observations()["provider_available"])
        review = await self.action("tracker_setup", action="review", mode="profile")
        self.assertTrue(review["can_apply"])
        session.post.assert_not_called()
        self.assertFalse(self.client.sent)
        result = await self.action("tracker_setup", action="apply", mode="profile", token=review["token"])
        self.assertEqual(result["outcome"], "authorization_denied")
        self.assertEqual(result["vendor_check"], "denied")
        adapter.assert_not_awaited()
        self.assertEqual([v[:3].hex() for v in self.client.sent], ["d15501", "d15509"])
        self.assertNotIn("vendor.invalid", repr(self.hass.stores))
        remove()
        self.assertFalse(manager.startup.observations()["provider_available"])

    async def test_setup_admin_review_once(self):
        from homeassistant.exceptions import HomeAssistantError

        self.client.handshake = True
        with self.assertRaises(HomeAssistantError):
            await self.action("tracker_setup", admin=False, action="review", mode="clock")
        review = await self.action("tracker_setup", action="review", mode="clock")
        self.assertFalse(self.client.sent)
        apply = dict(action="apply", mode="clock", token=review["token"])
        result = await self.action("tracker_setup", **apply)
        self.assertEqual(result["outcome"], "clock_sent_unverified")
        with self.assertRaises(HomeAssistantError):
            await self.action("tracker_setup", **apply)
        self.assertEqual([v[:3].hex() for v in self.client.sent], ["d15501", "d15509"])

    async def test_guided_actions_require_individual_owner_taps(self):
        from homeassistant.exceptions import HomeAssistantError
        from custom_components.bm7.advanced_toolkit import charging

        m = self.a.runtime_data.coordinator.advanced_manager
        self.client.handshake = True
        with self.assertRaises(HomeAssistantError):
            await self.action("charging_test", admin=False, action="connect")
        self.assertFalse(self.client.sent)
        token = (await self.action("charging_test", action="connect"))["token"]
        self.assertTrue(m.lock.locked())
        for wrong in ({"action":"step_1", "token":"0" * 32},
                      {"action":"step_2", "token":token}, {"action":"connect"}):
            with self.assertRaises(HomeAssistantError):
                await self.action("charging_test", **wrong)
        with self.assertRaises(RuntimeError):
            await m.charging.request("other", "step_1", token)
        self.assertEqual(len(self.client.sent), 1)
        await self.action("charging_test", action="step_1", token=token)
        with self.assertRaises(HomeAssistantError):
            await self.action("charging_test", action="step_2", token=token)
        await self.action("charging_test", action="stop", token=token)
        self.assertFalse(m.lock.locked())
        self.assertFalse(m.test_archive)
        with patch.object(charging, "STEP_SECONDS", 0):
            fresh = (await self.action("charging_test", action="connect"))["token"]
            self.assertNotEqual(fresh, token)
            for n in (1, 2, 3):
                if n == 3:
                    self.client.frames = [protocol.encrypt_command(bytes.fromhex("d155040301056705460003"))] * 2
                result = await self.action("charging_test", action=f"step_{n}", token=fresh)
        self.assertEqual(result["state"], "archived_candidate")
        self.assertFalse(m.lock.locked())
        self.assertEqual([x[:4].hex() for x in self.client.sent[-3:]],
                         ["d1550401","d1550402","d1550403"])
        self.assertEqual(len(m.test_archive), 1)
        record, = (await self.action("test_history", kind="charging_stage_3"))["records"]
        self.assertEqual(record["decoded_summary"]["ripple_mv"], 3)
        self.assertEqual(record["source"], "guided_notification")
        self.assertFalse(result["hardware_validated"])

    async def test_reconnect_binding_uses_current_entry_and_existing_subscription(self):
        coordinator = self.a.runtime_data.coordinator
        m = coordinator.advanced_manager
        await m.save_named_profile(nominal_voltage=12, profile="lifepo4", scene=1, commit=True)
        self.client.handshake = True
        self.client.address = coordinator.device_address
        original = self.client.write_gatt_char
        crank = "d15503ff"

        async def respond(char, data, *, response):
            opcode = protocol.decrypt_notification(data)[2]
            payload = bytes.fromhex({8: "d15508ff", 5: "d155050000", 3: crank}.get(opcode, ""))
            self.client.frames = [
                protocol.encrypt_command(payload[i:i+16]) for i in range(0, len(payload), 16)
            ]
            await original(char, data, response=response)

        async def adapter(link, flag):
            self.assertIs(link, self.client)
            self.assertEqual(flag, "zero")
            link.callback(None, protocol.encrypt_command(bytes.fromhex("d1550200")))
            return True

        session = MagicMock()
        response = session.post.return_value.__aenter__.return_value
        response.status = 200
        response.json = AsyncMock(return_value={"code": 0})
        remove = advanced.register_vendor_client(
            self.a, session=session, endpoint="https://vendor.invalid/check",
            type_code="test", authorize_device=adapter,
            reconnect_profile_sha256=m.app_profile_settings["confirmation_sha256"],
        )
        from homeassistant.exceptions import HomeAssistantError

        with patch.object(self.client, "write_gatt_char", respond):
            result = await self.action("read_tracker", kind="cranking")
            self.assertEqual([x[2] for x in self.client.sent], [1, 9, 8, 5, 3, 7])
            self.assertEqual(result["outcome"], "no_data_candidate")
            self.assertEqual(m.recent_syncs[-1]["vendor_check"], "approved")
            self.assertFalse(m.test_archive)

            self.client.sent.clear()
            crank = "d1550302044c012c6553f100fffffe38438efffefe"
            result = await self.action("read_tracker", kind="cranking")
            self.assertEqual([x[2] for x in self.client.sent], [1, 9, 8, 5, 3, 7])
            self.assertEqual(result["outcome"], "end_marker_candidate")
            self.assertEqual(m.recent_syncs[-1]["live_return"], "measurement_received")
            self.assertEqual(len(m.test_archive), 1)

            self.client.sent.clear()
            response.json.return_value = {"code": 1, "valid": "1"}
            with self.assertRaisesRegex(HomeAssistantError, "authorization_denied"):
                await self.action("read_tracker", kind="cranking")
            self.assertEqual([x[2] for x in self.client.sent], [1, 9])
            self.assertEqual(m.recent_syncs[-1]["vendor_check"], "denied")
            self.assertEqual(session.post.call_count, 3)
            self.assertEqual(len(m.test_archive), 1)
        remove()
        self.assertFalse(m.startup.observations()["reconnect_bound"])
        self.assertNotIn("vendor.invalid", repr(self.hass.stores))

    async def test_manual_crank_sync_no_schedule(self):
        self.client.handshake = True
        original = self.client.write_gatt_char
        async def respond(char, data, *, response):
            command = protocol.decrypt_notification(data)
            reply = "d15503ff" if command[2] == 3 else "d155050000"
            self.client.frames = [protocol.encrypt_command(bytes.fromhex(reply))]
            await original(char, data, response=response)
        with patch.object(self.client, "write_gatt_char", respond):
            result = await self.action("read_tracker", kind="cranking")
        self.assertEqual([x[2] for x in self.client.sent], [1, 5, 3, 7])
        self.assertEqual(result["outcome"], "no_data_candidate")
        self.assertFalse(self.a.runtime_data.coordinator.advanced_manager.test_archive)

    async def test_restricted_actions(self):
        import voluptuous as vol
        from homeassistant.exceptions import HomeAssistantError

        with self.assertRaises(HomeAssistantError):
            await self.action("read_tracker", admin=False, kind="version")
        with self.assertRaises(vol.Invalid):
            await self.action("read_tracker", kind="charging_stage_1")
        self.assertFalse(self.client.sent)
        await self.action("history_schedule", enabled=True)
        status = await self.action("pending_history")
        self.assertTrue(status["schedule"]["running"])
        await self.action("history_schedule", enabled=False)
        self.assertFalse(self.client.sent)
        self.client.frames = [
            protocol.encrypt_command(bytes.fromhex("d155050001")),
            protocol.encrypt_command(bytes.fromhex("50032140fffefe")),
        ]
        receipt = await self.action("read_tracker", kind="history")
        item = (await self.action("pending_history"))["pending"][0]
        self.assertEqual(item["pending_id"], receipt["pending_id"])
        opts = {
            "pending_id": item["pending_id"],
            "anchor": "2025-01-01T00:01:00+00:00",
            "reference_source": "synthetic source",
        }
        preview = await self.action("review_history", action="preview", **opts)
        self.assertFalse(preview["persisted"])
        await self.action("review_history", action="import", **opts)
        view = await self.action("history_calendar", month="2025-01")
        self.assertEqual(view["days"][0]["eligible_count"], 1)
        self.assertIsNone(view["days"][0]["apk_battery_vol_status"])

    async def test_crank_interleaved_traffic(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        packet = bytes.fromhex("d15503020384012c6553f100fffffe38438efffefe")
        self.client.frames = [
            protocol.encrypt_command(x)
            for x in [
                packet[:16],
                bytes.fromhex("d155070015005e053200000000000000"),
                bytes.fromhex("d155050001"),
                packet[16:],
            ]
        ]
        result = await m.run("cranking", enable=True, timeout=0.1)
        self.assertEqual(len(result["capture"]["frames_hex"]), 4)
        self.assertEqual(result["report"]["decoded"]["curve_voltage_v"], [9, 9.1])
        self.assertEqual(result["test_archive_outcome"], "archived_candidate")
        self.assertEqual(len(self.client.sent), 1)
        self.assertFalse(self.a.runtime_data.coordinator.poll_stats.last_success)

    async def test_crank_filter_and_restored_attempt(self):
        from homeassistant.exceptions import HomeAssistantError

        c = self.a.runtime_data.coordinator
        m = c.advanced_manager
        listener = MagicMock()
        m.subscribe(listener)
        opts = dict(nominal_voltage=6, scene=1, profile="lead_acid")
        await m.save_named_profile(**opts)
        listener.assert_not_called()
        self.assertEqual(c.radio["crank_profile"], "unknown")
        await m.save_named_profile(**opts, commit=True)
        self.assertEqual(c.radio["crank_profile"], "ineligible")
        with self.assertRaisesRegex(HomeAssistantError, "profile"):
            await self.action("read_tracker", kind="cranking", synchronize=False)
        self.assertFalse(self.client.sent)
        await m.save_named_profile(nominal_voltage=12, scene=1, profile="agm", commit=True)
        self.client.frames = [protocol.encrypt_command(bytes.fromhex("d15503ff"))]
        with patch.object(m, "scheduled_crank_allowed", return_value=True):
            await m._scheduled_crank_after_history({"capture": {"outcome": "no_data_candidate"}})
        self.assertEqual(len(self.client.sent), 1)
        self.assertEqual(c.radio["crank_result"], "no_data_candidate")
        self.assertEqual(c.radio["crank_archive"], "not_positive_candidate")
        self.assertEqual(c.radio["crank_frames"], 1)
        self.assertTrue(c.radio["crank_header"])
        self.assertTrue(c.radio["crank_scheduled"])
        await bm7.async_unload_entry(self.hass, self.a)
        self.a = await self.setup_entry("a")
        restored = self.a.runtime_data.coordinator
        for key in c.radio:
            if key.startswith("crank_"):
                self.assertEqual(c.radio[key], restored.radio[key])
        schedule = (await self.action("pending_history"))["schedule"]
        self.assertEqual(schedule["latest_scheduled_attempt"]["crank_archive"], "not_positive_candidate")
        self.assertEqual((await self.action("test_history"))["total"], 0)
        self.assertEqual(len(self.client.sent), 1)

    async def test_crank_order_and_conflicts(self):
        c = self.a.runtime_data.coordinator
        entity = next(
            s for s in sensor.archive_sensors(c) if s.key == "cranking_voltage"
        )

        async def acquire(seconds, centivolts):
            body = (
                bytes.fromhex("d1550302")
                + centivolts.to_bytes(2, "big")
                + bytes.fromhex("012c")
                + seconds.to_bytes(4, "big")
                + bytes.fromhex("fffffe38438efffefe")
            )
            self.client.frames = [
                protocol.encrypt_command(body[i : i + 16])
                for i in range(0, len(body), 16)
            ]
            out = await self.action("read_tracker", kind="cranking", synchronize=False)
            self.assertEqual(out["archive"], "archived_candidate")

        await acquire(0, 911)
        self.assertEqual(entity.native_value, 9.11)
        self.assertEqual(
            entity.extra_state_attributes["selection_basis"], "received_at"
        )
        await acquire(1700000001, 912)
        await acquire(1700000000, 901)
        self.assertEqual(entity.native_value, 9.12)
        await acquire(0, 900)
        await acquire(0xFFFFFFFF, 860)
        self.assertEqual(entity.native_value, 9.12)
        self.assertEqual(
            entity.extra_state_attributes["selection_basis"], "device_time_candidate"
        )
        await acquire(1700000001, 899)
        self.assertTrue(entity.extra_state_attributes["conflicting_event_candidate"])
        self.assertIsNone(entity.native_value)
        self.assertEqual((await self.action("test_history"))["total"], 6)
        await bm7.async_unload_entry(self.hass, self.a)
        self.a = await self.setup_entry("a")
        c = self.a.runtime_data.coordinator
        entity = next(
            s for s in sensor.archive_sensors(c) if s.key == "cranking_voltage"
        )
        self.assertIsNone(entity.native_value)
        await acquire(1700000002, 931)
        self.assertEqual(entity.native_value, 9.31)
        self.assertFalse(entity.extra_state_attributes["conflicting_event_candidate"])

    async def test_charge_assessment_context_and_isolation(self):
        import voluptuous as vol
        from homeassistant.exceptions import HomeAssistantError

        c = self.a.runtime_data.coordinator
        m = c.advanced_manager
        when = "2025-02-03T15:30:00+00:00"
        raw = protocol.encrypt_command(bytes.fromhex("d1550403030528053c00c9"))
        options = {"encrypted_frame": raw.hex(), "received_at": when}
        result = await self.action("import_charge", **options)
        key = result["id"]
        before = deepcopy(m.test_archive)
        base = await self.action("test_history", record_id=key)
        self.assertIsNone(base["record"]["assessment"])
        with self.assertRaises(HomeAssistantError):
            await self.action("test_history", kind="cranking", record_id=key)
        profile = {
            "nominal_voltage": "12",
            "battery_type": "1",
            "profile_source": "Historic test sheet",
        }
        with self.assertRaises(HomeAssistantError):
            await self.action("test_history", **profile)
        with self.assertRaises(HomeAssistantError):
            await self.action("test_history", record_id=key, nominal_voltage=12)
        for invalid in (6, 12.5, True):
            with self.assertRaises(vol.Invalid):
                await self.action(
                    "test_history",
                    record_id=key,
                    **{**profile, "nominal_voltage": invalid},
                )
        out = await self.action("test_history", record_id=key, **profile)
        row = out["record"]
        self.assertIsNone(row["profile_context"])
        self.assertEqual(row["review_context"]["source"], profile["profile_source"])
        self.assertFalse(row["assessment"]["battery_health_certified"])
        self.assertEqual(row["status_label_candidate"], "voltage_low")
        self.assertEqual(row["assessment"]["charging"]["ripple_mv"], 201)
        self.assertIsNone(base["record"]["display"]["profile"])
        self.assertNotIn("load_v", base["record"]["display"]["gauges"])
        self.assertEqual(row["display"]["profile"]["source"], "comparison")
        self.assertEqual(row["display"]["gauges"]["no_load_v"]["limits_v"], [13.5, 14.7])
        self.assertEqual(row["display"]["gauges"]["ripple_mv"]["band"], "normal")
        self.assertEqual(row["assessment"]["charge_thresholds_v"], [13.5, 14.7, 16])
        self.assertEqual(m.test_archive, before)
        self.assertEqual((await self.action("test_history", record_id=key)), base)
        other = (await self.setup_entry("b")).runtime_data.coordinator.advanced_manager
        with self.assertRaises(ValueError):
            await other.read_test_archive(record_id=key)
        self.assertFalse(self.client.sent)

    async def test_charging_receipt_conflicts(self):
        from homeassistant.exceptions import HomeAssistantError

        sensors = {
            e.key: e for e in sensor.archive_sensors(self.a.runtime_data.coordinator)
        }

        async def add(status, when):
            raw = protocol.encrypt_command(
                bytes.fromhex("d1550403" + status + "0528053c000a")
            )
            return await self.action(
                "import_charge", encrypted_frame=raw.hex(), received_at=when
            )

        first = await add("01", "2025-01-01T00:00:00Z")
        second = await add("03", "2025-01-01T01:00:00+01:00")
        self.assertNotEqual(first["id"], second["id"])
        for key, entity in sensors.items():
            if key.startswith("charging_"):
                self.assertIsNone(entity.native_value)
                self.assertTrue(
                    entity.extra_state_attributes["conflicting_event_candidate"]
                )
        later = await add("02", "2025-01-01T00:01:00+00:00")
        self.assertEqual(sensors["charging_status"].native_value, "voltage_high")
        self.assertFalse(
            sensors["charging_status"].extra_state_attributes[
                "conflicting_event_candidate"
            ]
        )
        options = {
            "kind": "charging_stage_3",
            "start": "2025-01-01T00:00:00Z",
            "end": "2025-01-01T00:01:00Z",
            "limit": 1,
        }
        page = await self.action("test_history", **options)
        self.assertEqual(page["total"], 2)
        self.assertEqual(page["next_offset"], 1)
        more = await self.action(
            "test_history", offset=1, revision=page["revision"], **options
        )
        rows = page["records"] + more["records"]
        self.assertEqual({r["id"] for r in rows}, {first["id"], second["id"]})
        self.assertTrue(all(r["conflicting_event_candidate"] for r in rows))
        with self.assertRaises(HomeAssistantError):
            await self.action("test_history", record_id=later["id"], **options)
        with self.assertRaises(HomeAssistantError):
            await self.action(
                "test_history", start=options["end"], end=options["start"]
            )
        with self.assertRaises(HomeAssistantError):
            await self.action(
                "test_history",
                offset=1,
                revision=page["revision"],
                kind="charging_stage_3",
            )
        self.assertFalse(self.client.sent)

    async def test_archives(self):
        from homeassistant.exceptions import HomeAssistantError

        c = self.a.runtime_data.coordinator
        m = c.advanced_manager
        sensors = {x.key: x for x in sensor.archive_sensors(c)}
        await m.save_named_profile(
            nominal_voltage=12, profile="agm", scene=1, commit=True
        )
        crank = bytes.fromhex("d15503020384012c6553f100fffffe38438efffefe")
        self.client.frames = [
            protocol.encrypt_command(crank[i : i + 16])
            for i in range(0, len(crank), 16)
        ]
        for outcome in ("archived_candidate", "duplicate"):
            result = await self.action("read_tracker", kind="cranking", synchronize=False)
            self.assertEqual(result["archive"], outcome)
        self.client.frames = [protocol.encrypt_command(bytes.fromhex("d15503ff"))]
        await self.action("read_tracker", kind="cranking", synchronize=False)
        self.assertEqual(sensors["cranking_duration_raw"].native_value, 300)
        self.assertEqual(
            sensors["cranking_duration_raw"].native_unit_of_measurement, "ms"
        )
        self.assertEqual(
            sensors["charging_ripple_raw"].native_unit_of_measurement, "mV"
        )
        self.assertEqual(sensors["cranking_voltage"].native_value, 9)
        self.assertEqual(sensors["cranking_status"].native_value, "voltage_low")
        await m.save_named_profile(
            nominal_voltage=12, profile="lifepo4", scene=1, commit=True
        )
        record = (await self.action("test_history"))["records"][0]
        self.assertEqual(record["profile_context"]["settings"]["profile_id"], "agm")
        self.assertEqual(record["display"]["profile"]["battery_type"], 1)
        self.assertEqual(record["display"]["gauges"]["voltage_v"]["band"], "low")
        self.assertEqual(record["display"]["gauges"]["voltage_v"]["limits_v"], [9.6, 16])
        detail = await self.action("test_history", record_id=record["id"])
        self.assertIsNotNone(detail["record"]["assessment"]["cranking"])
        self.assertEqual(detail["record"]["decoded"]["curve_samples_raw"], [900, 910])
        self.assertTrue(c.radio["crank_attempt"])
        self.assertNotIn("capture", detail["record"])
        before = list(self.client.sent)
        when = "2025-02-03T15:30:00+00:00"
        with self.assertRaises(HomeAssistantError):
            await self.action(
                "import_charge", encrypted_frame=bytes(16).hex(), received_at=when
            )
        raw = protocol.encrypt_command(bytes.fromhex("d1550403010528053c000a"))
        for outcome in ("archived_candidate", "duplicate"):
            response = await self.action(
                "import_charge", encrypted_frame=raw.hex(), received_at=when
            )
            self.assertEqual(response["outcome"], outcome)
        self.assertEqual(self.client.sent, before)
        self.assertEqual(sensors["charging_no_load_voltage"].native_value, 13.2)
        self.assertEqual(sensors["charging_load_voltage"].native_value, 13.4)
        self.assertEqual(sensors["charging_ripple_raw"].native_value, 10)
        await bm7.async_unload_entry(self.hass, self.a)
        restored = (
            await self.setup_entry("a")
        ).runtime_data.coordinator.advanced_manager
        self.assertEqual(len(restored.test_archive), 2)
        self.assertIsNone(restored.test_archive[response["id"]]["profile_context"])

    async def test_alarm_delivery(self):
        c = self.a.runtime_data.coordinator
        self.a.title = "Tracker A"
        m = c.advanced_manager
        flow = config_flow.BM7OptionsFlow(self.a)
        flow.hass = self.hass
        page = await flow.async_step_app_alerts()
        data = page["data_schema"](
            {
                "persistent_alerts": True,
                "alarm_enabled": True,
                "daily_enabled": True,
                "abnormal_enabled": True,
            }
        )
        result = await flow.async_step_app_alerts(data)
        self.assertEqual(result["reason"], "app_local_saved")
        bus = self.hass.bus.async_fire
        reading = {"device_percentage": 0, "device_state": 1, "voltage_device": 12.1}
        with (
            patch.object(
                c, "_async_poll_locked", AsyncMock(return_value=reading)
            ) as poll,
            patch.object(advanced.persistent_notification, "async_create") as notice,
        ):
            await c._async_update_data()
            await c._async_update_data()
            self.assertEqual(bus.call_count, 1)
            self.assertEqual(bus.call_args.args[0], "bm7_soc_alarm")
            self.assertEqual(bus.call_args.args[1]["soc_percent"], 0)
            self.assertEqual(notice.call_count, 1)
            poll.side_effect = coordinator.UpdateFailed("no readings")
            with self.assertRaises(coordinator.UpdateFailed):
                await c._async_update_data()
            self.assertEqual(bus.call_count, 1)
            poll.side_effect = None
            reading.update(device_percentage=95, device_state=2)
            await c._async_update_data()
            self.assertEqual(bus.call_count, 2)
            self.assertEqual(bus.call_args.args[1]["status_candidate"], "charging")
            reading.update(device_percentage=0)
            await c._async_update_data()
            self.assertEqual(bus.call_count, 2)
            crank = bytes.fromhex("d15503020384012c6553f100fffffe38438efffefe")
            self.client.frames = [
                protocol.encrypt_command(crank[i : i + 16])
                for i in range(0, len(crank), 16)
            ]
            await self.action("read_tracker", kind="cranking", synchronize=False)
            await self.action("read_tracker", kind="cranking", synchronize=False)
            self.assertEqual(bus.call_count, 3)
            self.assertEqual(
                bus.call_args.args[1]["kind"], "abnormal_cranking_candidate"
            )
            self.assertEqual(notice.call_count, 3)
        other = (await self.setup_entry("b")).runtime_data.coordinator.advanced_manager
        self.assertFalse(other.alarm_settings["enabled"])
        self.assertFalse(other.alarm_sent)
        await bm7.async_unload_entry(self.hass, self.a)
        loaded = (await self.setup_entry("a")).runtime_data.coordinator.advanced_manager
        self.assertTrue(loaded.persistent_alerts)
        self.assertEqual(m.alarm_sent, loaded.alarm_sent)
        self.assertEqual(m.notification_state, loaded.notification_state)

    async def test_diagnostics_replays_captured_data_without_radio(self):
        from custom_components.bm7 import diagnostics
        from custom_components.bm7.advanced_toolkit.capture import Capture

        m = self.a.runtime_data.coordinator.advanced_manager
        for kind, reply in [("version", "d15501020101"), ("cranking", "d15503ff")]:
            cap = Capture(kind)
            cap.feed(protocol.encrypt_command(bytes.fromhex(reply)), 0)
            m.latest[kind] = {"capture": cap.export()}
        result = await diagnostics.async_get_config_entry_diagnostics(self.hass, self.a)
        replayed = result["retained_reply_replay"]
        self.assertEqual(replayed["latest_version"]["byte_5"], "nonzero")
        self.assertEqual(replayed["latest_crank"]["state"], "empty_header_ff")
        self.assertEqual(result["recent_syncs_since_load"], [])
        self.assertNotIn("frames_hex", str(result))
        self.assertFalse(self.client.sent)

    async def test_diagnostics(self):
        import json

        from custom_components.bm7 import diagnostics

        c = self.a.runtime_data.coordinator
        private = "private-fixture"
        self.a.data["api_key"] = private
        c.data = {"bluetooth_scanner": private}
        c.advanced_manager.latest = {"version": {"capture": {"frames_hex": [private]}}}
        device = SimpleNamespace(dict_repr={"name": private})
        result = await diagnostics.async_get_device_diagnostics(
            self.hass, self.a, device
        )
        self.assertIn("last_failure_stage", result["link_diagnostics"])
        self.assertNotIn(private, json.dumps(result))
        self.assertIn("polling", result)
        self.assertFalse(result["hardware_validated"])

    async def test_rearm_and_rollback(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        await m.configure_alarms(enabled=True)
        self.assertTrue(await m.observe_soc_locked(60, now_epoch=1000))
        self.assertFalse(await m.observe_soc_locked(90, now_epoch=1010))
        self.assertFalse(await m.observe_soc_locked(60, now_epoch=1300))
        with (
            patch.object(m.storage, "async_save", side_effect=OSError),
            self.assertRaises(OSError),
        ):
            await m.observe_soc_locked(60, now_epoch=1301)
        self.assertTrue(await m.observe_soc_locked(60, now_epoch=1301))

    def test_offline_motion_order(self):
        from custom_components.bm7.advanced_toolkit.history import decode_records

        for a, b in [(2, 7), (7, 2), (0, 65535), (4, 4)]:
            raw = (
                bytes.fromhex("4b032144") + a.to_bytes(2, "big") + b.to_bytes(2, "big")
            )
            (row,) = decode_records(raw, newest_first=True)
            self.assertEqual((row.rapid_acce, row.rapid_dece), (a, b))
            live = protocol.motion_fields(a, b)
            self.assertEqual(
                (live["rapid_acce"], live["rapid_dece"]), (max(a, b), min(a, b))
            )

    async def test_version_has_no_device_side_effects(self):
        for flag in (0, 1, 255):
            self.client.frames = [
                protocol.encrypt_command(bytes.fromhex("d155010201") + bytes([flag]))
            ]
            await self.action("read_tracker", kind="version")
        self.assertEqual(self.client.sent, [bytes.fromhex("d15501") + bytes(13)] * 3)
        self.assertIsNone(self.a.runtime_data.coordinator.poll_stats.last_success)

    async def test_unattributed_history_preserved(self):
        legacy = {
            "2025-01-01T00:01:00+00:00": {
                "kind": "measurement",
                "voltage_v": 13.1,
                "flags": 0,
                "reference_source": "scheduled_apk_request_time_even_minute_v2",
            }
        }
        self.hass.stores["bm7.advanced.b"] = {"history_candidate": legacy}
        m = (await self.setup_entry("b")).runtime_data.coordinator.advanced_manager
        result = await m.read_history_view(timezone_name="UTC", month="2025-01")
        self.assertEqual(result["unattributed_records_held"], 1)
        self.assertEqual(result["days"][0]["eligible_count"], 0)
        await m._save()
        self.assertEqual(
            self.hass.stores["bm7.advanced.b"]["history_candidate"], legacy
        )

    async def test_history_control_is_never_a_measurement(self):
        manager = self.a.runtime_data.coordinator.advanced_manager
        for prefix in ("d15506", "d15507", "d15505"):
            self.client.frames = [
                protocol.encrypt_command(bytes.fromhex("d155050001")),
                protocol.encrypt_command(bytes.fromhex(prefix + "00fffefe")),
            ]
            record = await manager.run(
                "history", enable=True, history_records=1, timeout=0.1
            )
            pending = manager.pending_history[record["pending_id"]]
            self.assertFalse(pending["eligible"], prefix)
            self.assertEqual(
                pending["capture"]["frames_hex"], [f.hex() for f in self.client.frames]
            )
        self.assertEqual(len(self.client.sent), 3)
        self.assertFalse(manager.history_candidate)

    async def test_sync_setup_and_stop_survive_restart(self):
        first = await self.setup_entry("b", initial_sync=True)
        m = first.runtime_data.coordinator.advanced_manager
        self.assertTrue(m.history_schedule_status()["crank_ready"])
        self.assertTrue(m.rolling_sync)
        self.assertFalse(self.a.runtime_data.coordinator.advanced_manager.rolling_sync)
        await m.configure_notifications(scheduled_crank_enabled=False)
        await m.close()
        second = await self.setup_entry("b", initial_sync=True)
        m = second.runtime_data.coordinator.advanced_manager
        self.assertTrue(m.rolling_sync)
        self.assertFalse(m.history_schedule_status()["crank_enabled"])
        await m.stop_history_schedule()
        await m.close()
        third = await self.setup_entry("b", initial_sync=True)
        self.assertFalse(third.runtime_data.coordinator.advanced_manager.history_schedule_status()["running"])
        self.assertFalse(self.client.sent)

    async def test_sync_rolls_only_automatic_captures(self):
        self.client.handshake = True
        m = self.a.runtime_data.coordinator.advanced_manager
        for _ in range(8):
            await self.acquire(m)
        manual = deepcopy(m.pending_history)
        now = datetime.fromisoformat("2025-01-01T00:00:00+00:00")
        original = self.client.write_gatt_char
        sessions = []
        @asynccontextmanager
        async def connect():
            sessions.append(len(self.client.sent))
            self.assertTrue(m.lock.locked())
            yield self.client

        async def respond(char, data, *, response):
            if protocol.decrypt_notification(data).startswith(bytes.fromhex("d15503")):
                self.client.frames = [protocol.encrypt_command(bytes.fromhex("d15503ff"))]
            await original(char, data, response=response)
        async def ticks():
            for _ in range(4):
                self.client.frames = [
                    protocol.encrypt_command(bytes.fromhex("d155050001")),
                    protocol.encrypt_command(bytes.fromhex("50032140fffefe")),
                ]
                await m._history_tick(now, now)
        with patch.object(m, "connect", connect), patch.object(m, "_history_loop", ticks), patch.object(
            self.client, "write_gatt_char", respond
        ), patch("custom_components.bm7.advanced_toolkit.manager.MAX_ROLLING", 2):
            status = await self.action("history_schedule", enabled=True, automatic_sync=True)
            self.assertTrue(status["crank_ready"])
            self.assertFalse(status["crank_alerts_enabled"])
            await asyncio.wait_for(m._history_task, 5)
            self.assertEqual(len(self.client.sent), 28)
            self.assertEqual(sessions, [8, 13, 18, 23])
            self.assertEqual(m.history_schedule_status()["rolling_count"], 2)
            self.assertEqual(m.latest["cranking"]["capture"]["outcome"], "no_data_candidate")
            self.assertFalse(m.history_candidate)
            self.assertEqual({k: m.pending_history[k] for k in manual}, manual)
            await m.close()
            restored = (await self.setup_entry("a")).runtime_data.coordinator.advanced_manager
            self.assertEqual(restored.pending_history, m.pending_history)
            self.assertTrue(restored.history_schedule_status()["crank_ready"])

    async def test_sync_empty_history_positive_crank_then_lost_link(self):
        self.client.handshake = True
        m = self.a.runtime_data.coordinator.advanced_manager
        now = datetime.fromisoformat("2025-01-01T00:00:00+00:00")
        original = self.client.write_gatt_char
        body = bytes.fromhex("d1550302044c012c6553f100fffffe38438efffefe")

        async def respond(char, data, *, response):
            command = protocol.decrypt_notification(data)
            payload = body if command.startswith(bytes.fromhex("d15503")) else bytes.fromhex("d155050000")
            self.client.frames = [
                protocol.encrypt_command(payload[i:i+16]) for i in range(0, len(payload), 16)
            ]
            await original(char, data, response=response)

        async def ticks():
            await m._history_tick(now, now)
            self.assertEqual(len(m.test_archive), 1)
            self.client.is_connected = False
            await m._history_tick(now, now)

        with patch.object(m, "_history_loop", ticks), patch.object(self.client, "write_gatt_char", respond):
            await self.action("history_schedule", enabled=True, automatic_sync=True)
            await asyncio.wait_for(m._history_task, 5)
        self.assertEqual(len(self.client.sent), 4)
        self.assertEqual(m.history_schedule_status()["last_scheduled_crank"], "link_lost")
        self.assertEqual(len(m.test_archive), 1)
        self.assertFalse(m.pending_history)

    async def test_sync_failed_start_is_atomic(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        with patch.object(m, "_save", side_effect=OSError):
            with self.assertRaises(OSError):
                await m.start_history_schedule(enable=True, persist=True, rolling=True)
        status = m.history_schedule_status()
        self.assertFalse(status["crank_enabled"] or status["rolling"] or status["running"])

    async def test_history_progress_and_capacity(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        states = []
        m.subscribe(lambda: states.append(dict(m.history_progress)))
        for _ in range(8):
            await self.acquire(m)
        self.assertIn(99, [row.get("percent_candidate") for row in states])
        self.assertNotIn(100, [row.get("percent_candidate") for row in states])
        self.assertFalse(m.history_candidate)
        now = datetime.fromisoformat("2025-01-01T00:00:00+00:00")
        await m._history_tick(now, now)
        self.assertEqual(m.history_schedule_status()["last_result"], "inbox_full")
        self.assertEqual(len(self.client.sent), 8)

    async def test_platform_and_action_descriptions(self):
        from pathlib import Path

        from homeassistant.helpers.selector import selector
        from homeassistant.util.yaml import load_yaml_dict

        from custom_components.bm7 import actions

        await bm7.async_setup(self.hass, {})
        docs = load_yaml_dict(str(Path(bm7.__file__).with_name("services.yaml")))
        registrations = self.hass.services.async_register.call_args_list
        self.assertEqual(set(docs), set(actions.ACTIONS))
        self.assertCountEqual([call.args[1] for call in registrations], docs)
        for call in registrations:
            fields = docs[call.args[1]]["fields"]
            self.assertEqual(set(fields), set(call.kwargs["schema"].schema))
            for field in fields.values():
                selector(field["selector"])

        seen = set()
        for entry in (self.a, await self.setup_entry("b")):
            c = entry.runtime_data.coordinator
            c.async_refresh = AsyncMock()
            entities = []
            registry = MagicMock()
            registry.async_get_entity_id.return_value = None
            with patch.object(sensor.er, "async_get", return_value=registry):
                await sensor.async_setup_entry(self.hass, entry, entities.extend)
            c.async_refresh.assert_awaited_once()
            by_id = {e.unique_id: e for e in entities}
            self.assertEqual(len(entities), len(by_id))
            self.assertFalse(seen.intersection(by_id))
            seen.update(by_id)
            for e in entities:
                self.assertEqual(
                    e.device_info.identifiers
                    if hasattr(e.device_info, "identifiers")
                    else e.device_info["identifiers"],
                    {("bm7", entry.entry_id)},
                )
            c.last_update_success = False
            self.assertFalse(by_id[f"bm7_voltage_{entry.entry_id}"].available)
            self.assertTrue(by_id[f"bm7_poll_outcome_{entry.entry_id}"].available)
            self.assertIsNone(
                by_id[
                    f"bm7_experimental_cranking_voltage_{entry.entry_id}"
                ].native_value
            )
            self.assertEqual(
                by_id[
                    f"bm7_experimental_pending_history_count_{entry.entry_id}"
                ].native_value,
                0,
            )
        self.assertFalse(self.client.sent)

    async def test_history_duplicate_reanchors_held_sample(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        key = (await self.acquire(m))["pending_id"]
        when = datetime.fromisoformat("2025-01-01T01:01:00+00:00")
        options = {"reference_source": "independent observation", "pending_id": key}
        await m.reconcile_history(when, commit=True, **options)
        old = m.history_candidate[when.isoformat()]
        old["reference_source"] = "scheduled_apk_request_time_even_minute_v2"
        old["legacy_extra"] = "retain"
        options["pending_id"] = (await self.acquire(m))["pending_id"]
        before = deepcopy(m.history_candidate)
        preview = await m.reconcile_history(when, **options)
        self.assertEqual(m.history_candidate, before)
        self.assertEqual(preview["duplicates"], 2)
        result = await m.reconcile_history(when, commit=True, **options)
        self.assertTrue(result["persisted"])
        current = m.history_candidate[when.isoformat()]
        self.assertEqual(current["reference_source"], options["reference_source"])
        self.assertEqual(current["prior_reference_source"], old["reference_source"])
        self.assertEqual(current["legacy_extra"], "retain")
        view = await m.read_history_view(month="2025-01", timezone_name="UTC")
        self.assertEqual(view["unattributed_records_held"], 0)
        self.assertEqual(view["days"][0]["eligible_count"], 2)

    async def test_store_removal(self):
        b = await self.setup_entry("b")
        for entry in (self.a, b):
            c = entry.runtime_data.coordinator
            await c.advanced_manager._save()
            await c.async_save_poll_stats()
        saved = deepcopy(self.hass.stores)
        self.assertTrue(await bm7.async_unload_entry(self.hass, self.a))
        self.assertEqual(self.hass.stores, saved)
        for _ in range(2):
            await bm7.async_remove_entry(self.hass, self.a)
        self.assertEqual(
            self.hass.stores, {k: v for k, v in saved.items() if k.endswith(".b")}
        )
        self.assertEqual(len(self.hass.stores), 2)
        again = await self.setup_entry("a")
        self.assertEqual(again.runtime_data.coordinator.advanced_manager.latest, {})
        self.assertEqual(self.client.sent, [])

    async def test_firmware(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        frame = protocol.encrypt_command(bytes.fromhex("d1550102010025"))
        for data in (frame, frame * 2, frame[:-1]):
            self.client.frames = [data]
            await m.run("version", enable=True, timeout=0.05)
            self.assertEqual(metrics.metric(m, "firmware_version_candidate"), "2.1")
        await bm7.async_unload_entry(self.hass, self.a)
        restored = (await self.setup_entry("a")).runtime_data.coordinator
        self.assertEqual(
            metrics.metric(restored.advanced_manager, "firmware_version_candidate"),
            "2.1",
        )
        self.assertEqual(self.client.sent, [bytes.fromhex("d15501") + bytes(13)] * 3)
        b = (await self.setup_entry("b")).runtime_data.coordinator
        self.assertIsNone(
            metrics.metric(b.advanced_manager, "firmware_version_candidate")
        )

    async def test_firmware_restore_replays_original_frame(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        self.client.frames = [protocol.encrypt_command(bytes.fromhex("d1550102010025"))]
        record = await m.run("version", enable=True, timeout=0.05)
        corrupt = deepcopy(record)
        corrupt["report"]["decoded"]["version_candidate"] = "99.9"
        for entry_id, store in (
            ("b", {"last_candidate": {"version": corrupt}}),
            ("c", {"latest": {"version": record}}),
            ("d", {"version": record}),
        ):
            self.hass.stores[f"bm7.advanced.{entry_id}"] = store
            other = (
                await self.setup_entry(entry_id)
            ).runtime_data.coordinator.advanced_manager
            self.assertEqual(metrics.metric(other, "firmware_version_candidate"), "2.1")
            await other._save()
            self.assertEqual(
                other.last_candidate["version"]["capture"], record["capture"]
            )
        broken = deepcopy(corrupt)
        broken["capture"]["frames_hex"] = ["ff"]
        self.hass.stores["bm7.advanced.e"] = {"last_candidate": {"version": broken}}
        entry = await self.setup_entry("e")
        other = entry.runtime_data.coordinator.advanced_manager
        self.assertIsNone(metrics.metric(other, "firmware_version_candidate"))
        await other._save()
        self.assertEqual(
            broken, self.hass.stores["bm7.advanced.e"]["version_legacy_review"]
        )
        self.assertEqual(len(self.client.sent), 1)

    async def test_interrupted_profile_upgrade(self):
        from custom_components.bm7 import diagnostics

        key = "bm7.advanced.b"
        attempt = {
            "outcome": "in_progress",
            "target_profile": 33,
            "configuration_verified": True,
        }
        self.hass.stores[key] = {"configuration_attempt": attempt}
        entry = await self.setup_entry("b")
        manager = entry.runtime_data.coordinator.advanced_manager
        self.assertEqual(
            manager.configuration_attempt["outcome"], "interrupted_state_unknown"
        )
        self.assertFalse(manager.configuration_attempt["configuration_verified"])
        await manager._save()
        self.assertEqual(
            self.hass.stores[key]["configuration_attempt"]["target_profile"], 33
        )
        for candidate, expected in [(entry, True), (self.a, False)]:
            status = await diagnostics.async_get_config_entry_diagnostics(
                self.hass, candidate
            )
            self.assertEqual(status["configuration_requires_review"], expected)
            self.assertNotIn("target_profile", status)
        self.assertFalse(self.client.sent)

    async def test_manual_selection_required(self):
        manager = self.a.runtime_data.coordinator.advanced_manager
        first = await self.acquire(manager)
        second = await self.acquire(manager, "500326504b032140")
        self.assertEqual(
            await manager._import_scheduled_record(first), "anchor_required"
        )
        with self.assertRaises(TypeError):
            await manager.reconcile_history(
                datetime.fromisoformat("2025-01-01T00:01:00+00:00"),
                reference_source="fixture",
                commit=True,
            )
        self.assertEqual(
            set(manager.pending_history), {first["pending_id"], second["pending_id"]}
        )
        self.assertFalse(manager.history_candidate)

    async def test_legacy_requests_stop_before_transport(self):
        import voluptuous as vol

        from custom_components.bm7 import actions

        manager = self.a.runtime_data.coordinator.advanced_manager
        self.assertNotIn("configure_tracker", actions.ACTIONS)
        with patch.object(advanced, "connect") as radio:
            for stage in range(1, 4):
                kind = f"charging_stage_{stage}"
                with self.subTest(kind=kind):
                    with self.assertRaises(vol.Invalid):
                        await self.action("read_tracker", kind=kind)
                    with self.assertRaises(PermissionError):
                        await manager.run(
                            kind, enable=True, allow_active_test=True, guided=True
                        )
            with self.assertRaises(vol.Invalid):
                await self.action("read_tracker", kind="configure_tracker")
            with self.assertRaises(vol.Invalid):
                await self.action(
                    "read_tracker", kind="history", allow_active_test=True
                )
            radio.assert_not_called()
        self.assertFalse(self.client.sent)

    async def test_active_guard(self):
        m = self.a.runtime_data.coordinator.advanced_manager
        for stage in range(1, 4):
            kind = f"charging_stage_{stage}"
            with self.assertRaises(PermissionError):
                await m.run(kind, enable=True, allow_active_test=True)
            with self.assertRaises(PermissionError):
                await capture.capture_session(
                    self.client, kind, explicitly_enabled=True, allow_active_test=True
                )
        self.assertFalse(hasattr(m, "configure_tracker"))
        self.assertFalse(self.client.sent)

    async def test_setup_failure(self):
        self.hass.config_entries.async_forward_entry_setups.side_effect = RuntimeError
        with self.assertRaises(RuntimeError):
            await self.setup_entry("b")
        self.assertNotIn("b", self.hass.data["bm7"])
        self.assertIn("a", self.hass.data["bm7"])


if __name__ == "__main__":
    unittest.main()
