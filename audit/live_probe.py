"""Offline D15507 / D15507FF checks using the real connector and coordinator."""

import asyncio
import importlib
import runpy
import sys
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).resolve().parents[1]
fixture = runpy.run_path(str(ROOT / "tests/test_antigravity_protocol.py"))
ble = fixture["M"]


class UpdateFailed(Exception):
    pass


def load_coordinator():
    """Leave the HA scheduler out. Exercise the actual poll and battery update."""
    package = ModuleType("bm7_test")
    package.__path__ = [str(fixture["ROOT"])]
    units = SimpleNamespace(CELSIUS="C", FAHRENHEIT="F", KELVIN="K")
    stubs = {
        "bm7_test": package,
        "bm7_test.bm7_connect": ble,
        "homeassistant.core": SimpleNamespace(HomeAssistant=object),
        "homeassistant.const": SimpleNamespace(
            UnitOfTemperature=units, Platform=SimpleNamespace(SENSOR="sensor")
        ),
        "homeassistant.helpers.storage": SimpleNamespace(Store=object),
        "homeassistant.helpers.update_coordinator": SimpleNamespace(
            DataUpdateCoordinator=object, UpdateFailed=UpdateFailed
        ),
    }
    with patch.dict(sys.modules, stubs):
        return importlib.import_module("bm7_test.coordinator")


ha = load_coordinator()


def entry(address):
    c = object.__new__(ha.BM7DataUpdateCoordinator)
    c.operation_lock = asyncio.Lock()
    c.hass = object()
    c.device_address = address
    c.config_entry = SimpleNamespace(
        data={
            "state_algorithm": "by_device",
            "temperature_unit": "C",
            "voltage_offset": 0,
            "temperature_offset": 0,
        }
    )
    c._battery = ha.Battery(c.config_entry.data)
    c.poll_stats = ha.PollStats()
    c._stats_store = AsyncMock()
    return c


def encrypt(raw):
    return object.__new__(ble.BM7Connector)._encrypt(raw)


valid = encrypt(bytes.fromhex(fixture["PACKET"]))
other = encrypt(bytes.fromhex("d155070114023204e200070002000000"))
reset = encrypt(bytes.fromhex("d15507ff") + bytes(12))
suffix = encrypt(bytes.fromhex("d15507ff") + bytes(range(12)))


class Client:
    """Script one synthetic scanner attempt. Keep the callback for late delivery."""

    properties = ("write-without-response",)

    def __init__(self, *frames, startup=(), late_from=None):
        self.frames = frames
        self.startup = startup
        self.late_from = late_from
        self.services = self
        self.events = []

    def get_characteristic(self, uuid):
        return self if uuid == "FFF3" else None

    async def start_notify(self, uuid, callback):
        self.events.append(("start", uuid))
        self.callback = callback
        for frame in self.startup:
            await callback(None, frame)

    async def write_gatt_char(self, characteristic, data, *, response):
        self.events.append(("request", bytes(data), response))
        if self.late_from:
            await self.late_from.callback(None, other)
        for frame in self.frames:
            await self.callback(None, frame)

    async def stop_notify(self, uuid):
        self.events.append(("stop", uuid))

    async def disconnect(self):
        self.events.append("disconnect")


