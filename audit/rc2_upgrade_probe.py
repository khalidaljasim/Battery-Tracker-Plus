"""Exercise the previous deployed build and the packaged candidate successively on disposable HA stores."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from awesomeversion import AwesomeVersion
from package_probe import ROOT, build, git

BASE = "c7c70ef19391f4a2fad1747a6c922243076c2817"
CHECK = """
import asyncio, json, sys
from pathlib import Path
root = Path.cwd()
sys.path.insert(0, str(root))
from custom_components.bm7.const import VERSION
from ha_loader_probe import check
assert VERSION == sys.argv[1]
saved = root / 'identities.json'
previous = tuple(json.loads(saved.read_text())) if saved.exists() else None
ids = asyncio.run(check(str(root), previous))
if previous is None:
    saved.write_text(json.dumps(ids))
else:
    assert ids == previous
print(VERSION, 'verified')
"""


def main():
    rc3 = git("show", "HEAD:custom_components/bm7/manifest.json")
    if json.loads(rc3)["version"] == "1.0.5-rc.7+sync.5":
        return rehearse("c78a91a329788afb814d72bc94c298e10e335ba2",
                        "1.0.5-rc.7+sync.4", "1.0.5-rc.7+sync.5")
    if json.loads(rc3)["version"] == "1.0.5-rc.7+sync.4":
        for revision, previous in (
            ("8bbafc9d0829be2e6637605bfb7dc9762fc9f477", "1.0.5-rc.7"),
            ("8aa61c1b843203856c773ebcfc4ea4c8fbdbe1e1", "1.0.5-rc.7+sync.2"),
        ):
            rehearse(revision, previous, "1.0.5-rc.7+sync.4")
        return
    if json.loads(rc3)["version"] == "1.0.5-rc.7+sync.2":
        return rehearse("8bbafc9d0829be2e6637605bfb7dc9762fc9f477", "1.0.5-rc.7", "1.0.5-rc.7+sync.2")
    if json.loads(rc3)["version"] == "1.0.5-rc.7":
        return rehearse("dc59fe0161b2f69fa9c234e631707a23c0a111ff", "1.0.5-rc.6", "1.0.5-rc.7")
    if json.loads(rc3)["version"] == "1.0.5-rc.6":
        return rehearse("1d719031b86a7bb2762d38a44f221e3eff999ae4", "1.0.5-rc.5", "1.0.5-rc.6")
    if json.loads(rc3)["version"] == "1.0.5-rc.5":
        return rehearse("283b26c3c617b439e348c4b4819df50349a66bad", "1.0.5-rc.4", "1.0.5-rc.5")
    if json.loads(rc3)["version"] == "1.0.5-rc.4":
        rehearse("04150230caa0ce3735ae73f0a47180d7e919476d", "1.0.5-rc.2", "1.0.5-rc.4")
        return rehearse(
            "495ecb1f6b129857f6afbb0d10d79cb1246ab0e7", "1.0.5-rc.3", "1.0.5-rc.4"
        )
    if json.loads(rc3)["version"] == "1.0.5-rc.3":
        return rehearse(
            "04150230caa0ce3735ae73f0a47180d7e919476d", "1.0.5-rc.2", "1.0.5-rc.3"
        )
    assert not git("diff", "--name-only", BASE, "HEAD", "--", "www/bm7-console")
    rehearse(BASE, "1.0.5-rc.1", "1.0.5-rc.2")


def rehearse(base, expected_old, expected_new):
    with TemporaryDirectory() as directory:
        root = Path(directory)
        package = root / "custom_components" / "bm7"
        for name in ("ha_loader_probe.py", "ha_storage_probe.py"):
            shutil.copyfile(ROOT / "audit" / name, root / name)
        subprocess.run(
            [
                "git",
                "archive",
                "--format=tar",
                base,
                "custom_components/bm7",
                "-o",
                str(root / "rc1.tar"),
            ],
            cwd=ROOT,
            check=True,
        )
        shutil.unpack_archive(root / "rc1.tar", root)
        original = json.loads((package / "manifest.json").read_text())["version"]
        candidate = build(root)["version"]
        assert original == expected_old and candidate == expected_new
        if candidate in ("1.0.5-rc.7+sync.2", "1.0.5-rc.7+sync.4", "1.0.5-rc.7+sync.5"):
            # Pinned maintenance build. SemVer metadata has no upgrade precedence.
            assert original.split("+")[0] == candidate.split("+")[0]
            assert AwesomeVersion(candidate) < AwesomeVersion("1.0.5-rc.8")
        else:
            assert AwesomeVersion(original) < AwesomeVersion(candidate)
        for version in (original, candidate):
            if version == candidate:
                package.rename(root / "rc1")
                with ZipFile(root / "bm7.zip") as archive:
                    archive.extractall(package)
            subprocess.run(
                [sys.executable, "-I", "-B", "-c", CHECK, version], cwd=root, check=True
            )


if __name__ == "__main__":
    main()
