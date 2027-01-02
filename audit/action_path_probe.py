"""Check Android user actions, callbacks and local data sources on the pinned build."""

import json
import sys
from pathlib import Path

from vendor_dispatch_probe import Code

APP = "com/dc/bm7_tracker/"
ACTIVITY = APP + "mvp/view/battery/activity/"
DAO = APP + "db/dao/"
INFO = APP + "mvp/model/BatteryInfo"


def packed(dex, item, pc, selector):
    op, offset = dex.ins(item, pc, "Hi")
    assert op & 255 == 0x2B
    kind, size, first = dex.ins(item, pc + offset, "HHi")
    assert kind == 256 and 0 <= selector - first < size
    return pc + dex.ins(item, pc + offset + 4 + 2 * (selector - first), "i")[0]


def target(dex, item, pc, cls):
    op, index = dex.ins(item, pc)
    assert op & 255 == 0x1C and dex.typename(index) == "L" + ACTIVITY + cls + ";"


def string(dex, item, pc):
    op, index = dex.ins(item, pc)
    assert op & 255 == 0x1A
    return dex.string(index)


def screens(dex, resources):
    for item, pc, name in (
        (0x1B989C, 0x25A, "crank_test"),
        (0x1B989C, 0x285, "charge_test"),
        (0x297778, 0, "fragment_super_crank"),
        (0x296A9C, 0, "fragment_super_charge"),
        (0x297464, 4, "help"),
        (0x297464, 0x16, "reload_test"),
        (0x297464, 0x59, "ble_not_connected"),
        (0x4174E8, 0x34, "next"),
    ):
        op, ref = dex.ins(item, pc, "HI")
        assert op & 255 == 0x14 and resources[hex(ref)]["name"] == name
    assert string(dex, 0x1B989C, 0x251) == "info"
    for kind, pc, host, args, find, select, resume, lookup, render in (
        ("Crank", 0x269, 0x41A9F4, 0xB5, 0x103, 0x1E9794, 0x297E8C, 0xB, 0x297F38),
        ("Charge", 0x293, 0x41A378, 0xB1, 0xFA, 0x1D1238, 0x2975E8, 0x24, 0x2976FC),
    ):
        target(dex, 0x1B989C, pc, kind + "Activity")
        dex.call(0x1B989C, pc + 7, "android/content/Intent", "putExtra")
        dex.call(host, 0x10, DAO + "BatteryInfoDao", "getBatteryList")
        dex.call(host, 0xA3, INFO, "getMac")
        assert string(dex, host, args) == "param1"
        dex.call(host, find, "java/util/ArrayList", "indexOf")
        dex.call(select, 0x7F, "rx", "d")
        dex.call(select, 0x92, "android/widget/ImageView", "setSelected")
        assert dex.ins(resume, 5 if kind == "Crank" else 8)[0] & 255 == 0x39
        dex.call(0x1E7E68, lookup, DAO + kind + "Dao", "getLast")
        assert packed(dex, render, 2, 0) == (0x13 if kind == "Crank" else 0x14)
    dex.call(0x411D50, 0x1B, "java/lang/String", "equalsIgnoreCase")
    assert dex.ins(0x297D44, 0x40)[1] == 20
    assert packed(dex, 0x19256C, 9, 20) == 0x7C
    target(dex, 0x19256C, 0x7E, "CrankDesActivity")
    dex.call(0x297464, 0x24, "rx", "d")
    for pc in (0x28, 0x2C):
        op, delta = dex.ins(0x297464, pc)
        assert op & 255 == 0x38 and pc + delta == 0x59
    target(dex, 0x297464, 0x32, "StepActivity")
    print("PASS home actions, tracker identity, local resume paths, help and recheck")


