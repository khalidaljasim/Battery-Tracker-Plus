"""Offline RC6 event projection boundaries and optional pinned Android labels."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "custom_components/bm7"))
from advanced_toolkit.presentation import event_display


def android(files):
    from androguard.core.axml import ARSCParser
    from loguru import logger
    from vendor_dispatch_probe import Code

    logger.disable("androguard")
    data = (files / "apk-audit/resources.arsc").read_bytes()
    hashes = json.loads((ROOT / "COVERAGE.json").read_text())["expected_hashes"]
    assert hashlib.sha256(data).hexdigest() == hashes["resources.arsc"]
    resources = ARSCParser(data)
    dex = Code(files, "classes.dex")
    for store, read, label, expected in (
        (0x37, 0x11B, 0x12C, "Idle charging voltage"),
        (0x49, 0x227, 0x22D, "High-speed charging voltage"),
        (0x5A, 0x335, 0x328, "Diode ripple voltage"),
    ):
        assert dex.ins(0x1C3E68, store)[1] == dex.ins(0x296C1C, read)[1]
        op, rid = dex.ins(0x296C1C, label, "HI")
        assert op & 255 == 0x14
        assert any(
            c.is_default() and v.startswith(expected)
            for c, v in resources.get_resolved_res_configs(rid)
        )
    assert dex.ins(0x1C3E68, 0x70)[1] == dex.ins(0x296C1C, 0x13)[1]
    print("Three Android charging labels and captured type passed")


def check():
    for volts, kind, crank, charge in (
        (12, 1, 9.6, 13.5),
        (12, 2, 8, 13),
        (24, 1, 19.2, 27),
        (24, 2, 16, 26),
    ):
        ctx = {"nominal_voltage": volts, "battery_type": kind}
        for name, low, high, key in (
            ("cranking", crank, volts * 4 / 3, "voltage_v"),
            ("charging_stage_3", charge, volts * 14.7 / 12, "no_load_v"),
        ):
            for value, band in (
                (low - 0.01, "low"),
                (low, "normal"),
                (high - 0.01, "normal"),
                (high, "high"),
            ):
                data = dict(voltage_v=value, no_load_v=value, load_v=value, ripple_mv=3)
                row = {
                    "kind": name,
                    "decoded_summary": data,
                    "profile_context": {"settings": ctx},
                }
                g = event_display(row)["gauges"]
                assert g[key]["band"] == band
                if name != "cranking":
                    assert (
                        g["load_v"]["band"] == band
                        and g["ripple_mv"]["band"] == "normal"
                    )
                for unsupported in (
                    {},
                    {**ctx, "scene": 7},
                    {**ctx, "nominal_voltage": 6},
                ):
                    row["profile_context"] = {"settings": unsupported}
                    assert key not in event_display(row)["gauges"]
    print("32 profile/voltage boundaries and missing, storage, 6 V guards passed")


if __name__ == "__main__":
    check()
    if len(sys.argv) > 1:
        android(Path(sys.argv[1]))
