import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import yaml
from build_candidate import build

class FullCheckoutPackagingTests(unittest.TestCase):
    def test_build_actual_checkout(self):
        repo=Path(__file__).resolve().parents[3]
        self.assertTrue((repo/'custom_components/bm7/manifest.json').is_file(),
                        'Full repository checkout required')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'bm7.zip'
            digest=build(repo,path)
            self.assertEqual(digest,hashlib.sha256(path.read_bytes()).hexdigest())
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                names=set(z.namelist())
                self.assertTrue({'manifest.json','__init__.py','coordinator.py','sensor.py','advanced.py',
                    'advanced_sensor.py','advanced_toolkit/configuration.py','advanced_toolkit/dashboard.py',
                    'advanced_toolkit/notifications.py','services.yaml'}<=names)
                self.assertFalse(any(n.startswith('/') or '..' in Path(n).parts or
                    n.endswith('.pyc') or '__pycache__' in Path(n).parts for n in names))
                self.assertEqual(len(names),len(z.namelist()))
                manifest=json.loads(z.read('manifest.json'))
                self.assertEqual(manifest['domain'],'bm7')
                self.assertEqual(manifest['version'],'1.0.4-beta.12')
                self.assertIn(b'VERSION = "1.0.4-beta.12"',z.read('const.py'))
                services=yaml.safe_load(z.read('services.yaml'))
                for svc in ('experimental_capture','experimental_battery_notifications',
                            'experimental_dashboard_card','experimental_inspect_scanner_profile'):
                    self.assertIn(svc,services)
                for name in names:
                    if name.endswith('.py'):
                        compile(z.read(name),name,'exec')
            print('Full checkout candidate ZIP SHA256:',digest)
            with self.assertRaises(FileExistsError):
                build(repo,path)
