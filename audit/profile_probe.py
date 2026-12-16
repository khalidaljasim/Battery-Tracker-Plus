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

catalog = runpy.run_path(
    str(stage / "custom_components/bm7/advanced_toolkit/app_catalog.py")
)
scenes = {6: (1, 6, 7, 8), 12: (2, 1, 3, 7, 8), 24: (3, 4, 5, 7, 8)}
assert catalog["SCENES_BY_VOLTAGE"] == scenes
profiles = {(1, 1, 1), (1, 2, 1), (1, 3, 1), (1, 3, 2), (2, 1, 1), (2, 2, 1), (2, 2, 2)}
accepted = 0
for voltage, kind, lead, soc, scene in product(
    scenes, (1, 2), (1, 2, 3), (1, 2), range(1, 9)
):
    expected = scene in scenes[voltage] and (kind, lead, soc) in profiles
    try:
        catalog["validate_profile"](voltage, kind, lead, soc, scene)
    except ValueError:
        assert not expected, (voltage, kind, lead, soc, scene)
    else:
        assert expected, (voltage, kind, lead, soc, scene)
        accepted += 1
assert accepted == 98
for voltage, pc, low, high in [(6, 0xC6, 4, 8), (12, 0x1E, 10, 15), (24, 0x72, 20, 30)]:
    values = list(catalog["CURVE_DEFAULTS"][voltage])
    assert len(values) == 11
    for value in values:
        start = 0x417E60 + 16 + 2 * pc
        opcode = dex[start]
        assert opcode in (0x14, 0x15)
        bits = (
            dex[start + 2 : start + 6]
            if opcode == 0x14
            else bytes(2) + dex[start + 2 : start + 4]
        )
        assert bits == struct.pack("<f", value), (voltage, pc, value)
        pc += 7 if opcode == 0x14 else 6
    validate = catalog["validate_curve"]
    assert validate(voltage, values) == values
    boundary = [high, *values[1:-1], low]
    assert validate(voltage, boundary) == boundary
    for bad in (
        values[:-1],
        [high + 0.01, *values[1:]],
        [*values[:-1], low - 0.01],
        [values[1], *values[1:]],
        [values[0] + 0.001, *values[1:]],
    ):
        try:
            validate(voltage, bad)
        except ValueError:
            continue
        raise AssertionError((voltage, bad))
print(
    "98 offered combinations, 190 exclusions, 33 reset values and 21 curve cases passed"
)
