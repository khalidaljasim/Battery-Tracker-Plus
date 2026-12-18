"""Run with HA installed and repository on PYTHONPATH. No HA startup or radio."""

import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
from types import SimpleNamespace
import unittest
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
        for frame in self.frames:
            self.callback(None, frame)

    async def stop_notify(self, uuid):
        assert uuid == "FFF4"


class Component(unittest.IsolatedAsyncioTestCase):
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

    async def setup_entry(self, key):
        entry = SimpleNamespace(
            entry_id=key,
            async_on_unload=MagicMock(),
            add_update_listener=MagicMock(),
            data={
                "device_address": key,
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
        loaded = (await self.setup_entry("a")).runtime_data.coordinator
        self.assertEqual(sensor.BM7VoltageSensor(loaded).unique_id, before)
        self.assertEqual(
            loaded.advanced_manager.app_profile_settings["stored_curve_v"][0], 13.75
        )
        self.assertFalse(self.client.sent)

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
