"""Verify location, visibility and sharing operands in the private 1.4.4 DEX."""

import struct
import sys
from pathlib import Path


def run(root):
    with (root / "apk-audit/classes.dex").open("rb") as dex:

        def read(addr, fmt):
            dex.seek(addr)
            return struct.unpack("<" + fmt, dex.read(struct.calcsize("<" + fmt)))

        def string(index):
            (pos,) = read(read(60, "I")[0] + 4 * index, "I")
            (size,) = read(pos, "B")
            assert size < 128  # only short ASCII symbols and constants here
            return read(pos + 1, f"{size}s")[0].decode("ascii")

        def ins(item, pc, fmt="HH"):
            return read(item + 16 + pc * 2, fmt)

        def call(item, pc, owner, name):
            op, index = ins(item, pc)
            assert op & 255 in {*range(0x6E, 0x73), *range(0x74, 0x79)}
            cls, _, symbol = read(read(92, "I")[0] + 8 * index, "HHI")
            descriptor = string(read(read(68, "I")[0] + 4 * cls, "I")[0])
            assert descriptor.endswith("/" + owner + ";") and string(symbol) == name

        pin = 0x1C2924
        assert ins(pin, 0x1C3) == (0x413, 40)
        for pc in (0x1E6, 0x1F0, 0x1F8, 0x209):
            op, delta = ins(pin, pc)
            assert op & 255 == 0x38 and pc + delta == 0x239
        call(pin, 0x20B, "System", "currentTimeMillis")
        assert ins(pin, 0x20F) == (0x416, 1000)
        call(pin, 0x213, "BatteryInfo", "setGpsTimestamp")
        for axis, pos, dest in (
            ("Latitude", 0x216, 0x21A),
            ("Longitude", 0x21D, 0x221),
        ):
            call(pin, pos, "Location", "get" + axis)
            call(pin, dest, "BatteryInfo", "set" + axis)
        call(pin, 0x228, "BatteryInfoDao", "replace")
        assert ins(0x4095CC, 0x42, "Hd") == (0xA18, 3.6)

        hide = 0x21C820
        assert ins(hide, 0x15, "H") == (0x312,)
        assert ins(hide, 0x29, "H") == (0x1512,)
        for pc in (0x16, 0x50):
            call(hide, pc, "BatteryInfo", "setSeq")
        for pc in (0x1D, 0x57):
            call(hide, pc, "BatteryInfoDao", "replace")
        call(hide, 0xF2, "ApiStores", "removeShow")

        share = 0x186A54
        call(share, 0x55, "File", "exists")
        call(share, 0x5B, "UriUtils", "file2Uri")
        for pc, expected in (
            (0x71, "android.intent.action.SEND_MULTIPLE"),
            (0x76, "android.intent.extra.STREAM"),
            (0x7B, "txt/*"),
        ):
            op, index = ins(share, pc)
            assert op & 255 == 0x1A and string(index) == expected
        assert ins(share, 0x85, "H") == (0x1612,)
        call(share, 0x86, "Intent", "addFlags")
        call(share, 0x92, "Intent", "createChooser")
        print("Phone pin, device visibility and local share operands verified.")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
