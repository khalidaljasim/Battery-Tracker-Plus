"""Check ApiStores implementation metadata and Android crank display on pinned files."""

import re
import sys
from pathlib import Path

from vendor_contract_probe import API, ROOT
from vendor_dispatch_probe import Code


def service(dexes):
    # Only interface lists and the target class_data, never unrelated method bodies.
    declarations = set()
    for dex in dexes:
        types = [i for i in range(dex.word(64)) if dex.typename(i) == API]
        if not types:
            continue
        (target,) = types
        for i in range(dex.word(96)):
            base = dex.word(100) + 32 * i
            interfaces = dex.word(base + 12)
            if interfaces:
                assert target not in dex.read(
                    interfaces + 4, "H" * dex.word(interfaces)
                )
            if dex.word(base) != target:
                continue
            assert dex.word(base + 4) & 0x200
            pos = dex.word(base + 24)
            for expected in (0, 0, 0, 37):
                pos, count = dex.leb(pos)
                assert count == expected
            mid = 0
            for _ in range(count):
                pos, delta = dex.leb(pos)
                mid += delta
                pos, flags = dex.leb(pos)
                pos, offset = dex.leb(pos)
                assert flags & 0x400 and not offset
                assert dex.method(mid)[0] == API and mid not in declarations
                declarations.add(mid)
    pending = {
        int(mid)
        for mid in re.findall(
            r"^\| api-\d+ \| (\d+) \|", (ROOT / "PHASE_3.md").read_text(), re.M
        )
    }
    assert len(declarations) == 37 and len(pending) == 20 and pending < declarations
    print(
        "37 abstract contracts including the 20 unbound IDs. No packaged implementing class."
    )


def chart(d):
    voltage = "com/dc/bm7_tracker/bean/VoltageType"
    for tick, pc in enumerate((0x4B, 0x4D, 0x4F, 0x51, 0x53, 0x47, 0x49)):
        op, index = d.ins(0x41FE68, pc)
        assert op == 0x1A + ((4 + tick) << 8) and d.string(index) == f"{tick}s"
    assert d.ins(0x41FE68, 0x55, "HHH")[::2] == (0x725, 4)
    assert d.ins(0x41FCDC, 0x17) == (0x415, 0x40C0)
    assert d.ins(0x41FCDC, 0x1E) == (0x25C8, 0x15C6)
    d.call(0x42055C, 2, voltage, "getCrankChartYText")
    assert d.field(d.ins(0x4086F8, 0x19)[1])[2] == "Volt24"
    assert d.ins(0x4086F8, 0x1F, "H") == (0x3212,)
    for item, pc in ((0x408AC4, 0x16), (0x408CD0, 0x12)):
        assert d.ins(item, pc - 1, "H") == (0x3812,)
        assert d.ins(item, pc)[0] == 0x8933
    for pcs, ticks in [
        ((22, 12, 28, 32, 36, 40, 44), range(8, 33, 4)),
        ((51, 55, 59, 63, 12, 69, 73), range(0, 19, 3)),
    ]:
        for pc, tick in zip(pcs, ticks, strict=True):
            assert d.string(d.ins(0x408CD0, pc)[1]) == f"{tick}V"
    for pc, name in [
        (0xD, "getCrankMinVolt"),
        (0x21, "getCrankMaxVolt"),
        (0x34, "getCrankVoltagePercentHeight"),
    ]:
        d.call(0x41FD30, pc, voltage, name)
    assert d.ins(0x408824, 0x10, "H") == (0x12C9,)
    for pc in (0x131, 0x158):
        d.call(0x4200A0, pc, "android/graphics/Path", "cubicTo")
    assert d.ins(0x4204F0, 0x23) == (0x116, 2)
    d.call(0x4204F0, 0x26, "android/animation/ValueAnimator", "setDuration")
    print("Android crank axes, cubic paths and animation duration passed.")


if __name__ == "__main__":
    dexes = [Code(Path(sys.argv[1]), name) for name in ("classes.dex", "classes2.dex")]
    service(dexes)
    chart(dexes[0])
