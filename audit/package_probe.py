"""Rehearse a tracked HACS ZIP in an isolated HA Python environment."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from awesomeversion import AwesomeVersion
from build_pair import build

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


def upgrade(config):
    component = config / "custom_components" / "bm7"
    candidate = config.parent / "candidate"
    component.rename(candidate)
    shutil.copytree(
        ROOT / "experimental" / "beta13_consolidated" / "custom_components" / "bm7",
        component,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    probe = "ha_upgrade_probe.py"
    for name in (probe, "ha_storage_probe.py"):
        shutil.copyfile(ROOT / "audit" / name, config / name)
    for original in (True, False):
        subprocess.run(
            [sys.executable, "-I", "-B", "-c", RUN, probe], cwd=config, check=True
        )
        if original:
            component.rename(config.parent / "old")
            candidate.rename(component)
    rollback = config.parent / "rollback"
    shutil.copytree(
        config, rollback, ignore=shutil.ignore_patterns("custom_components")
    )
    (rollback / "custom_components").mkdir()
    (config.parent / "old").rename(rollback / "custom_components" / "bm7")
    (rollback / "downgrade.json").write_text("true")
    subprocess.run(
        [sys.executable, "-I", "-B", "-c", RUN, probe], cwd=rollback, check=True
    )


def main():
    git("diff", "--quiet", "HEAD", "--", "custom_components/bm7", "hacs.json")
    hacs = json.loads((ROOT / "hacs.json").read_text())
    assert hacs["zip_release"] and hacs["filename"] == "bm7.zip"
    tracked = set(git("ls-tree", "-r", "--name-only", TREE).splitlines())
    with TemporaryDirectory() as tmp:
        archive = Path(tmp) / "bm7.zip"
        metadata = build(Path(tmp))
        assert AwesomeVersion("1.0.4-beta.13") < AwesomeVersion(metadata["version"])
        # Compare the exact release bytes with the checked-out component.
        stage = Path(tmp) / "stage"
        stage.mkdir()
        for name in sorted(tracked):
            path = Path(name)
            assert not path.is_absolute() and ".." not in path.parts
            assert path.suffix in {".py", ".json", ".yaml", ".png"}
            src = ROOT / "custom_components" / "bm7" / path
            assert src.is_file() and not src.is_symlink()
            (stage / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, stage / path)
        manifest = stage / "manifest.json"
        original = json.loads(manifest.read_text())
        version = original["version"]
        assert (stage / "const.py").read_text().splitlines().count(
            f'VERSION = "{version}"'
        ) == 1

        config = Path(tmp) / "config"
        with ZipFile(archive) as z:
            assert z.testzip() is None
            names = [i.filename for i in z.infolist() if not i.is_dir()]
            assert len(names) == len(tracked) and set(names) == tracked
            for name in names:
                assert z.read(name) == (stage / name).read_bytes(), name
            assert json.loads(z.read("manifest.json"))["version"] == version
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
        upgrade(config)
        print(
            f"Verified {len(tracked)} packaged files at {git('rev-parse', '--short', 'HEAD').strip()}"
        )


if __name__ == "__main__":
    main()
