"""Compare simulated HA requests with the audited Android mode-1 decision tree.

Usage: python audit/rc7_sync_compare.py PRIVATE_EVIDENCE_ROOT
The DEX stays private. Reuse the hash-checked routing model and DEX operands.
The projection ends at the crank request, skip or trip handoff.
"""
import asyncio
import json
import subprocess
import sys
from unittest.mock import patch
from datetime import timedelta
from itertools import product
from pathlib import Path

from event_sequence_probe import Device
from event_parser_probe import CHARGE, parse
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
    dao = "com/dc/bm7_tracker/db/dao/HistoryDao"
    d.call(0x1C4378, 0x208, "java/util/ArrayList", "add")
    d.call(0x1C4378, 0x53F, dao, "replaceAll")
    d.call(second, 0x16, dao, "getLatestHisTime")
    op, ref = d.ins(0x40D68C, 0xD)
    assert op & 255 == 0x1A
    assert d.string(ref) == "SELECT max (CAST(timeline AS LONG)) AS timeline FROM History WHERE mac =?"
    d.call(second, 0x1A, "java/lang/Math", "max")
    assert d.ins(second, 0x7C, "HI")[1] == 120000
    assert d.ins(second, 0x81) == (0xBD8, 0xA0B)
    assert d.ins(second, 0x83, "HI")[1] == 51840
    d.call(second, 0xA0, "rx", "f")
    assert d.field(d.ins(0x1C5F70, 0x1D3)[1])[2] == "CMD_START_DATA"


def check_preview(d):
    """Compare actual frontend progression with the three DEX timer observers."""
    program = """
      import {chargingPreview} from './www/bm7-console/session.mjs';
      const flow = chargingPreview();
      const steps = [];
      for (let page = 1; page <= 3; page++) {
        const before = flow.tick();
        const countdown = [flow.tap().remaining];
        for (let n = 0; n < 6; n++) countdown.push(flow.tick().remaining);
        steps.push([before.step, before.remaining, countdown]);
      }
      console.log(JSON.stringify([steps, flow.snapshot().step]));
    """
    output = subprocess.check_output(
        ["node", "--input-type=module", "-e", program],
        cwd=Path(__file__).resolve().parents[1], text=True,
    )
    steps, end = json.loads(output)
    device = Device(d, None, "fixture")
    device.connect()
    device.start_test()
    for page, remaining, countdown in steps:
        assert remaining is None and page == device.page
        assert countdown == device.tap_and_tick()
    assert device.page is None and end == 4
    print("PASS three TG2 stage transitions and 21 DEX countdown values")


async def compare(root):
    d = Code(root, "classes.dex")
    check_operands(d)
    check_preview(d)
    device = Device(d, None, "fixture")
    for status, idle, load, ripple in [(1, 1383, 1350, 3), (2, 1520, 1580, 42), (3, 1199, 1240, 201)]:
        packet = f"D1550403{status:02X}{idle:04X}{load:04X}{ripple:04X}"
        android = parse(d, CHARGE, packet)
        link = Link(("d1550401", "d1550402", packet, *ZERO))
        await link.cycle()
        assert link.commands == [10, "crank"]
        saved, = link.manager.test_archive.values()
        decoded = saved["decoded"]
        assert decoded["status_raw"] == android["status"]
        assert decoded["no_load_v"] == round(android["noloadVolt"], 2)
        assert decoded["load_v"] == round(android["loadVolt"], 2)
        assert decoded["ripple_mv"] == android["rippleVolt"]
    print("PASS three DEX final-response comparisons, zero charging requests")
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
        with patch("advanced_toolkit.manager.datetime", wraps=type(NOW)) as clock:
            clock.now.return_value = NOW
            await link.cycle()
        assert link.commands == apk, (link.commands, apk)
        print("MATCH", "model", apk, "HA", link.commands)
    for count, chart, trip in product((0, 2), (False, True), (False, True)):
        device.connect()
        result = device.synchronize(0, True, count, chart, trip)
        assert sync.after_preflight(count, NOW, chart=chart, trip=trip)[1] == result
        assert result == ("skip" if count and chart else "trip" if trip else "crank")
    # Prior v takes precedence even on the direct empty branch, where e
    # was never copied. Exercise the existing exit model with retained flags.
    assert sync.after_preflight(0, NOW, suppress=True, trip=True)[1] == device.history_exit(True, True) == "skip"
    assert sync.after_preflight(0, NOW, suppress=True)[1] == device.history_exit(True, False) == "skip"
    print("8 fresh-state and 2 retained-state Android model outcomes checked")
    print("Chart and trip states tested in the planner only. HA calendar browsing stays local.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    asyncio.run(compare(Path(sys.argv[1])))