def registration(dex):
    assert packed(dex, 0x1B1004, 4, 0) == 0xD
    dex.call(0x1B1004, 9, APP + "mvp/base/BaseActivity", "m")
    dex.call(0x4108C4, 0x10D, "android/view/View", "setOnClickListener")
    assert packed(dex, 0x19256C, 9, 1) == 0x209
    dex.call(0x19256C, 0x21B, INFO, "setBatteryVolt")
    dex.call(0x19256C, 0x22A, INFO, "setScene")
    target(dex, 0x19256C, 0x242, "AddNo3Activity")
    target(dex, 0x418A4C, 0xF7, "AddBatteryActivity")
    for pc, field in (
        (0xC7, "Type"),
        (0xCC, "LeadType"),
        (0xD1, "SocType"),
        (0xD6, "SocVoltages"),
    ):
        dex.call(0x418A4C, pc, INFO, "set" + field)
    assert packed(dex, 0x190CB4, 5, 1) == 0x3C
    assert packed(dex, 0x190CB4, 5, 2) == 0x2B
    assert string(dex, 0x190CB4, 0x4A) == "info"
    for item, pc, dest in (
        (0x190CB4, 0x33, 0x3B),
        (0x193420, 7, 0x11),
        (0x193E24, 7, 0x11),
    ):
        op, delta = dex.ins(item, pc)
        assert op & 255 == 0x33 and pc + delta == dest
        assert dex.ins(item, dest)[0] == 0xE
        dex.call(item, dest - 3, "android/app/Activity", "finish")
    for item in (0x417B64, 0x418EF8):
        assert dex.ins(item, 0)[0] == 0xF012
        dex.call(item, 1, "android/app/Activity", "setResult")
    for item, add, edit in ((0x192E50, 0x69, 0x27), (0x192C68, 0xD9, 0x11)):
        assert packed(dex, item, 7, 0) == (0x58 if item == 0x192E50 else 0x42)
        for pc in (add, edit):
            dex.call(item, pc, DAO + "BatteryInfoDao", "replace")
    dex.call(0x193E58, 0x33, INFO, "setScanDevice")
    dex.call(0x417160, 0x10, INFO, "isScanDevice")
    dex.call(0x417160, 0x18, INFO, "getSeq")
    for pc, code in ((6, 21), (0x28, 43)):
        assert dex.ins(0x417160, pc)[1] == code
    for pc in (0x14, 0x1C):
        assert pc + dex.ins(0x417160, pc)[1] == 0x30
    assert string(dex, 0x40BB74, 15) == "id desc"
    dex.call(0x2887B4, 4, DAO + "BatteryInfoDao", "getBatteryList")
    dex.call(0x1F41C4, 9, DAO + "BatteryInfoDao", "getBatteryList")
    dex.call(0x1F41C4, 0x11, "rx", "h")
    assert packed(dex, 0x19A258, 8, 10) == 0xAA
    dex.call(0x19A258, 0xBA, APP + "ble/BleService", "b")
    print(
        "PASS profile selection, child returns, add/edit writes and registration events"
    )


def identity(dex):
    prefs = "com/blankj/utilcode/util/SPUtils"
    # MyApp.a: verify both empty checks, all branch exits and the shared
    # result register. Do not construct identifiers or inspect user values.
    item = 0x4071B0
    assert dex.ins(0x263734, 0x21E) == (0x38, 0x16)
    dex.call(0x263734, 0x220, APP + "app/MyApp", "a")
    assert dex.word(item + 12) == 0x4D and dex.ins(item, 0x4C, "H") == (0x0E,)
    for pc in (0, 0x3B, 0x42):
        dex.call(item, pc, prefs, "getInstance")
    assert string(dex, item, 4) == "app_unique"
    dex.call(item, 6, prefs, "getString")
    for pc, target in ((0xA, 0x4C), (0x14, 0x37)):
        dex.call(item, pc, "android/text/TextUtils", "isEmpty")
        assert dex.ins(item, pc + 3, "HHH") == (0xA, 0x38, target - pc - 4)
    for pc in (0x10, 0x37):
        dex.call(item, pc, "tv0", "g")
    dex.call(item, 0x1F, "java/lang/System", "currentTimeMillis")
    dex.call(item, 0x2B, "java/lang/Math", "random")
    dex.call(item, 0x32, "java/lang/StringBuilder", "toString")
    assert dex.ins(item, 0x35) == (0x40C, 0x528)  # fallback joins at 003b
    assert dex.ins(item, 0x3A)[0] == 0x40C
    for pc in (0x3F, 0x49):
        dex.call(item, pc, prefs, "put")
        assert dex.ins(item, pc + 2)[0] & 0xFFF == 0x410
    for item, pc in ((0x4071B0, 0x46), (0x411538, 0x85), (0x1B2C54, 0x18)):
        assert string(dex, item, pc) == "user_ssid"
    assert dex.ins(0x1B2C54, 7)[1] == 401
    dex.call(0x1B2C54, 0x1A, prefs, "remove")
    for pc, table in (
        (0x3D, "BatteryInfoDao"),
        (0x44, "ChargeDao"),
        (0x4B, "CrankDao"),
    ):
        dex.call(0x1B2C54, pc, DAO + table, "deleteAll")
    print(
        "PASS local identity initialization, registration gate and application error cleanup"
    )


