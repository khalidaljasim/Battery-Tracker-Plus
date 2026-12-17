"""Run four pinned DEX arithmetic methods with synthetic fields, without Android."""

import hashlib
import json
import struct
import sys
from pathlib import Path

source, stage = map(Path, sys.argv[1:])
dex = (source / "apk-audit/classes.dex").read_bytes()
assert (
    hashlib.sha256(dex).hexdigest()
    == json.loads(Path(__file__).with_name("COVERAGE.json").read_text())[
        "expected_hashes"
    ]["classes.dex"]
)
sys.path.insert(0, str(stage / "custom_components/bm7"))
from advanced_toolkit import history, presentation


def f(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def run(item, x, *args):
    n, m = struct.unpack_from("<HH", dex, item)
    assert len(args) == m - 1
    r = [0] * (n - m) + [f(x), *map(f, args)]
    pc = item + 16
    for _ in range(64):
        op, b = dex[pc : pc + 2]
        a, c = b & 15, b >> 4
        pc += 2
        if op == 0x52:  # first field is supplied as x
            assert pc == item + 18
            r[a] = r[c]
            pc += 2
        elif op in (0x14, 0x15, 0x18, 0x19):
            size = 4 if op < 0x18 else 8
            used = 2 if op in (0x15, 0x19) else size
            r[b] = struct.unpack(
                "<f" if size == 4 else "<d", bytes(size - used) + dex[pc : pc + used]
            )[0]
            pc += used
        elif op == 0x2E:
            i, j = dex[pc : pc + 2]
            r[b] = (r[i] > r[j]) - (r[i] < r[j])
            pc += 2
        elif op in (0x3B, 0x3C):
            jump = struct.unpack_from("<h", dex, pc)[0]
            pc += 2 * jump - 2 if (r[b] >= 0 if op == 0x3B else r[b] > 0) else 2
        elif op == 0x28:
            pc += 2 * (b if b < 128 else b - 256) - 2
        elif op == 0x89:
            r[a] = r[c]
        elif op in (0x8A, 0x87):
            r[a] = int(r[c])
        elif op in (0xC6, 0xC7, 0xC8, 0xC9, 0xCB, 0xCD):
            u, v = r[a], r[c]
            val = (
                u + v
                if op in (0xC6, 0xCB)
                else u - v
                if op == 0xC7
                else u / v
                if op == 0xC9
                else u * v
            )
            r[a] = f(val) if op <= 0xC9 else val
        elif op == 0x71:
            assert item == 0x41291C and pc == item + 16 + 2 * 0x28
            # Llj.a 1cca44
            result = f(f(f(r[4] - r[0]) * r[3]) + r[1])
            pc += 4
        elif op == 0x0A:
            r[b] = result
        elif op == 0x0F:
            return r[b]
        else:
            raise ValueError(hex(op), hex(pc - 2))
    raise ValueError("unexpected control flow")


count = 0
for nominal in (12, 24):
    for kind in (1, 2):
        charge, crank = presentation.thresholds(nominal, kind)
        scale = nominal // 12
        assert charge == tuple(v * scale for v in (13.5 if kind == 1 else 13, 14.7, 16))
        assert crank == ((9.6 if kind == 1 else 8) * scale, 16 * scale)
        for item, limits in [(0x412848, charge), (0x4128BC, charge), (0x412B44, crank)]:
            for i in range(3301):
                x = i / 100
                expected = run(item, x, *limits)
                actual = (
                    presentation.crank_gauge(x, limits)
                    if item == 0x412B44
                    else presentation.charge_gauge(x, limits, loaded=item == 0x412848)
                )
                assert actual["raw_progress_candidate"] == expected, (
                    hex(item),
                    x,
                    actual,
                    expected,
                )
                assert actual["display_progress_candidate"] == min(100, expected)
                count += 1
for x in range(65536):
    expected = run(0x41291C, x)
    actual = presentation.ripple_progress(x)
    assert actual == {
        "raw_progress": expected,
        "display_progress": min(100, expected),
        "raw_above_80": expected > 80,
    }, (x, actual, expected)
print(count, "voltage and 65536 ripple comparisons passed")
raw = bytes.fromhex("d155030103e8006400000001 fffffe 0003e8000000 fffefe")
decoded = history.decode_crank_transfer(raw)
assert decoded["apk_curve_voltage_candidate_v"] == [10, 0, 0]
chart = presentation.assessment(12, 1, crank=decoded)["cranking"]["curve_voltage_v"]
print(
    "Three-zero sample, expected persisted [10,0,0], chart [10,0], staged chart", chart
)
for values in (
    [1000, 1100],
    [0, 1000],
    [0, 1000, 0, 1100],
    [0, 1000, 0, 0],
    [0, 0, 0, 0],
):
    packed = bytes.fromhex("".join(f"{v:03x}" for v in values))
    sample = history.decode_crank_transfer(raw[:15] + packed + raw[-3:])
    stored = [v / 100 for v in values]
    if 0 in stored:
        stored.remove(0)
    expected = list(stored)
    if 0 in expected:
        expected.remove(0)
    for _ in range(2):
        assert (
            presentation.assessment(12, 1, crank=sample)["cranking"]["curve_voltage_v"]
            == expected
        )
        assert sample["apk_curve_voltage_candidate_v"] == stored
        assert sample["curve_samples_raw"] == values
sys.exit(chart != [10, 0])
