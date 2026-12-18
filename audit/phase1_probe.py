"""Check saved configuration references and selected private DEX instructions offline."""

import json
import struct
import sys
from pathlib import Path

root = Path(sys.argv[1])
keys = {
    "map": {0x41B930},
    "gps_lock_tip": {0x41B930, 0x287650, 0x1B89FC},
    "first_tip_privacy_20240425": {0x410EF0, 0x2123AC, 0x263734},
    "first_add_no": {0x419414},
    "first_tip_edit_parameter": {0x1C730C, 0x2ACEC0, 0x1938E4},
    "fire_gradle_time_": {0x1948E4, 0x2AB474, 0x19256C},
}
hits = {key: set() for key in keys}
with (root / "AG_Master_Audit/method_evidence.jsonl").open() as records:
    for line in records:
        if not any(f'"{key}"' in line for key in keys):
            continue
        row = json.loads(line)
        for _, value in row["strings"]:
            if value in keys:
                assert row["dex"] == "classes.dex"
                hits[value].add(int(row["offset"], 16))
assert hits == keys, hits

with (root / "apk-audit/classes.dex").open("rb") as dex:

    def at(offset, fmt):
        dex.seek(offset)
        return struct.unpack("<" + fmt, dex.read(struct.calcsize("<" + fmt)))

    def ins(item, pc, fmt="H"):
        return at(item + 16 + pc * 2, fmt)

    def literal(item, pc, text):
        op, index = ins(item, pc, "HH")
        assert op & 255 == 0x1A
        offset = at(at(60, "I")[0] + 4 * index, "I")[0]
        assert at(offset, f"B{len(text)}sB") == (len(text), text.encode(), 0)

    def zero_case(item, pc, target):
        op, delta = ins(item, pc, "Hi")
        assert op & 255 == 0x2B
        assert ins(item, pc + delta, "HHii") == (0x100, 1, 0, target - pc)

    # Permission dialog and result selectors reverse the meaning of tag zero.
    zero_case(0x2123AC, 4, 0x30)
    zero_case(0x249ECC, 7, 0x28)
    zero_case(0x249FB4, 10, 0x47)
    assert ins(0x3F5ED4, 0) == (0x12,)
    assert ins(0x410EF0, 0x31, "Hh") == (0x39, 0xED)
    assert ins(0x41175C, 0x35, "HH") == (0x213, 29)
    assert ins(0x41175C, 0x4F, "HH") == (0x213, 31)
    assert ins(0x249FB4, 0x52, "HH") == (0x13, 33)
    literal(0x249ECC, 0x13, "android.permission.BLUETOOTH_SCAN")
    literal(0x249ECC, 0x15, "android.permission.BLUETOOTH_CONNECT")
    literal(0x249FB4, 0x2F, "android.permission.ACCESS_BACKGROUND_LOCATION")
    literal(0x249FB4, 0x56, "android.permission.POST_NOTIFICATIONS")
    literal(0x2B02EC, 10, "android.settings.APPLICATION_DETAILS_SETTINGS")

    # Launch tip consumed immediately, curve edit acknowledgement written separately.
    assert ins(0x419414, 0x7A) == (0x1012,)
    assert ins(0x419414, 0xF5, "HH") == (0x38, 12)
    for edit in (0x1C730C, 0x2ACEC0):
        assert ins(edit, 0x14) == (0x212,)
        assert ins(edit, 0x19, "HH") == (0x39, 9)
    zero_case(0x1938E4, 4, 0x19)
    assert ins(0x1938E4, 0xF) == (0x1112,)
    assert ins(0x1948E4, 0x34, "Hi")[1] == 5 * 86400000
    assert ins(0x1948E4, 0x39, "HH") == (0x3D, 0x6F)
    assert ins(0x41B930, 0x5F, "HH") == (0x639, 0x6E)
    for pc in (0x1B, 0x49):
        assert ins(0x1B89FC, pc, "HHH") == (0x306E, 0x598B, 0x39)

    # Fragment superclass dispatch, child creation, foregrounding and async callback.
    assert ins(0x41BE10, 0, "HH") == (0x306F, 0xEF79)
    assert ins(0x1B1C34, 10, "HH") == (0x106E, 0xEF72)
    assert ins(0x41B850, 9, "HH") == (0x22, 0x18E8)
    assert ins(0x41B850, 0x23, "HH") == (0x206E, 0xF4F)
    assert ins(0x41B850, 0x2C) == (0x1112,)
    assert ins(0x41BE10, 15, "HH") == (0x206E, 0x9002)

print("Six preference keys and selected U07, U08 and G06 branches passed")
