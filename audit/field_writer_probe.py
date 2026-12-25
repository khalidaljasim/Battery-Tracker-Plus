"""Check a writer per reflected field against the existing indexed invocation set."""

import sys
from pathlib import Path
import reflect_boundary_probe
import event_dispatch_probe
from vendor_dispatch_probe import Code

# Code items and store PCs in the two pinned DEX files.
STORES = {
    0x1528BC: [0xB],
    0x1544F0: [0x17, 0x2E, 0x3C],
    0x1D6480: [0x5],
    0x1FCB64: [0x4A],
    0x1FE4DC: [0x14, 0x26, 0x35],
    0x222278: [0x49],
    0x233200: [0x23],
    0x245228: [0x16, 0x24],
    0x25701C: [0x16],
    0x2592E8: [0x3, 0x5, 0x7],
    0x26D63C: [0x35],
    0x299238: [0x5C],
    0x2A8F5C: [0x51],
    0x2A92DC: [0x4D],
    0x2A98EC: [0x56, 0x58, 0x5A, 0x5C],
    0x2B6D9C: [0xF],
    0x2C2C38: [0xA],
    0x3AD0D4: [0x23E],
    0x45B054: [0x19, 0x25, 0x2F, 0x3D, 0x4B, 0x5B, 0x75, 0x89],
    0x541548: [0x0],
    0x541B58: [0x0],
    0x544DCC: [0x4],
    0x548C78: [0xC, 0x14, 0x22, 0x2A],
    0x5A174C: [0x16],
    0x5ADC00: [0x12],
    0x5B7450: [0xD, 0x1F, 0x2B],
    0x2D705C: [0x1E, 0x29, 0x3A],
}


def check(root):
    sites = reflect_boundary_probe.main(root)
    event_dispatch_probe.check(root)
    dex = {name: Code(root, name) for name in ("classes.dex", "classes2.dex")}
    seen = set()
    for item, pcs in STORES.items():
        name = "classes2.dex" if item in (0x1528BC, 0x1544F0) else "classes.dex"
        d = dex[name]
        for pc in pcs:
            op, index = d.ins(item, pc)
            assert op & 255 in (0x5B, 0x69)
            owner, _, field = d.field(index)
            key = name, owner, field
            assert key in sites
            assert (key in seen) == (item == 0x2D705C and owner == "Ltx0;")
            seen.add(key)
    assert set(sites) - seen == {
        ("classes.dex", "L" + event_dispatch_probe.BUS + "$BusInfo;", "method")
    }
    assert len(seen) == 48 and sum(sites[k] for k in seen) == 60
    d = dex["classes.dex"]
    for item, pc, label in [
        (0x2D705C, 0x18, "doBeforeTextChanged"),
        (0x2D705C, 0x23, "doAfterTextChanged"),
        (0x2D705C, 0x2E, "ensureImeVisible"),
        (0x1B16A0, 0x4E, "getModule"),
        (0x1B16A0, 0x62, "getDescriptor"),
        (0x1B16A0, 0x76, "name"),
    ]:
        op, index = d.ins(item, pc)
        assert op & 255 == 0x1A and d.string(index) == label
    d.call(0x1B16A0, 0x7E, "tx0", "<init>")
    d.call(0x1D64A8, 0x71, "java/lang/reflect/Method", "getAnnotation")
    d.call(0x1D64A8, 0xBE, "jn", "<init>")
    d.call(0x299238, 0x58, "java/lang/Class", "getMethod")
    d.call(
        0x54570C,
        0x8A,
        "com/google/gson/internal/reflect/ReflectionHelper",
        "getAccessor",
    )
    print(
        "Writer evidence: 49/49 fields covering 62/62 sites. Runtime binding remains separate."
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
