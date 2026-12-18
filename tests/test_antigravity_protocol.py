"""Offline tests for the actual upstream connector, with HA/BLE imports stubbed."""
import asyncio
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch, AsyncMock
# Load the native cipher registry outside the temporary sys.modules sandbox.
import cryptography.hazmat.primitives.ciphers  # noqa: F401
from Crypto.Cipher import AES

ROOT = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "bm7"
def load_connector():
    package = types.ModuleType("bm7_test")
    package.__path__ = [str(ROOT)]
    const = types.ModuleType("bm7_test.const")
    const.CRYPT_KEY = bytes.fromhex("6c656167656e64fffe30313030303040")
    const.CHARACTERISTIC_UUID_NOTIFY = "FFF4"
    const.CHARACTERISTIC_UUID_WRITE = "FFF3"
    const.BLEAK_CLIENT_TIMEOUT = 0.05
    const.GATT_DATA_REALTIME = "d15507" + "00" * 13
    const.GATT_DATA_VERSION = "d15501" + "00" * 13
    const.GATT_NOTIFY_REALTIME_PREFIX = "d15507"
    const.GATT_NOTIFY_VERSION_PREFIX = "d15501"
    stubs = {"bm7_test": package, "bm7_test.const": const}
    for name, attrs in {
        "bleak_retry_connector": {"BleakClientWithServiceCache": object, "establish_connection": AsyncMock()},
        "bleak.backends.characteristic": {"BleakGATTCharacteristic": object},
        "bleak.backends.scanner": {"AdvertisementData": object},
        "habluetooth": {"BaseHaScanner": object, "BluetoothScannerDevice": object},
        "homeassistant.core": {"HomeAssistant": object},
        "homeassistant.components.bluetooth": {"async_scanner_devices_by_address": lambda *a, **kw: []},
    }.items():
        mod = types.ModuleType(name)
        mod.__dict__.update(attrs)
        stubs[name] = mod
    spec = importlib.util.spec_from_file_location("bm7_test.bm7_connect", ROOT / "bm7_connect.py")
    mod = importlib.util.module_from_spec(spec)
    stubs[spec.name] = mod
    with patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod

M = load_connector()
PACKET = "d155070015005e053200000000000000"

class ProtocolTests(unittest.TestCase):
    def test_telemetry(self):
        result = M.BM7RealTimeData(PACKET)
        self.assertEqual((result.Voltage, result.Temperature, result.Percent, result.State), (13.30, 21, 94, 0))

    def test_observed_hardware_packets(self):
        connector = object.__new__(M.BM7Connector)
        for encrypted, plaintext, voltage, temperature, soc in (
            ("8981b8da342ae43c31e9f08a546fc0ff", "d155070018005e053100000000000000", 13.29, 24, 94),
            ("0f20d70c3d0bbb1183374e48cd8a3939", "d155070015005a052f00000000000000", 13.27, 21, 90),
        ):
            self.assertEqual(connector._decrypt(bytes.fromhex(encrypted)).hex(), plaintext)
            data = M.BM7RealTimeData(plaintext)
            self.assertEqual((data.Voltage, data.Temperature, data.Percent), (voltage, temperature, soc))

    def test_negative_temperature(self):
        self.assertEqual(M.BM7RealTimeData(PACKET[:6] + "01" + PACKET[8:]).Temperature, -21)

    def test_invalid_packets(self):
        for packet in (PACKET[:-2], "d15501"+PACKET[6:], PACKET[:12]+"ff"+PACKET[14:], PACKET[:6]+"02"+PACKET[8:]):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                M.BM7RealTimeData(packet)

    def test_command_vector(self):
        connector = object.__new__(M.BM7Connector)
        encrypted = connector._encrypt(bytes.fromhex(M.GATT_DATA_REALTIME))
        self.assertEqual(encrypted.hex(), "586d7b2377c6924dcd750acb29f5bf8d")
        self.assertEqual(connector._decrypt(encrypted), bytes.fromhex(M.GATT_DATA_REALTIME))

class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_fallback_and_notification_order(self):
        def scanner(name):
            return types.SimpleNamespace(scanner=types.SimpleNamespace(name=name), advertisement=types.SimpleNamespace(rssi=-60), ble_device=name)
        connector = object.__new__(M.BM7Connector)
        connector._address = "test"
        connector._scanners = [scanner("timeout"), scanner("working")]
        events = []
        class Client:
            def __init__(self, device, **kwargs):
                self.device = device
                self.services = types.SimpleNamespace(get_characteristic=lambda _: types.SimpleNamespace(properties=["write-without-response"]))
            async def disconnect(self): events.append((self.device, "disconnect"))
            async def start_notify(self, uuid, cb):
                events.append((self.device, "subscribe"))
                self.cb = cb
            async def write_gatt_char(self, char, data, response):
                events.append((self.device, "write"))
                if response: raise AssertionError("Unexpected write mode")
                if self.device == "working":
                    await self.cb(None, connector._encrypt(bytes.fromhex(PACKET)))
            async def stop_notify(self, uuid): events.append((self.device, "unsubscribe"))
        async def connect(cls, device, name, **kwargs):
            return Client(device)
        with patch.object(M, "establish_connection", connect):
            data = await connector.get_data()
        self.assertEqual(data.RealTime.Percent, 94)
        self.assertEqual(events, [(name, event) for name in ("timeout", "working") for event in ("subscribe", "write", "unsubscribe", "disconnect")])

if __name__ == "__main__":
    unittest.main()
