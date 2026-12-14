import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('device_metadata', Path(__file__).resolve().parents[1] / 'custom_components/bm7/device_metadata.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class DeviceMetadataTests(unittest.TestCase):
    def test_exact_advertised_name(self):
        for name in ('Battery Tracker+', 'battery tracker+'):
            self.assertEqual(module.identify_tracker(name), ('Antigravity Batteries', 'Battery Tracker Plus'))
    def test_no_guess_for_legacy_or_unknown(self):
        for name in (None, '', 'BM300 Pro', 'Battery Tracker', 'Battery Tracker+ clone'):
            self.assertIsNone(module.identify_tracker(name))
