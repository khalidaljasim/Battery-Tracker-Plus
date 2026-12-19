"""Build both manual installation artifacts from a single committed Git revision."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = "custom_components/bm7"
WEB = "www/bm7-console"
ASSETS = {"index.html", "detail.html", "battery.mjs", "battery.css", "session.mjs"}
VERSION_QUERY = re.compile(rb"\?v=[0-9a-f]{16}")
LINKS = {
    "index.html": ["battery.css", "battery.mjs"],
    "detail.html": ["battery.css", "battery.mjs"],
    "battery.mjs": ["session.mjs"],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(files):
    normalized = {
        name: sha(VERSION_QUERY.sub(b"?v=", data)) for name, data in files.items()
    }
    return sha(json.dumps(normalized, sort_keys=True).encode())[:16]


def stamp():
    """Refresh cache references after editing UI code. Never run during release."""
    paths = {name: ROOT / WEB / name for name in ASSETS}
    for name, links in LINKS.items():
        data = paths[name].read_bytes()
        for link in links:
            data = re.sub(
                rb"\./" + re.escape(link.encode()) + rb'(?:\?v=[0-9a-f]{16})?"',
                b"./" + link.encode() + b'?v=0000000000000000"',
                data,
            )
        paths[name].write_bytes(data)
    build = identity({name: p.read_bytes() for name, p in paths.items()})
    for name in LINKS:
        paths[name].write_bytes(
            VERSION_QUERY.sub(b"?v=" + build.encode(), paths[name].read_bytes())
        )
    print(build)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def snapshot(commit, folder):
    tree = commit + ":" + folder
    paths = git("ls-tree", "-r", "--name-only", tree).decode().splitlines()
    return {name: git("show", tree + "/" + name) for name in paths}


def build(output, tag=None):
    revision = git("rev-parse", "HEAD").decode().strip()
    files = snapshot(revision, COMPONENT)
    web = snapshot(revision, WEB)
    version = json.loads(files["manifest.json"])["version"]
    if tag is not None and tag.removeprefix("v") != version:
        raise ValueError("Release tag disagrees with the source version")
    if f'VERSION = "{version}"'.encode() not in files["const.py"].splitlines():
        raise ValueError("Inconsistent version")
    if set(web) != ASSETS or any(
        Path(p).suffix not in {".py", ".yaml", ".json", ".png"} for p in files
    ):
        raise ValueError("Unexpected package contents")
    key = identity(web)
    for page, links in LINKS.items():
        for link in links:
            if web[page].count(f'./{link}?v={key}"'.encode()) != 1:
                raise ValueError(
                    "Stale cache key. Run python audit/build_pair.py --stamp and commit the frontend."
                )
    base = "/local/bm7-console/"
    urls = {"battery-tracker-plus": f"{base}index.html?v={key}"}
    for view, entity in (
        ("ducati", "ducati_panigale_v4_speciale"),
        ("honda", "honda_cbr600rr"),
    ):
        urls["battery-motorcycle-" + view] = (
            f"{base}detail.html?v={key}&entity=sensor.{entity}_poll_outcome"
        )
    meta = {
        "commit": revision,
        "version": version,
        "frontend_build": key,
        "iframe_urls": urls,
        "artifacts": {},
    }
    output.mkdir(parents=True, exist_ok=True)
    for archive, folder, items in (
        ("bm7.zip", COMPONENT, files),
        ("bm7-console.zip", WEB, web),
    ):
        path = output / archive
        with ZipFile(path, "w") as z:
            for name, data in sorted(items.items()):
                info = ZipInfo(name)
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=ZIP_DEFLATED)
        with ZipFile(path) as z:
            if (
                z.testzip()
                or set(z.namelist()) != set(items)
                or any(z.read(n) != v for n, v in items.items())
            ):
                raise ValueError("Package verification failed")
        meta["artifacts"][archive] = {
            "destination": folder,
            "sha256": sha(path.read_bytes()),
            "files": {n: sha(v) for n, v in items.items()},
        }
    (output / "inventory.json").write_text(json.dumps(meta, indent=2) + "\n")
    (output / "SHA256SUMS").write_text(
        "".join(
            f"{sha((output / n).read_bytes())}  {n}\n"
            for n in [*meta["artifacts"], "inventory.json"]
        )
    )
    print(revision, version, key, len(files), len(web))
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stamp", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--tag")
    args = parser.parse_args()
    if args.stamp:
        stamp()
    elif args.output:
        build(args.output, args.tag)
    else:
        parser.error("Use --stamp or --output")
