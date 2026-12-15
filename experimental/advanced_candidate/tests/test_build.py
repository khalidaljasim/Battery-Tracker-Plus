import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from build_candidate import build
import test_overlay
class BuildTests(unittest.TestCase):
    def test_zip_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p=test_overlay.OverlayTests().fixture(d)
            original=(p/'coordinator.py').read_bytes()
            output=Path(d)/'bm7.zip'
            self.assertEqual(len(build(d,output)),64)
            with ZipFile(output) as z:
                self.assertIn('manifest.json',z.namelist())
                self.assertIn(b'await coordinator.advanced_manager.restore_history_schedule()',z.read('__init__.py'))
                self.assertIn('advanced_toolkit/manager.py',z.namelist())
                self.assertFalse(any('__pycache__' in n for n in z.namelist()))
            self.assertEqual((p/'coordinator.py').read_bytes(),original)
            with self.assertRaises(FileExistsError):build(d,output)
