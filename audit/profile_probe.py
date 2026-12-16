"""Offline comparison of supported profile settings and DEX float tables."""

import runpy
import struct
import sys
from itertools import product
from pathlib import Path

source, stage = map(Path, sys.argv[1:])
dex = (source / "apk-audit/classes.dex").read_bytes()
module = runpy.run_path(
    str(stage / "custom_components/bm7/advanced_toolkit/apk_parity.py")
)
for voltage, pc in [(6, 0xBD), (12, 0x15), (24, 0x69)]:
    for value in module["_DEFAULTS"][voltage]:
        start = 0x4120BC + 16 + 2 * pc
        op = dex[start]
        assert op in (0x14, 0x15)
        bits = (
            dex[start + 2 : start + 6]
            if op == 0x14
            else bytes(2) + dex[start + 2 : start + 4]
        )
        assert bits == struct.pack("<f", value), (voltage, pc, value)
        pc += 7 if op == 0x14 else 6
count = 0
for volts, kind, lead, soc, scene in product(
    (6, 12, 24), (1, 2), (1, 2, 3), (1, 2), range(1, 9)
):
    table = ((1, 1), (2, 2), (3, 4)) if kind == 1 else ((5, 5), (6, 7), (6, 7))
    low = table[lead - 1][soc - 1] + 7 * (scene == 7)
    assert (
        module["profile_byte"](volts, kind, lead, soc, scene)
        == {6: 16, 12: 32, 24: 48}[volts] + low
    )
    count += 1
print(count, "synthetic profiles and 33 float constants matched")
