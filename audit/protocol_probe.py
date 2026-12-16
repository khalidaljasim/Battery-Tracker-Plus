"""Offline synthetic checks against private DEX and the staged candidate."""

import runpy
import sys
from pathlib import Path

from Crypto.Cipher import AES

src, stage = map(Path, sys.argv[1:])
p = runpy.run_path(str(stage / "custom_components/bm7/advanced_toolkit/protocol.py"))
dex = (src / "apk-audit/classes.dex").read_bytes()
offset = 0x220378 + 16 + 2 * 0x46 + 8
key = dex[offset : offset + 16]
frames = []
plain = []
for cmd in [
    "d15507",
    "d1550500000000000a",
    "d1550901020304",
    "d1550801",
    "443135353046",
]:
    data = bytes.fromhex(cmd)
    padded = data.ljust(16, b"\0")
    expected = AES.new(key, AES.MODE_CBC, bytes(16)).encrypt(padded)
    assert p["encrypt_command"](data) == expected
    frames.append(expected)
    plain.append(padded)
assert p["decrypt_notification"](b"".join(frames)) == b"".join(plain)
for n in [1, 10, 255, 256, 51840]:
    assert p["history_request"](n) == bytes.fromhex("d15505000000") + n.to_bytes(
        3, "big"
    )
for n in (0, 1, 15, 17, 31, 33):
    try:
        p["decrypt_notification"](bytes(n))
    except ValueError:
        continue
    raise AssertionError(n)
for a, b in [(2, 7), (7, 2), (8, 8), (0, 65535)]:
    packet = (
        bytes.fromhex("d155070114023204e2")
        + a.to_bytes(2, "big")
        + b.to_bytes(2, "big")
        + bytes(3)
    )
    r = p["telemetry"](packet)
    assert (r["temperature_c"], r["status_raw"], r["soc_percent"], r["voltage_v"]) == (
        -20,
        2,
        50,
        12.5,
    )
    assert (r["motion_a_raw"], r["motion_b_raw"], r["rapid_acce"], r["rapid_dece"]) == (
        a,
        b,
        max(a, b),
        min(a, b),
    )
r = p["charge_result"](bytes.fromhex("d155040301051405780032"))
assert (r["status_raw"], r["no_load_v"], r["load_v"], r["ripple_raw"]) == (
    1,
    13,
    14,
    50,
)
print("All offline encryption, framing, telemetry and charge comparisons passed")
