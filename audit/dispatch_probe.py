"""Check selected switch targets and operands against the private DEX. No method scan."""

import struct
import sys
from pathlib import Path

with (Path(sys.argv[1]) / "apk-audit/classes.dex").open("rb") as dex:

    def read(offset, fmt):
        dex.seek(offset)
        return struct.unpack("<" + fmt, dex.read(struct.calcsize("<" + fmt)))

    def switch(item, pc, cases):
        pos = item + 16 + 2 * pc
        opcode, delta = read(pos, "Hi")
        assert opcode & 255 == 0x2B
        payload = pos + 2 * delta
        tag, size, first = read(payload, "HHi")
        assert tag == 0x100
        for key, expected in cases.items():
            index = key - first
            assert 0 <= index < size
            target = pc + read(payload + 8 + index * 4, "i")[0]
            assert target == expected, (hex(item), key, hex(target))

    switch(0x1C2734, 4, {0: 0x43, 1: 0x2B})
    switch(0x1E7E68, 4, {7: 0x20})
    switch(0x1F41C4, 2, {1: 0x18})
    switch(0x1BB030, 12, {5: 0x587})
    switch(0x293394, 11, {0: 0x65, 1: 0x36})
    switch(0x18E5FC, 10, {5: 0x1EE, 6: 0x194})
    switch(0x1C3940, 2, {0: 8, 1: 8})
    switch(0x1C3978, 5, {0: 0xAD, 1: 0x92, 2: 0x62})
    switch(0x1C3308, 9, {0: 0x12B, 1: 0xF6, 2: 0xC0, 3: 0x8B, 4: 0x56})
    switch(
        0x193238,
        2,
        {0: 0xBC, 1: 0xAE, 2: 0x94, 3: 0x7A, 4: 0x60, 5: 0x4E, 6: 0x3C, 7: 0x2A},
    )
    switch(0x19A258, 8, {6: 0x103, 7: 0xDD, 8: 0xD5, 11: 0x90})
    switch(0x1C2924, 0x40, {0: 0x23A, 1: 0x1B3})
    switch(0x18C34C, 10, {6: 0x498, 13: 0xB6})
    # File validation and both completion branches. No external file or BLE access.
    assert read(0x22C3B4 + 16 + 2 * 0x66, "Hi") == (0x1317, 2147483647)
    assert read(0x22C3B4 + 16 + 2 * 0x100, "HH") == (0x1E0, 0x041B)
    assert read(0x22C3B4 + 16 + 2 * 0x108, "HH") == (0x1E0, 0x101B)
    assert read(0x22C3B4 + 16 + 2 * 0x549, "H") == (0x2F12,)
    for pc, expected in [(0x102, 0x6412), (0x109, 0x5012)]:
        assert read(0x1C205C + 16 + 2 * pc, "H") == (expected,)
    assert read(0x18C34C + 16 + 2 * 0x152, "HH") == (0x9A32, 7)
    assert read(0x18C34C + 16 + 2 * 0x1CC, "HH") == (0x8932, 6)
    assert read(0x18C34C + 16 + 2 * 0x1EF, "HH") == (0x16, 300)
    switch(0x192FC4, 6, {0: 0x3A})
    switch(0x24A11C, 4, {0: 0x32, 1: 0x28})
    switch(0x192C68, 7, {0: 0x42})
    switch(0x1947FC, 2, {0: 9})
    assert read(0x192FC4 + 16 + 2 * 2, "Hh")[1] == 200
    # UpgradeLayout uses the default branches. The alternate view uses tag 18.
    assert read(0x2ABD84 + 16 + 2 * 0x47, "HH") == (0x213, 24)
    assert read(0x42813C + 16 + 2 * 0x19, "HH") == (0x113, 18)
    for item, target in [(0x26461C, 6), (0x264680, 0x1C), (0x264788, 0x2E)]:
        switch(item, 2, {18: target})
        delta = read(item + 16 + 2 * 2, "Hi")[1]
        assert read(item + 16 + 2 * (2 + delta), "HH") == (0x100, 1)
    assert read(0x1C2420 + 16 + 2 * 4, "H") == (0x5212,)
    assert read(0x18E5FC + 16 + 2 * 7, "H") == (0x0512,)  # v5 = false
    assert read(0x18E5FC + 16 + 2 * 0x1F0, "HH") == (0x116, 2000)
    opcode, index = read(0x18E5FC + 16 + 2 * 0x1F5, "HH")
    assert opcode == 0x11A
    offset = read(read(60, "I")[0] + index * 4, "I")[0]
    assert read(offset, "8s") == (b"\x06D1550F\0",)
    assert read(0x18E5FC + 16 + 2 * 0x1FB, "H2xHH") == (0x306E, 0x510, 0x528)
    # Both the wait loop and recursive retry are skipped for a false wait flag.
    assert read(0x1C19B0 + 16 + 2 * 0x75, "HH") == (0x938, 0x1C)
    assert read(0x1C19B0 + 16 + 2 * 0x93, "HH") == (0x938, 0x36)
    # 35c argument nibbles. size() receiver v1, service.i(v2) on v0.
    assert read(0x18E5FC + 16 + 2 * 0x1C2, "H2xH") == (0x1072, 0x01)
    assert read(0x18E5FC + 16 + 2 * 0x1C8, "H2xH") == (0x206E, 0x20)
    # Click handler vm argument is a literal string, independent of its cache gate.
    opcode, index = read(0x19256C + 16 + 2 * 0x47, "HH")
    assert opcode == 0x081A
    strings = read(60, "I")[0]
    offset = read(strings + index * 4, "I")[0]
    assert read(offset, "3s") == (b"\x011\0",)
print("Device list, display, guidance, recovery, upload and offer operands passed")
