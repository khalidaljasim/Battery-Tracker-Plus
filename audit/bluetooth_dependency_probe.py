"""Check saved Phase 1 DEX locations offline against the pinned inputs."""

import sys
from pathlib import Path

from vendor_dispatch_probe import MODEL, Code


def main(source):
    dex = Code(source, "classes.dex")
    other = Code(source, "classes2.dex")
    constants = MODEL + "Constants;"
    # Only the six identified byte-array fields and their saved read sites.
    commands = {
        "START_DATA": (0x2A, 0x1C5F70, [0x1D3]),
        "REAL_DATA": (0x54, 0x19A258, [0x230, 0x4B7]),
        "VERSION": (6, 0x1C1024, [0x3AA]),
        "CHARGE_TEST_FIRST": (0x31, 0x293664, [15]),
        "CHARGE_TEST_SECOND": (0x38, 0x293968, [15]),
        "CHARGE_TEST_THREE": (0x3F, 0x293C38, [15]),
    }
    for name, (write, item, reads) in commands.items():
        op, index = dex.ins(0x4129DC, write)
        assert op & 255 == 0x69
        assert dex.field(index) == (constants, "[B", "CMD_" + name)
        for pc in reads:
            op, ref = dex.ins(item, pc)
            assert op & 255 == 0x62 and ref == index
    assert all(other.typename(i) != "Lbg;" for i in range(other.word(64)))
    for item, pc, owner, name in [
        (0x409198, 0xAE, "android/bluetooth/BluetoothDevice", "connectGatt"),
        (0x1F77A8, 0x2D, "nf", "g"),
        (0x1C19B0, 0x71, "android/bluetooth/BluetoothGatt", "writeCharacteristic"),
        (0x1C1FE8, 0x1C, "eg", "g"),
        (0x1C6AD0, 0x17, "java/util/concurrent/Executors", "newSingleThreadExecutor"),
        (0x1C1FE8, 0x2A, "java/util/concurrent/Executor", "execute"),
        (0x19A258, 0x5A9, "bg", "k"),
        (0x1C4378, 0x2C, "bg", "k"),
        (0x1C4378, 0x8E2, "bg", "k"),
        (0x1C5F70, 0x1D8, "rx", "f"),
        (0x19A258, 0x4BC, "rx", "f"),
        (0x19A258, 0x235, "rx", "f"),
        (0x1C4080, 0xB9, "com/dc/bm7_tracker/db/dao/CrankDao", "replace"),
        (0x1C3978, 0xC4, "com/dc/bm7_tracker/db/dao/CrankDao", "replace"),
    ]:
        dex.call(item, pc, owner, name)
    for item in (0x293664, 0x293968, 0x293C38):
        dex.call(item, 0x12, "rx", "g")
    # A nonpositive count goes straight to k. Its two guards have different exits.
    assert dex.ins(0x19A258, 0x584) == (0x3D, 0x5A9 - 0x584)
    for pc, field, target in [(4, "v", 12), (12, "w", 0x1CF)]:
        op, ref = dex.ins(0x1C5F70, pc)
        assert op & 255 == 0x55 and dex.field(ref) == ("Lbg;", "Z", field)
        assert dex.ins(0x1C5F70, pc + 3) == (0x238, target - pc - 3)
    assert dex.ins(0x1C5F70, 11)[0] == 0xE
    assert dex.ins(0x1C3978, 0xC8, "HHI4i") == (256, 4, 0, 168, 141, 93, 27)
    print("PASS: pinned DEX pair, six commands, 17 call sites, history gates and callback switch")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without optimization to enable assertions")
    main(Path(sys.argv[1]))
