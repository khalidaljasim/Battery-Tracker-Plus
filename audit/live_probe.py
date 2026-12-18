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
