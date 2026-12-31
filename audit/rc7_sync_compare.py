"""Compare simulated HA requests with the audited Android mode-1 decision tree.

Usage: python audit/rc7_sync_compare.py PRIVATE_EVIDENCE_ROOT
The DEX stays private. Reuse the hash-checked routing model and DEX operands.
The projection ends at the crank request, skip or trip handoff.
"""
import asyncio
import sys
from datetime import timedelta
from itertools import product
from pathlib import Path

from event_sequence_probe import Device
from vendor_dispatch_probe import Code

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_rc7_sync import Link, POSITIVE, ZERO, NOW, REFERENCE, sync
from advanced_toolkit.reconcile import merge_ordinary


def check_operands(d):
    dispatch, second = 0x19A258, 0x1C5D78
    assert d.ins(dispatch, 0x584) == (0x3D, 0x25)
    d.call(dispatch, 0x5A9, "bg", "k")
    assert d.field(d.ins(second, 2)[1]) == ("Lbg;", "Z", "i")
    assert d.ins(second, 4) == (0x138, 12)
    assert d.ins(second, 15, "H")[0] == 0xE
    assert d.field(d.ins(second, 16)[1]) == ("Lbg;", "Z", "v")
    d.call(second, 0x1A, "java/lang/Math", "max")
    assert d.ins(second, 0x7C, "HI")[1] == 120000
    assert d.ins(second, 0x81) == (0xBD8, 0xA0B)
    assert d.ins(second, 0x83, "HI")[1] == 51840
    d.call(second, 0xA0, "rx", "f")
    assert d.field(d.ins(0x1C5F70, 0x1D3)[1])[2] == "CMD_START_DATA"


async def compare(root):
    d = Code(root, "classes.dex")
    check_operands(d)
    device = Device(d, None, "fixture")
    # No real BLE. Compare only the ordinary initialized background path.
    # HA has no chart/trip state inputs to its scheduler.
    for frames, minutes, expected in [
        (ZERO, None, [10, "crank"]),
        (POSITIVE, None, [10, 51840, "crank"]),
        (POSITIVE, 30, [10, 25, "crank"]),
        (POSITIVE, 0, [10, 10, "crank"]),
    ]:
        device.connect()
        count = int(frames[0][-4:], 16)
        route = device.synchronize(0, True, count)
        apk = [10]
        latest = None
        if count:
            latest = None if minutes is None else REFERENCE - timedelta(minutes=minutes)
            apk.append(sync.plan_history(NOW, latest, cap=51840)["requested_count"])
        apk.append(route)
        assert apk == expected
        link = Link(frames)
        if latest is not None:
            seed = Link(POSITIVE)
            await seed.cycle()
            result = merge_ordinary(
                {}, seed.manager.latest["history"]["capture"], latest,
                reference_source="offline fixture", nominal_voltage=12,
                battery_type=1, profile_source="fixture",
            )
            link.manager.history_candidate = result["records"]
            assert max(link.manager.history_candidate) == latest.isoformat()
        await link.cycle()
        assert link.commands == [10, "crank"]
        print("MATCH" if apk == link.commands else "GAP", "model", apk, "HA", link.commands)
    for count, chart, trip in product((0, 2), (False, True), (False, True)):
        device.connect()
        result = device.synchronize(0, True, count, chart, trip)
        assert result == ("skip" if count and chart else "trip" if trip else "crank")
    # Prior v takes precedence even on the direct empty branch, where e
    # was never copied. Exercise the existing exit model with retained flags.
    assert device.history_exit(True, True) == "skip"
    assert device.history_exit(True, False) == "skip"
    print("8 fresh-state and 2 retained-state Android model outcomes checked")
    print("HA scheduler has no chart or trip predicates. No parity credit for these cases.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    asyncio.run(compare(Path(sys.argv[1])))
