"""Pinned APK address selection and voltage display paths."""

import json
import sys
from collections import Counter
from pathlib import Path

from event_scope_probe import FRAGMENTS
from static_progress import digest
from vendor_dispatch_probe import Code

ROOT = Path(__file__).parent
BODIES = {
    i: "curve"
    for i in (
        0x422418,
        0x4232F8,
        0x4220D0,
        0x422A90,
        0x4088AC,
        0x408888,
        0x42214C,
        0x422358,
    )
}
ADDRESS = {0x1F7728, 0x1F77A8, 0x1F796C, 0x1F7A44, 0x1F7C8C, 0x2AFB50}


def checks(d):
    d.call(0x42214C, 0x17, "android/view/SurfaceHolder", "addCallback")
    assert d.ins(0x42214C, 0x8F) == (0x6812, 0x8823)
    for pc in (0x22, 0x3F, 0x51):
        d.call(0x422358, pc, "android/graphics/Canvas", "drawText")
    assert d.ins(0x422358, 0x1D, "H")[0] == 0x65C6
    assert d.ins(0x422358, 0x3A, "H")[0] == 0x56C7
    table = "java/util/HashMap"
    for item, pc in [(0x1F7728, 0), (0x1F796C, 0), (0x1F7A44, 0x60), (0x1F7C8C, 2)]:
        op, index = d.ins(item, pc)
        assert op & 255 == 0x62 and index == d.ins(0x1F7728, 0)[1]
    d.call(0x1F7728, 2, table, "get")
    d.call(0x1F77A8, 9, "rx", "d")
    d.call(0x1F77A8, 0x2D, "nf", "g")
    d.call(0x1C5F70, 0x1D8, "rx", "f")
    d.call(0x1F796C, 0x2B, "nf", "b")
    d.call(0x1F796C, 0x37, table, "clear")
    d.call(0x1F7A44, 0xE4, "nf", "b")
    d.call(0x1F7A44, 0xE7, table, "remove")
    d.call(0x1F7A44, 0x116, table, "put")
    d.call(0x1F7C8C, 4, table, "containsKey")
    d.call(0x1F7C8C, 0xE, "lv1", "p")
    d.call(0x2AFB50, 6, "android/bluetooth/BluetoothAdapter", "isEnabled")
    for pc in (10, 0x1D):
        d.call(0x1F7C8C, pc, "nf", "b")
    d.call(0x1F7C8C, 0x21, table, "put")
    assert d.ins(0x1F7C8C, 0x12) == (0x239, 15)
    assert d.ins(0x409198, 0xB2)[1] == d.ins(0x1C19B0, 0x18)[1]
    assert d.string(d.ins(0x422418, 49)[1]) == "HH:mm"
    assert d.ins(0x422418, 0x3D, "HI") == (0x717, 60000)
    for pc in (0x17C, 0x192, 0x1A3):
        d.call(0x422418, pc, "android/view/SurfaceHolder", "unlockCanvasAndPost")
    for item, starts, lines, ends in [
        (0x422418, [0x99, 0xC0], [0xE6, 0x10D, 0x13A, 0x15D], [0x162]),
        (
            0x4232F8,
            [0x4E, 0x15A, 0x266, 0x386],
            [0x95, 0x1A1, 0x2AD, 0x3CD],
            [0xFD, 0x209, 0x315, 0x435],
        ),
    ]:
        for sites, name in [(starts, "moveTo"), (lines, "lineTo"), (ends, "close")]:
            for pc in sites:
                d.call(item, pc, "android/graphics/Path", name)
    typ = "com/dc/bm7_tracker/bean/VoltageType"
    for item in (0x4220D0, 0x422A90):
        assert d.ins(item, 0x12) == (0x215, 0x4080)
        d.call(item, 0x17, typ, "getVoltagePercentHeight")
    d.call(0x408888, 0, typ, "getChartY")
    assert d.ins(0x408888, 4, "HHHHH") == (0x12, 0x144, 1, 0x1182, 0x10F)
    d.call(0x4088AC, 0, typ, "getChartY")
    assert d.ins(0x4088AC, 0x42) == (0x07C9, 0x67C6)


def reconcile(root):
    from named_methods_probe import simple

    ds = {n: Code(root, n) for n in ("classes.dex", "classes2.dex")}
    checks(ds["classes.dex"])
    coverage = json.loads((ROOT / "COVERAGE.json").read_text())["static_score_v1"]
    ids = set()
    linked = {}
    with (root / "AG_Master_Audit/method_evidence.jsonl").open() as f:
        for r in map(json.loads, f):
            if r["scope"] == "named_application":
                continue
            key = r["id"]
            assert key not in ids
            ids.add(key)
            d = ds[r["dex"]]
            off = int(r["offset"], 16)
            reason = simple(d, off)
            if r["dex"] == "classes.dex" and off in ADDRESS:
                reason = "address lifecycle"
            elif r["class"] in FRAGMENTS:
                reason = "event UI"
            if reason:
                assert d.method(int(key.rsplit("-", 1)[1])) == (r["class"], r["method"])
                linked[key] = {
                    "disposition": "reviewed",
                    "reason": reason,
                    "evidence": "ADDRESS_RENDER.md",
                }
    assert digest(ids) == coverage["other_ids_sha256"]
    print(len(ids), len(linked), Counter(v["reason"] for v in linked.values()))
    if "--emit" in sys.argv:
        print(json.dumps(linked))
    else:
        assert linked == coverage["other_linked"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    reconcile(Path(sys.argv[1]))
