"""Rehearse a tracked HACS ZIP in an isolated HA Python environment."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TREE = "HEAD:custom_components/bm7"
RUN = """
import json, pathlib, runpy, sys
config = pathlib.Path.cwd()
sys.path.insert(0, str(config))
from custom_components import bm7
from custom_components.bm7.const import VERSION
package = config / 'custom_components' / 'bm7'
assert pathlib.Path(bm7.__file__).resolve() == package / '__init__.py'
manifest = json.loads((package / 'manifest.json').read_text())
assert manifest['domain'] == 'bm7' and VERSION == manifest['version']
runpy.run_path(sys.argv.pop(), run_name='__main__')
"""


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def main():
    git("diff", "--quiet", "HEAD", "--", "custom_components/bm7", "hacs.json")
    hacs = json.loads((ROOT / "hacs.json").read_text())
    assert hacs["zip_release"] and hacs["filename"] == "bm7.zip"
    tracked = set(git("ls-tree", "-r", "--name-only", TREE).splitlines())
    with TemporaryDirectory() as tmp:
        archive = Path(tmp) / "bm7.zip"
        git("archive", "--format=zip", f"--output={archive}", TREE)
        config = Path(tmp) / "config"
        with ZipFile(archive) as z:
            assert z.testzip() is None
            names = [i.filename for i in z.infolist() if not i.is_dir()]
            assert len(names) == len(tracked) and set(names) == tracked
            for name in names:
                path = Path(name)
                assert not path.is_absolute() and ".." not in path.parts
                assert path.suffix in {".py", ".json", ".yaml", ".png"}
            z.extractall(config / "custom_components" / "bm7", members=names)
        for probe in (
            "ha_component_probe.py",
            "ha_storage_probe.py",
            "ha_loader_probe.py",
        ):
            shutil.copyfile(ROOT / "audit" / probe, config / probe)
            subprocess.run(
                [sys.executable, "-I", "-B", "-c", RUN, probe],
                cwd=config,
                check=True,
            )
        print(
            f"Verified {len(tracked)} packaged files at {git('rev-parse', '--short', 'HEAD').strip()}"
        )


if __name__ == "__main__":
    main()
