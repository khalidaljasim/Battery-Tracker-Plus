"""Target a single DEX field operand. Do not enumerate executable methods."""

import re
import struct
import sys
from pathlib import Path

source = Path(sys.argv[1]) / "apk-audit"


def check_field(name):
    dex = (source / name).read_bytes()

    def word(at):
        return struct.unpack_from("<I", dex, at)[0]

    def literal(index):
        pos = word(word(60) + index * 4)
        while dex[pos] & 128:
            pos += 1
        return dex[pos + 1 : dex.index(0, pos + 1)]

    fields = []
    for index in range(word(80)):
        at = word(84) + 8 * index
        if literal(word(at + 4)) == b"CMD_HISTORY_END":
            owner = struct.unpack_from("<H", dex, at)[0]
            if (
                literal(word(word(68) + owner * 4))
                == b"Lcom/dc/bm7_tracker/mvp/model/Constants;"
            ):
                fields.append(index)
    if name == "classes.dex":
        assert fields == [11940]
        pc = 0x4129DC + 16 + 0x4D * 2
        assert dex[pc] == 0x69 and struct.unpack_from("<H", dex, pc + 2)[0] == fields[0]
    else:
        assert fields == []
    for index in fields:
        # A direct sget-object must include this opcode and field index.
        assert (
            re.search(b"\x62." + re.escape(struct.pack("<H", index)), dex, re.DOTALL)
            is None
        )
    print(name, "CMD_HISTORY_END field indices", fields, "no direct sget-object")


for name in ("classes.dex", "classes2.dex"):
    check_field(name)
