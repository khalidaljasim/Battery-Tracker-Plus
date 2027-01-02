"""Offline control-flow audit. No device payloads, accounts, endpoints or radio."""
import json
from pathlib import Path
import sys

from action_path_probe import APP, DAO, INFO, packed
from event_lifecycle_probe import checks as lifecycle_checks
from event_routes_probe import literal, route
from event_sequence_probe import Device
from vendor_dispatch_probe import Code, MODEL


def check_contexts(d):
    """Pin the two add flows and the saved-device route to the same declaration."""
    run, service = 0x19A258, APP + "ble/BleService"
    for body, call in ((0x193E58, 0x42), (0x41986C, 0x90), (run, 0x3D6)):
        d.call(body, call, APP + "retrifit/ApiStores", "checkMac")
        assert d.ins(body, call)[1] == 25124

    # Enrollment returns early for a known address. Background scan takes
    # the opposite branch on the very same DAO predicate.
    for body, pc, known, new in (
        (0x193E58, 0x21, 0x27, 0x32),
        (0x41986C, 0x70, 0x76, 0x81),
        (0x194118, 0x7F, 0x94, 0x85),
    ):
        d.call(body, pc, DAO + "BatteryInfoDao", "isExist")
        result, test, delta = d.ins(body, pc + 3, "HHH")
        assert result & 255 == 0x0A and result >> 8 == test >> 8
        assert test & 255 in (0x38, 0x39)
        for exists, target in ((True, known), (False, new)):
            assert pc + 4 + (delta if exists == (test & 255 == 0x39) else 2) == target
    for body, ret, callback in ((0x193E58, 0x31, 0x4C), (0x41986C, 0x80, 0x9A)):
        assert d.ins(body, ret)[0] == 0x0E
        d.call(body, callback, "z4", "<init>")
    assert literal(d, 0x1948E4, 0xAF) == "0"
    d.call(0x1948E4, 0xB1, MODEL[1:] + "HttpResponse", "getValid")
    d.call(0x1948E4, 0xB5, "java/lang/String", "equals")
    assert d.ins(0x1948E4, 0xB9) == (0x09DF, 0x0109)  # invert equality

    # Restore eligible saved addresses, then follow the delayed service task.
    lifecycle_checks(d)  # postDelayed, connectGatt and null onBind
    d.call(0x409370, 0xA, DAO + "BatteryInfoDao", "getBatteryList")
    d.call(0x409370, 0x12, "rx", "h")
    d.call(0x1F7A44, 0x21, INFO, "getMac")
    d.call(0x1F7A44, 0x25, "java/util/ArrayList", "add")
    for body, pc in ((0x1F7A44, 0), (0x408EC4, 0x2D), (0x194118, 0x183)):
        op, field = d.ins(body, pc)
        assert op & 255 == 0x62 and d.field(field) == ("Lrx;", "Ljava/util/ArrayList;", "c")
    d.call(0x408EC4, 0x34, "java/util/ArrayList", "iterator")
    assert d.ins(0x408EC4, 0x48) == (0x613, 9)
    d.call(0x408EC4, 0x4A, "o7", "<init>")
    assert d.ins(0x408EC4, 0x4C)[0] == 0x4765  # selector v6, service v7, address v4
    store, selector = d.ins(0x19A16C, 0)
    assert store == 0x159 and d.ins(run, 0) == (0xF052, selector)
    assert d.field(selector) == ("Lo7;", "I", "a")
    assert packed(d, run, 8, 9) == 0xBE
    d.call(run, 0xD1, service, "b")
    d.call(0x194118, 0x18B, service, "b")
    assert d.word(0x408E34 + 12) == 2
    assert d.field(d.ins(0x1C1024, 0x3AA)[1]) == (MODEL + "Constants;", "[B", "CMD_VERSION")
    d.call(0x1C1024, 0x3AD, "rx", "g")
    assert route(d, dict(h=False, k=False, i=False), "D15501") == "version"
    d.call(run, 0x37B, DAO + "VersionDao", "replace")
    d.call(run, 0x3CF, "xf", "<init>")
    print("PASS two enrollment sites use valid, saved-device startup reaches the code-based check")


def check_refusal_notice(d, resources):
    """Confirm the app's warning on the nonzero path, independent of firmware."""
    callback = 0x1C3804
    assert d.ins(callback, 0x19)[0] == 0x0E  # zero path returns before warning
    for pc, read, key in ((0x2A, 0x2D, "device_notify"), (0x3F, 0x42, "device_error_s")):
        op, resource = d.ins(callback, pc, "HI")
        assert op & 255 == 0x14
        d.call(callback, read, "android/content/Context", "getString")
        entry = resources[hex(resource)]
        assert entry["type"] == "string" and entry["name"] == key
        if key == "device_error_s":
            assert "piracy" in entry["text"].casefold()
    d.call(callback, 0x37, DAO + "BatteryInfoDao", "getDeviceName")
    d.call(callback, 0x4F, "r11", "c")
    print("PASS nonzero response selects the anti-piracy notice, firmware effect unknown")


