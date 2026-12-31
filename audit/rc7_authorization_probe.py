"""Offline control-flow audit. No device payloads, accounts, endpoints or radio."""
from pathlib import Path
import sys

from event_routes_probe import literal, route
from event_sequence_probe import Device
from vendor_dispatch_probe import Code, MODEL


def check(d):
    item, callback, error = 0x19A258, 0x1C3804, 0x1C37C4
    # Follow only the saved conditional branches; no command contents are read.
    def branch(body, pc, value):
        op, distance = d.ins(body, pc)
        assert op & 255 in (0x38, 0x39)
        return pc + (distance if bool(value) == (op & 255 == 0x39) else 2)

    assert literal(d, item, 0x3A1) == "00"
    d.call(item, 0x3A9, "java/lang/String", "equalsIgnoreCase")
    d.call(item, 0x3BB, "com/blankj/utilcode/util/NetworkUtils", "isConnected")
    d.call(item, 0x3D6, "com/dc/bm7_tracker/retrifit/ApiStores", "checkMac")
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
    check(Code(Path(sys.argv[1]), "classes.dex"))