def identity_reads(dex, secondary):
    """Reconcile seven saved literal sites. Check only preference key provenance."""
    prefs = "com/blankj/utilcode/util/SPUtils"
    key = string(dex, 0x4071B0, 4)
    for item, pc, read in (
        (0x23825C, 0x1BA, 0x1BC), (0x263734, 0x1D9, 0x1DB),
        (0x247B50, 4, 8), (0x247BCC, 4, 8), (0x247D84, 4, 8),
    ):
        assert string(dex, item, pc) == key
        dex.call(item, read, prefs, "getString")
        assert dex.ins(item, pc)[0] >> 8 == (dex.ins(item, read + 2)[0] >> 4) & 15

    # A second getString uses the original key register. Reject unhandled
    # opcodes, branches or overwrites in this straight-line interval.
    item = 0x8D768
    assert string(secondary, item, 8) == key
    reg = secondary.ins(item, 8)[0] >> 8
    for pc in (0xA, 0xA5):
        secondary.call(item, pc, prefs, "getString")
        assert (secondary.ins(item, pc + 2)[0] >> 4) & 15 == reg
    pc = 0xA
    while pc < 0xA5:
        word = secondary.ins(item, pc)[0]
        op = word & 255
        if op in (0x24, 0x6E, 0x70, 0x71):
            pc += 3
            continue
        assert op in (0xA, 0xB, 0xC, 0x14, 0x1A, 0x22, 0x62, 0xD3, 0xDB)
        dest = (word >> 8) & (15 if op == 0xD3 else 255)
        assert reg != dest and (op != 0xB or reg != dest + 1)
        pc += 1 if op <= 0xC else 3 if op == 0x14 else 2
    assert pc == 0xA5
    print("PASS network preference reads reference the locally initialized identity key")


def wrappers(dex):
    from native_binding_probe import declarations

    # Compare method IDs, including overloads, against ACC_NATIVE declarations.
    sites = {
        797: [
            (0x312334, 0x70),
            (0x312118, 0x78),
            (0x312C54, 16),
            (0x312AC4, 45),
            (0x31283C, 0x48),
            (0x31283C, 0xBB),
            (0x312240, 0x66),
            (0x312608, 24),
        ],
        1200: [(0x338FDC, 0)],
        2611: [(0x404688, 27), (0x4047EC, 30)],
        2612: [(0x404DB8, 0), (0x404DD0, 0), (0x404E10, 0)],
        2614: [
            (0x404F84, 14),
            (0x4050F4, 0),
            (0x40510C, 0),
            (0x404F68, 0),
            (0x405034, 0),
        ],
        6105: [
            (0x4FCB48, 8),
            (0x4FCB74, 13),
            (0x4FC9E8, 39),
            (0x4FCAB4, 13),
            (0x4FCA68, 13),
        ],
        7524: [(0x5D31B4, 13), (0x5D325C, 4), (0x5D31EC, 29)],
        8752: [
            (0x5DAEC0, 7),
            (0x5DACF4, 1),
            (0x5DAEEC, 8),
            (0x1ACB7C, 31),
            (0x5DAD28, 4),
            (0x5DADDC, 2),
            (0x5DADFC, 2),
            (0x5DAE1C, 2),
        ],
    }
    for ordinal, calls in sites.items():
        found = set()
        for item, pc in calls:
            _, idx = dex.ins(item, pc)
            owner, name = dex.method(idx)
            dex.call(item, pc, owner[1:-1], name)
            found.add(idx)
        declared = {idx for _, _, idx in declarations(dex, ordinal)}
        assert found <= declared and len(found) == len(calls)
        assert declared - found == ({57073, 57074} if ordinal == 8752 else set())
    print(
        "PASS 35 direct JNI targets in eight wrappers, two AVIF declarations unresolved"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    source = Path(sys.argv[1])
    code = Code(source, "classes.dex")
    screens(
        code, json.loads((source / "apk-audit/resource_inventory.json").read_text())
    )
    registration(code)
    identity(code)
    identity_reads(code, Code(source, "classes2.dex"))
    wrappers(code)
