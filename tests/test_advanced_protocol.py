import importlib.util
import sys
import unittest
from pathlib import Path
from Crypto.Cipher import AES

spec = importlib.util.spec_from_file_location("advanced_protocol_test", Path(__file__).resolve().parents[1] / "custom_components/bm7/advanced_protocol.py")
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)

class AdvancedProtocolTests(unittest.TestCase):
    def test_history(self):
        sample = m.decode_history_measurement(bytes.fromhex("5325e150"))
        self.assertEqual((sample.voltage, sample.soc, sample.temperature, sample.flags), (13.30, 94, 21, 0))
        self.assertEqual(m.decode_history_measurement(bytes.fromhex("5325e158")).temperature, -21)
        for raw in ("00000000", "fefefe00", "fffffe00", "fffefe00", "532ff150", "1234"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                m.decode_history_measurement(bytes.fromhex(raw))

    def test_crank(self):
        packet = bytes.fromhex("d155030003e800780000000100000000")
        data = m.decode_cranking_header(packet)
        self.assertEqual((data.status, data.voltage, data.duration_raw, data.timestamp_raw), (0, 10.0, 120, 1))
        with self.assertRaises(ValueError):
            m.decode_cranking_header(bytes.fromhex("d15503ff") + bytes(12))
        self.assertEqual(m.decode_cranking_curve("3e8532200"), (10.0, 13.30, 5.12))

    def test_charge(self):
        data = m.decode_charging_result(bytes.fromhex("d15504030005780582000a0000000000"))
        self.assertEqual((data.status, data.no_load_voltage, data.load_voltage, data.ripple_raw), (0, 14.0, 14.10, 10))
        with self.assertRaises(ValueError):
            m.decode_charging_result(bytes.fromhex("d1550401") + bytes(12))

    def test_independent_blocks(self):
        key = bytes.fromhex("6c656167656e64fffe30313030303040")
        a, b = bytes(16), bytes(range(16))
        cipher = lambda block: AES.new(key, AES.MODE_CBC, bytes(16)).encrypt(block)
        self.assertEqual(m.decrypt_blocks(cipher(a) + cipher(b), key), a + b)
        with self.assertRaises(ValueError):
            m.decrypt_blocks(bytes(17), key)

if __name__ == "__main__":
    unittest.main()
