import json
import tempfile
import unittest
from pathlib import Path
from apply_overlay import apply

class OverlayTests(unittest.TestCase):
    def fixture(self, directory):
        p=Path(directory)/'custom_components/bm7';p.mkdir(parents=True)
        (p/'manifest.json').write_text('{"domain":"bm7"}')
        (p/'const.py').write_text('VERSION = "1.0.3"\n')
        (p/'coordinator.py').write_text('import time\nclass Coordinator:\n    def __init__(self):\n        self.poll_stats = PollStats()\n    async def _async_update_data(self) -> dict:\n        return {}\n')
        (p/'__init__.py').write_text('from .coordinator import BM7DataUpdateCoordinator\nasync def setup(hass,entry,coordinator):\n    entry.runtime_data = BM7Data(coordinator)\n    entry.async_on_unload(entry.add_update_listener(async_reload_entry))\n    return True\nasync def unload(hass,entry):\n    unload_ok: bool = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)\n')
        (p/'sensor.py').write_text('async def setup(coordinator,async_add_entities):\n    entities=[]\n    async_add_entities(entities)\n')
        return p
    def test_overlay_local(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d);apply(d)
            self.assertEqual(json.loads((p/'manifest.json').read_text())['version'],'1.0.4-beta.12')
            self.assertIn('VERSION = "1.0.4-beta.12"',(p/'const.py').read_text())
            self.assertIn('async with self.operation_lock', (p/'coordinator.py').read_text())
            self.assertIn('await setup_manager(coordinator)',(p/'__init__.py').read_text())
            self.assertIn('await coordinator.advanced_manager.restore_history_schedule()', (p/'__init__.py').read_text())
            self.assertTrue((p/'advanced_toolkit/manager.py').exists())
            self.assertTrue((p/'advanced.py').exists())
            self.assertIn('experimental_capture', (p/'services.yaml').read_text())
            self.assertIn('experimental_preview_configuration', (p/'services.yaml').read_text())
            self.assertIn('configuration_preview', (p/'advanced.py').read_text())
            for service in ('experimental_soc_alarms','experimental_guided_charging','experimental_capture_history_range','experimental_read_profile','experimental_write_configuration','experimental_configuration_status','experimental_battery_notifications','experimental_inspect_scanner_profile','experimental_dashboard_card'):
                self.assertIn(service,(p/'services.yaml').read_text())
                self.assertIn(service,(p/'advanced.py').read_text())
            self.assertIn('observe_soc_locked',(p/'coordinator.py').read_text())
    def test_unexpected_base_is_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.fixture(d);(p/'__init__.py').write_text('unexpected')
            c=(p/'coordinator.py').read_bytes()
            with self.assertRaises(ValueError):apply(d)
            self.assertEqual((p/'coordinator.py').read_bytes(),c)
            self.assertFalse((p/'advanced.py').exists())
