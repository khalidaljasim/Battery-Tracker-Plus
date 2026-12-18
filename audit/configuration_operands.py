"""Read only selected configuration instructions in the verified private DEX."""

import math
import struct
import sys
from pathlib import Path

with (Path(sys.argv[1]) / "apk-audit/classes.dex").open("rb") as dex:

    def at(offset, fmt):
        dex.seek(offset)
        return struct.unpack("<" + fmt, dex.read(struct.calcsize("<" + fmt)))

    def ins(item, pc, fmt):
        return at(item + 16 + 2 * pc, fmt)

    def literal(item, pc, expected):
        op, index = ins(item, pc, "HH")
        assert op & 255 == 0x1A
        offset = at(at(60, "I")[0] + 4 * index, "I")[0]
        assert at(offset, f"B{len(expected)}sB") == (len(expected), expected, 0)

    for getter in (0x411FF8, 0x411F78, 0x414B74, 0x414C9C):
        literal(getter, 4, b"0.0")
    literal(0x414EDC, 3, b"")
    literal(0x40B01C, 0x2C, b"index_of")
    literal(0x40B01C, 0xB9, b"seq")
    literal(0x40B5C8, 0x1F, b"index_of")
    literal(0x40B5C8, 0xD5, b"seq")
    assert ins(0x416AE0, 0x33, "HHH") == (0x4312, 0x3237, 7)
    assert ins(0x1F7A44, 0xB, "HH") == (0x4412, 0x1512)
    literal(0x41B930, 0xED, b"map")
    assert ins(0x41B930, 0xEF, "H") == (0x2012,)
    assert ins(0x41B930, 0xF9, "HH") == (0x113, 34)
    assert ins(0x41F314, 0x78, "HI")[1] == ins(0x414E20, 4, "HI")[1] == 0x7F03000E
    assert ins(0x414E20, 0x1D, "HHH") == (0x5233, 4, 0x1512)
    assert [ins(0x41F544, pc, "H")[0] for pc in (0xBB, 0xCD, 0xE3)] == [
        0x12,
        0x1112,
        0x2212,
    ]
    assert ins(0x41F544, 0x43, "H") == (0x312,)
    assert ins(0x41F544, 0x50, "HH") == (0x239, 6)
    assert ins(0x2AFC30, 0x2E, "Hd")[1] == math.pi / 180
    assert ins(0x2AFC30, 0x54, "Hd")[1] == 6371
    literal(0x2AFC30, 0x77, b"%.2f")
    for item, divisor, formatting in [
        (0x1C5F70, 0x163, 0x120),
        (0x1C4378, 0x73D, 0x74D),
    ]:
        assert ins(item, divisor, "HH") == (0x419, 0x4059)  # const-wide/high16 100.0
        literal(item, formatting, b"%.1f")
    literal(0x41F544, 0x7D, b"%.1f")

    def sparse(item, pc, key, expected):
        opcode, delta = ins(item, pc, "Hi")
        assert opcode & 255 == 0x2C
        kind, size = ins(item, pc + delta, "HH")
        assert kind == 0x200
        table = ins(item, pc + delta + 2, "i" * (size * 2))
        assert pc + table[size + table[:size].index(key)] == expected

    literal(0x220228, 2, b"yyyy")
    assert ins(0x259CC0, 0x16, "HHHHH") == (0x413, 12, 0x4335, 25, 0x2412)
    assert ins(0x413D10, 12, "HHHHHH") == (0x43C, 4, 0x1412, 0x40F, 0x412, 0x40F)
    assert ins(0x41CE34, 0xC, "HH") == (0x5112, 0x1212)
    assert ins(0x41CE34, 0x58, "Hh") == (0x2533, -16)
    sparse(0x190F08, 6, 28, 0xF)
    sparse(0x1B81A8, 0x17, 12, 0x110)
    # Only unchecked rows loop back. Subscription registration ends the click.
    assert ins(0x41CFF8, 0x63, "Hh") == (0x338, -16)
    assert ins(0x41CFF8, 0xAC, "H") == (0xE,)
    assert ins(0x28B20C, 0x70, "HHii") == (0x100, 1, 0, 13)
    assert ins(0x423EE4, 0x33, "HI")[1] == 0x7F030007
    assert ins(0x425930, 8, "HH") == (0x9033, 10)
    assert ins(0x424B84, 0x2B, "H") == (0x12,)

print("Device, map, trip, export and chart configuration operands passed")
