"""Execute the pinned Android event parser slices with synthetic plaintext only."""

import struct
import sys
from pathlib import Path

from vendor_dispatch_probe import Code

CRANK, CHARGE = 0x1C4080, 0x1C3E68


def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


def parse(d, item, packet, now=1234567):
    """Start after MAC assignment, end before profile lookup. No Android runtime."""
    crank = item == CRANK
    pc, stop = 0x11, 0xA9 if crank else 0x66
    r = {12 if crank else 9: packet}
    fields = {}
    result = None
    for _ in range(20000):
        if pc == stop:
            return fields
        word, arg = d.ins(item, pc)
        op, reg = word & 255, word >> 8
        a, b = reg & 15, reg >> 4
        step = 1
        if op in (0x6E, 0x70, 0x71):
            step = 3
            owner, name = d.method(arg)
            regs = d.ins(item, pc + 2)[0]
            v = [r[(regs >> (4 * j)) & 15] for j in range(b)]
            if name == "substring":
                s, i, end = v
                if not 0 <= i <= end <= len(s):
                    raise IndexError(pc)
                result = s[i:end]
            elif name == "indexOf":
                result = v[0].find(v[1])
            elif name == "length":
                result = len(v[0])
            elif name == "valueOf" and owner == "Ljava/lang/Integer;":
                result = int(*v)
                if result > 0x7FFFFFFF:
                    raise OverflowError(pc)
            elif name in ("intValue", "valueOf"):
                result = v[0]
            elif name == "currentTimeMillis":
                result = now
            elif name == "add":
                v[0].append(v[1])
            elif name == "remove":
                if v[1] in v[0]:
                    v[0].remove(v[1])
            elif name == "toJson":
                result = list(v[1])  # represent the array before JSON serialization
            elif name != "<init>":
                raise AssertionError((hex(pc), owner, name))
        elif op in (10, 11, 12):
            r[reg] = result
        elif op == 1:
            r[a] = r[b]
        elif op == 0x12:
            r[a] = b
        elif op in (0x13, 0x16, 0x15, 0x1A, 0x22):
            step = 2
            if op == 0x22:
                r[reg] = []
            elif op == 0x1A:
                r[reg] = d.string(arg)
            elif op == 0x15:
                r[reg] = struct.unpack("<f", struct.pack("<I", arg << 16))[0]
            else:
                r[reg] = arg
        elif op in (0x59, 0x5A, 0x5B):
            step = 2
            fields[d.field(arg)[2]] = r[a]
        elif op in (0x81, 0x82):
            r[a] = r[b] if op == 0x81 else f32(r[b])
        elif op == 0xC9:
            r[a] = f32(r[a] / r[b])
        elif op == 0xB0:
            r[a] += r[b]
        elif op == 0xBD:
            r[a] *= r[b]
        elif op == 0xBE:
            r[a] //= r[b]
        elif op in (0xD8, 0xDA, 0xDB):
            step = 2
            x, y = r[arg & 255], arg >> 8
            r[reg] = {0xD8: x + y, 0xDA: x * y, 0xDB: x // y}[op]
        elif op == 0x35:
            step = arg if r[a] >= r[b] else 2
        elif op == 0x28:
            step = reg - 256 if reg >= 128 else reg
        else:
            raise AssertionError((hex(pc), hex(op)))
        pc += step
    raise AssertionError("Unexpected loop")


def check(d):
    c = "D1550301044C01FE"
    markers = "FFFFFE00044C000500FFFEFE"
    good = c + "00000001" + markers
    row = parse(d, CRANK, good)
    assert row == {
        "status": 1,
        "voltage": 11,
        "duration": 510,
        "testTimestamp": 1000,
        "chartData": [11, 0, f32(12.8)],
    }
    final = "D155040301056705460003"
    charge = parse(d, CHARGE, final)
    assert charge == {
        "status": 1,
        "noloadVolt": f32(13.83),
        "loadVolt": 13.5,
        "rippleVolt": 3,
        "testTimestamp": 1234000,
    }
    assert parse(d, CRANK, good.replace("500FF", "5001FF")) == row
    assert parse(d, CRANK, c + "00000000FFFFFEFFFEFE")["chartData"] == []
    assert parse(d, CHARGE, final, 1234999) == charge
    for item, data, error, pc in [
        (CRANK, c + "80000000" + markers, OverflowError, 0x4C),
        (CRANK, c + "00FFFEFE" + markers, IndexError, 0x67),
        (CRANK, c + "00000001FFFEFEFFFFFE", IndexError, 0x67),
        (CHARGE, final[:-2], IndexError, 0x4D),
    ]:
        try:
            parse(d, item, data)
        except error as exc:
            assert exc.args == (pc,)
        else:
            raise AssertionError("Expected parser error")
    print("PASS nine synthetic parser cases on DEX arithmetic and field instructions")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    check(Code(Path(sys.argv[1]), "classes.dex"))