class LiveTests(unittest.IsolatedAsyncioTestCase):
    async def test_disconnect_during_wait_and_stale_callback(self):
        a = self.a
        first = Client()
        second = Client(valid)
        callbacks = []

        async def connect(cls, device, address, **kwargs):
            callbacks.append(kwargs["disconnected_callback"])
            return device

        async def lost(*args, **kwargs):
            asyncio.get_running_loop().call_soon(callbacks[0], first)

        first.write_gatt_char = lost
        original = second.write_gatt_char

        async def later(*args, **kwargs):
            callbacks[0](first)
            self.assertEqual(a.radio["ble_state"], "connected")
            await original(*args, **kwargs)

        second.write_gatt_char = later
        with patch.object(ble, "establish_connection", connect):
            self.devices["a"] = [first]
            with self.assertRaises(UpdateFailed):
                await a._async_update_data()
            self.assertEqual(a.radio["last_failure_stage"], "wait")
            self.assertEqual(a.radio["last_failure_reason"], "ConnectionError")
            await self.poll(a, second)
        self.assertEqual(a.radio["ble_state"], "idle")

    async def test_stale_client_and_redacted_fallback(self):
        class BleakDBusError(Exception):
            dbus_error = "org.bluez.Error.InProgress"

        stale, busy, working = Client(), Client(), Client(valid)
        stale.is_connected = False
        busy.start_notify = AsyncMock(side_effect=BleakDBusError("private"))
        self.devices["a"] = [stale, busy, working]
        await self.a._async_update_data()
        self.assertEqual(stale.events, ["disconnect"])
        errors = self.a.radio["scanner_fallback"]
        self.assertEqual([e["stage"] for e in errors], ["connect", "subscribe"])
        self.assertEqual(errors[1]["error"], "BleakDBusError InProgress")
        self.assertNotIn("private", str(errors))

    async def test_ride_return_and_isolation(self):
        a, b = self.a, self.b
        a.poll_seconds = 300
        await self.poll(a, Client(valid))
        elapsed = 0
        for i in range(64):
            await self.rejected(a)
            self.assertEqual(a.radio["last_failure_stage"], "discovery")
            delay = a.radio["next_poll_seconds"]
            self.assertEqual(delay, [30, 60, 120, 240][i] if i < 4 else 300)
            elapsed += delay
        self.assertGreater(elapsed, 4 * 3600)
        self.devices["a"] = [Client()]
        with patch.object(
            ble,
            "establish_connection",
            AsyncMock(side_effect=ConnectionError("private")),
        ):
            with self.assertRaises(UpdateFailed):
                await a._async_update_data()
        self.assertEqual(a.radio["last_failure_stage"], "connect")
        busy = Client()
        busy.start_notify = AsyncMock(side_effect=RuntimeError("private"))
        self.devices["a"] = [busy]
        with self.assertRaises(UpdateFailed):
            await asyncio.gather(a._async_update_data(), self.poll(b, Client(other)))
        self.assertEqual(busy.events, ["disconnect"])
        self.assertEqual(a.radio["last_failure_stage"], "subscribe")
        self.assertIsNone(a.radio["operation"])
        self.assertFalse(a.operation_lock.locked())
        self.assertNotIn("private", str(a.radio))
        await self.poll(a, Client(valid))
        self.assertEqual(a.radio["recovered_at"], a.poll_stats.last_success.isoformat())
        self.assertEqual(a.poll_stats.consecutive_failures, 0)
        self.assertEqual(b.poll_stats.successful, 1)
        self.assertNotIn("last_failure_stage", b.radio)

    async def test_primary_failure_survives_both_cleanup_errors(self):
        client = Client()
        client.write_gatt_char = AsyncMock(side_effect=ConnectionError("secret"))
        client.stop_notify = AsyncMock(side_effect=RuntimeError("private"))
        client.disconnect = AsyncMock(side_effect=TimeoutError())
        self.devices["a"] = [client]
        with self.assertRaises(UpdateFailed) as caught:
            await self.a._async_update_data()
        self.assertIsInstance(caught.exception.__cause__.__cause__, ConnectionError)
        radio = self.a.radio
        self.assertEqual(radio["last_failure_stage"], "write")
        self.assertEqual(
            [x["stage"] for x in radio["poll_errors"]],
            ["write", "unsubscribe", "disconnect"],
        )
        self.assertNotIn("secret", str(radio))
        await self.poll(self.a, Client(valid))

    async def test_failure_stages(self):
        await self.rejected(self.a, Client())
        self.assertEqual(self.a.radio["last_failure_stage"], "wait")
        await self.rejected(self.a, Client(reset))
        self.assertEqual(self.a.radio["last_failure_stage"], "validation")
        for name, stage in [
            ("get_characteristic", "services"),
            ("stop_notify", "unsubscribe"),
            ("disconnect", "disconnect"),
        ]:
            client = Client(valid)
            setattr(
                client,
                name,
                (lambda uuid: None)
                if stage == "services"
                else AsyncMock(side_effect=RuntimeError()),
            )
            self.devices["a"] = [client]
            with self.assertRaises(UpdateFailed):
                await self.a._async_update_data()
            self.assertEqual(self.a.radio["last_failure_stage"], stage)

    def setUp(self):
        self.devices = {}
        self.a, self.b = entry("a"), entry("b")

        def scanners(hass, address, *, connectable):
            return [
                SimpleNamespace(
                    scanner=SimpleNamespace(name=str(i)),
                    advertisement=SimpleNamespace(rssi=-50 - i),
                    ble_device=client,
                )
                for i, client in enumerate(self.devices[address])
            ]

        async def connect(cls, device, address, **options):
            return device

        self.enterContext(
            patch.object(ble, "async_scanner_devices_by_address", scanners)
        )
        self.enterContext(patch.object(ble, "establish_connection", connect))
        self.enterContext(patch.object(ble, "BLEAK_CLIENT_TIMEOUT", 0.04))

    async def poll(self, c, *clients):
        self.devices[c.device_address] = clients
        try:
            return await c._async_update_data()
        finally:
            for client in clients:
                self.assertEqual(
                    client.events,
                    [
                        ("start", "FFF4"),
                        (
                            "request",
                            encrypt(bytes.fromhex(ble.GATT_DATA_REALTIME)),
                            False,
                        ),
                        ("stop", "FFF4"),
                        "disconnect",
                    ],
                )

    async def rejected(self, c, *clients):
        before = c.poll_stats.diagnostics()
        battery = (c._battery.voltage, c._battery.percent, c._battery.state)
        try:
            reading = await self.poll(c, *clients)
        except UpdateFailed as exc:
            self.assertIsInstance(exc.__cause__, ble.BM7DeviceError)
        else:
            self.fail(
                f"Unexpected fresh poll: {reading[ha.KEY_VOLTAGE_DEVICE]} V, outcome {c.poll_stats.last_outcome}"
            )
        self.assertEqual(c.poll_stats.successful, before["successful_polls"])
        self.assertEqual(c.poll_stats.failed, before["failed_polls"] + 1)
        self.assertEqual(
            c.poll_stats.diagnostics()["last_success"], before["last_success"]
        )
        self.assertEqual(c.poll_stats.last_outcome, "failed")
        self.assertEqual(
            (c._battery.voltage, c._battery.percent, c._battery.state), battery
        )

    async def test_scanner_and_subscription_failures(self):
        await self.rejected(self.a)
        first, second = Client(), Client(valid)
        first.start_notify = AsyncMock(side_effect=ConnectionError())
        self.devices["a"] = [first, second]
        reading = await self.a._async_update_data()
        self.assertEqual(first.events, ["disconnect"])
        self.assertEqual(reading[ha.KEY_VOLTAGE_DEVICE], 13.3)
        self.assertEqual(self.a.poll_stats.consecutive_failures, 0)

    async def test_disconnected_scanner_recovery(self):
        failed, working = Client(), Client(other)
        failed.write_gatt_char = AsyncMock(side_effect=ConnectionError())
        self.devices["a"] = [failed, working]
        result = await self.a._async_update_data()
        self.assertEqual(failed.events[-2:], [("stop", "FFF4"), "disconnect"])
        self.assertEqual(result[ha.KEY_VOLTAGE_DEVICE], 12.5)

    async def test_unsolicited_charge_final_keeps_telemetry_independent(self):
        sys.path.insert(0, str(ROOT / "custom_components/bm7"))
        from advanced_toolkit.manager import AdvancedManager

        m = AdvancedManager(self.a.operation_lock, AsyncMock(), AsyncMock())
        self.a.advanced_manager = m
        final = encrypt(bytes.fromhex("d155040301056705460003"))
        client = Client(final, valid, final)
        result = await self.poll(self.a, client)
        self.assertEqual(result[ha.KEY_VOLTAGE_DEVICE], 13.30)
        self.assertEqual(len(m.test_archive), 1)
        self.assertEqual(m.last_passive_charge, "archived_candidate")
        await client.callback(None, final)
        await self.poll(self.a, Client(valid, startup=(final,)))
        self.assertEqual(len(m.test_archive), 1)
        with self.assertRaises(UpdateFailed):
            await self.poll(self.a, Client(final))
        self.assertEqual(len(m.test_archive), 2)
        self.assertFalse(self.a.operation_lock.locked())

    async def test_readings(self):
        for sign, state, soc in [(0, 0, 0), (1, 1, 100), (0, 2, 50)]:
            raw = bytearray.fromhex(fixture["PACKET"])
            raw[3], raw[5], raw[6] = sign, state, soc
            r = await self.poll(self.a, Client(encrypt(raw)))
            self.assertEqual(
                (
                    r[ha.KEY_VOLTAGE_DEVICE],
                    r[ha.KEY_TEMPERATURE_DEVICE],
                    r[ha.KEY_DEVICE_PERCENTAGE],
                    r[ha.KEY_DEVICE_STATE],
                ),
                (13.30, -21 if sign else 21, soc, state),
            )

    async def test_motion_order(self):
        for a, b in [(2, 7), (7, 2), (8, 8), (0, 65535)]:
            with self.subTest(a=a, b=b):
                raw = bytearray.fromhex(fixture["PACKET"])
                raw[9:13] = a.to_bytes(2, "big") + b.to_bytes(2, "big")
                r = await self.poll(self.a, Client(encrypt(raw)))
                self.assertEqual((r["motion_a_raw"], r["motion_b_raw"]), (a, b))
                self.assertEqual(
                    (r[ha.KEY_RAPID_ACCELERATION], r[ha.KEY_RAPID_DECELERATION]),
                    (max(a, b), min(a, b)),
                )

    async def test_malformed_then_recover(self):
        await self.poll(self.a, Client(valid))
        malformed = [valid[:i] for i in range(16)] + [valid + b"x", valid * 2]
        for index, value in [(2, 0x30), (3, 2), (6, 101), (6, 255)]:
            raw = bytearray.fromhex(fixture["PACKET"])
            raw[index] = value
            malformed.append(encrypt(raw))
        for index, frame in enumerate(malformed):
            with self.subTest(index=index, length=len(frame)):
                await self.rejected(self.a, Client(frame))
        r = await self.poll(self.a, Client(*malformed, other))
        self.assertEqual(r[ha.KEY_VOLTAGE_DEVICE], 12.5)
        self.assertEqual(self.a.poll_stats.consecutive_failures, 0)

    async def test_reset_isolation_and_recovery(self):
        await self.poll(self.a, Client(valid))
        await self.poll(self.b, Client(other))
        for marker in (reset, suffix):
            saved = self.b.poll_stats.diagnostics()
            await self.rejected(self.a, Client(marker))
            self.assertEqual(self.b.poll_stats.diagnostics(), saved)
            self.assertEqual(self.b._battery.voltage, 12.5)
            r = await self.poll(self.a, Client(marker, valid))
            self.assertEqual(r[ha.KEY_DEVICE_PERCENTAGE], 94)

    async def test_concurrent_trackers(self):
        _, r = await asyncio.gather(
            self.rejected(self.a, Client(suffix, valid[:-1])),
            self.poll(self.b, Client(other)),
        )
        self.assertEqual(
            (r[ha.KEY_TEMPERATURE_DEVICE], r[ha.KEY_DEVICE_PERCENTAGE]), (-20, 50)
        )
        self.assertEqual(self.b.poll_stats.successful, 1)
        self.assertEqual(self.b.poll_stats.failed, 0)
        self.assertIsNone(self.a.poll_stats.last_success)

    async def test_invalid_after_valid_does_not_overwrite(self):
        r = await self.poll(self.a, Client(valid, reset, suffix, other[:15]))
        self.assertEqual(
            (r[ha.KEY_VOLTAGE_DEVICE], self.a.poll_stats.successful), (13.30, 1)
        )

    async def test_late_after_close_and_first_reply_wins(self):
        client = Client(valid, other)
        result = await self.poll(self.a, client)
        await client.callback(None, other)
        self.assertEqual(result[ha.KEY_VOLTAGE_DEVICE], 13.3)
        self.assertEqual(self.a._battery.voltage, 13.3)

    async def test_cancel_cleans_up_and_recovers(self):
        client = Client()
        started = asyncio.Event()
        original = client.write_gatt_char

        async def wait_for_cancel(*args, **kwargs):
            await original(*args, **kwargs)
            started.set()
            await asyncio.Event().wait()

        client.write_gatt_char = wait_for_cancel
        task = asyncio.create_task(self.poll(self.a, client))
        await asyncio.wait_for(started.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        await client.callback(None, other)
        self.assertIsNone(self.a.poll_stats.last_success)
        result = await self.poll(self.a, Client(valid, late_from=client))
        self.assertEqual(result[ha.KEY_VOLTAGE_DEVICE], 13.3)

    async def test_pre_request_reading_cannot_complete_poll(self):
        await self.rejected(self.a, Client(reset, startup=[valid]))

    async def test_late_previous_scanner_cannot_complete_retry(self):
        first = Client(valid[:-1])
        await self.rejected(self.a, first, Client(suffix, late_from=first))


if __name__ == "__main__":
    unittest.main(verbosity=2)
