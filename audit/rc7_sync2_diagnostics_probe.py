"""Replay synthetic sync.2 records with the new supported diagnostics logic."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = "8aa61c1b843203856c773ebcfc4ea4c8fbdbe1e1"
sys.path.insert(0, str(ROOT / "custom_components/bm7"))
from advanced_toolkit.sync_diagnostics import saved_replies

SYNTHETIC = """
import json, sys
sys.path.insert(0, sys.argv[1])
from advanced_toolkit.capture import Capture
from advanced_toolkit.protocol import encrypt_command

def capture(kind, *frames):
    obj = Capture(kind)
    for idx, frame in enumerate(frames):
        obj.feed(encrypt_command(bytes.fromhex(frame)), idx)
    return {"capture": obj.export(), "received_at": "2026-12-31T22:00:00+00:00"}

print(json.dumps([capture("version", "d15501020100"),
                  capture("version", "d15501020101"),
                  capture("cranking", "d15501020100", "d15503ff")]))
"""


def main():
    with tempfile.TemporaryDirectory() as tmp:
        package = Path(tmp) / "sync2.zip"
        subprocess.run(["git", "archive", "--format=zip", "-o", str(package),
                        BASE, "custom_components/bm7"], cwd=ROOT, check=True)
        with ZipFile(package) as source:
            source.extractall(tmp)
        data = json.loads(subprocess.check_output(
            [sys.executable, "-I", "-B", "-c", SYNTHETIC,
             str(Path(tmp) / "custom_components/bm7")], cwd=tmp))
    summary = saved_replies(*data)
    assert summary["cached_version"]["byte_5"] == "zero"
    assert summary["latest_version"]["byte_5"] == "nonzero"
    assert summary["latest_crank"]["state"] == "empty_header_ff"
    assert summary["latest_crank"]["frames"] == 2
    assert summary["same_session"] == "unknown"
    assert "hex" not in json.dumps(summary)
    print("PASS sync.2 synthetic stored captures replayed without linking sessions")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main()