def check_connected_handoff(d):
    """Check the actual captured inputs across the asynchronous boundary."""
    from subscriber_probe import OBS, registers, result

    run, init, web = 0x19A258, 0x1C37A0, 0x1C3E18
    # The comparison feeds both the immediate branch and the callback constructor.
    assert d.ins(run, 0x3AC) == (0x0A, 0x38)
    assert d.ins(run, 0x3B2)[0] == 0x10C
    assert d.ins(run, 0x3BE)[0] == 0x10A
    assert d.ins(run, 0x3C4)[0] == 0x10C
    assert d.ins(run, 0x3C5)[0] == 0x21C
    assert d.ins(run, 0x3CA)[0] == 0x10C
    assert d.ins(run, 0x3CD)[0] == 0x222
    assert registers(d, run, 0x3CF) == [2, 0, 7]
    assert d.read(init, "HH") == (3, 3)
    store, flag = d.ins(init, 0)
    assert store == 0x015C and d.field(flag) == ("Lxf;", "Z", "b")
    store, address = d.ins(init, 2)
    assert store == 0x025B and d.field(address) == ("Lxf;", "Ljava/lang/String;", "c")
    assert registers(d, run, 0x3D6)[1] == 7
    d.call(run, 0x3DA, "bg", "a")
    assert registers(d, run, 0x3DA) == [4, result(d, run, 0x3D6), 2]

    # Follow this observable and observer together, not just the method names.
    assert d.read(web, "HH") == (5, 3)
    assert d.ins(web, 0) == (0x16, 1)
    for pc, name, args in ((2, "retry", [3, 0, 1]), (10, "subscribeOn", [3, 0]),
                           (18, "observeOn", [3, 0]), (22, "subscribe", [3, 4])):
        d.call(web, pc, OBS, name)
        assert registers(d, web, pc) == args
        if pc != 22:
            assert result(d, web, pc) == 3
    for pc in (6, 14):
        d.call(web, pc, "io/reactivex/schedulers/Schedulers", "io")
        assert result(d, web, pc) == 0
    # The callbacks use the captured Boolean, independent of the returned code.
    assert d.ins(0x1C3804, 3)[0] == 0x90A
    assert d.ins(0x1C3804, 7)[0] == 0x939
    assert d.ins(0x1C3804, 9, "HHH") == (0x8855, flag, 0x839)
    assert d.ins(0x1C37C4, 3, "HHH") == (0x1255, flag, 0x239)
    print("PASS same address, captured comparison, retry and IO observer handoff")


def check(d):
    check_contexts(d)
    check_connected_handoff(d)
    item, callback, error = 0x19A258, 0x1C3804, 0x1C37C4
    # Follow only the saved conditional branches; no command contents are read.
    def branch(body, pc, value):
        op, distance = d.ins(body, pc)
        assert op & 255 in (0x38, 0x39)
        return pc + (distance if bool(value) == (op & 255 == 0x39) else 2)

    assert literal(d, item, 0x3A1) == "00"
    d.call(item, 0x3A9, "java/lang/String", "equalsIgnoreCase")
    d.call(item, 0x3BB, "com/blankj/utilcode/util/NetworkUtils", "isConnected")
    d.call(callback, 0, MODEL[1:] + "HttpResponse", "getCode")
    for body, pc, send, name in (
        (item, 0x3B3, 0x3B8, "UNLOCK"), (item, 0x3E4, 0x3E9, "UNLOCK"),
        (callback, 0x11, 0x16, "UNLOCK"), (callback, 0x1E, 0x23, "LOCK"),
        (error, 0xB, 0x13, "UNLOCK")
    ):
        op, ref = d.ins(body, pc)
        assert op & 255 == 0x62 and d.field(ref) == (MODEL+"Constants;", "[B", "CMD_"+name)
        d.call(body, send, "rx", "f")
    for flag in (True, False):
        assert branch(item, 0x3AD, flag) == (0x3AF if flag else 0x3BB)
        assert branch(item, 0x3BF, False) == 0x3DE
        assert branch(item, 0x3DE, flag) == (0x3EC if flag else 0x3E0)
        assert branch(item, 0x3BF, True) == 0x3C1
        assert branch(callback, 7, 0) == 9
        assert branch(callback, 11, flag) == (0x19 if flag else 0xD)
        assert branch(callback, 7, 1) == 0x1A
        assert branch(error, 5, flag) == (0x16 if flag else 7)
    print("PASS two version flag cases across offline, success, refusal and service error")
    normal = dict(h=False, k=False, i=False)
    assert route(d, normal, "D15509") == "other"
    assert route(d, normal, "D15502") == "authorization"
    d.call(item, 0x46A, "bg", "l")
    d.call(item, 0x435, "bg", "j")
    for status in range(256):
        assert branch(item, 0x466, status) == (0x636 if status else 0x468)
    assert branch(item, 0x420, True) == 0x42D
    assert branch(item, 0x420, False) == 0x422
    print("PASS clock dispatch distinct from authorization, 256 statuses and both profile gates")
    d.call(item, 0x5A9, "bg", "k")
    device = Device(d, None, "fixture")
    device.connect()
    assert device.history_exit(False, False) == "crank"
    assert device.history_exit(True, False) == "skip"
    assert device.history_exit(False, True) == "trip"
    assert literal(d, item, 0x493) == "FF"
    d.call(item, 0x4BC, "rx", "f")
    d.call(0x297464, 0x24, "rx", "d")
    assert d.field(d.ins(0x297464, 0x2A)[1]) == ("Lnf;", "Z", "d")
    for pc in (0x28, 0x2C):
        assert branch(0x297464, pc, False) == 0x59
    for click in (0x293664, 0x293968, 0x293C38):
        d.call(click, 0x12, "rx", "g")
    print("PASS history continuation, empty crank marker, charging readiness and three tap sites")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    root = Path(sys.argv[1])
    dex = Code(root, "classes.dex")
    check(dex)
    check_refusal_notice(dex, json.loads((root / "apk-audit/resource_inventory.json").read_text()))
