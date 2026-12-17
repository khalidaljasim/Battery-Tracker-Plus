"""Compare daily upload status and staged low-voltage warning on synthetic rows."""

import hashlib
import json
import runpy
import struct
import sys
from pathlib import Path

root, stage = map(Path, sys.argv[1:])
dex = (root / "apk-audit/classes.dex").read_bytes()
assert (
    hashlib.sha256(dex).hexdigest()
    == json.loads(Path(__file__).with_name("COVERAGE.json").read_text())[
        "expected_hashes"
    ]["classes.dex"]
)
view = runpy.run_path(
    str(stage / "custom_components/bm7/advanced_toolkit/history_view.py")
)
for kind, pcs in [(1, (0x4D, 0x3C, 0x28)), (2, (0x56, 0x18, 0x31))]:
    for volts, pc in zip((6, 12, 24), pcs, strict=True):
        addr = 0x2AF9A4 + 16 + pc * 2
        assert dex[addr] in (0x14, 0x15)
        bits = (
            dex[addr + 2 : addr + 6]
            if dex[addr] == 0x14
            else bytes(2) + dex[addr + 2 : addr + 4]
        )
        cutoff = view["THRESHOLDS"][kind][volts]
        assert struct.pack("<f", cutoff) == bits

        def classify(delta, temp, kind=kind, volts=volts, cutoff=cutoff):
            return view["classify"](
                {
                    "kind": "measurement",
                    "flags": 0,
                    "voltage_v": cutoff + delta,
                    "temperature_c": temp,
                    "historical_profile_context": {
                        "nominal_voltage": volts,
                        "battery_type": kind,
                        "source": "explicit",
                    },
                }
            )

        for offsets, expected in [
            ((-0.1,), (False, True)),
            ((0,), (True, False)),
            ((0.1,), (True, False)),
            ((-0.1, 0.1), (True, True)),
        ]:
            rows = [classify(x, 100) for x in offsets]
            actual = (
                any(x >= 0 for x in offsets),
                view["aggregate_flags"]([r["low_voltage_candidate"] for r in rows]),
            )
            assert actual == expected, (kind, volts, actual)
            samples = {
                f"2025-01-01T00:0{i}:00+00:00": {
                    "kind": "measurement",
                    "flags": 0,
                    "temperature_c": 100,
                    "voltage_v": cutoff + delta,
                    "historical_profile_context": {
                        "nominal_voltage": volts,
                        "battery_type": kind,
                        "source": "explicit",
                    },
                }
                for i, delta in enumerate(offsets)
            }
            days = view["view"](samples, month="2025-01", timezone_name="UTC")["days"]
            assert (
                days[0]["apk_battery_vol_status"],
                days[0]["low_voltage_candidate"],
            ) == expected
            assert days[1]["apk_battery_vol_status"] is None
            assert all(r["high_temperature_candidate"] is False for r in rows)
        assert classify(0, 101)["high_temperature_candidate"] is True
assert (
    view["classify"]({"kind": "measurement", "flags": 0, "voltage_v": 12})[
        "apk_battery_vol_status"
    ]
    is None
)
print(
    "24 daily comparisons passed. 18 differ by definition. All six temperature boundary pairs passed."
)
