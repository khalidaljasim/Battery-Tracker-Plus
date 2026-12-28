"""Replay selected Android packet routing instructions, without a device or JVM."""

import sys
from itertools import product
from pathlib import Path

from vendor_dispatch_probe import Code

BODIES = {
    0x41B27C: "application",
    0x41B2A4: "application",
    0x40BF9C: "dao",
    0x40C744: "dao",
    0x40C2C0: "dao",
    0x40CA88: "dao",
}


def literal(d, item, pc):
    op, ref = d.ins(item, pc)
    assert op & 255 == 0x1A
    return d.string(ref)


def bodies(d):
    d.call(0x41B27C, 0, "androidx/appcompat/app/AppCompatActivity", "<init>")
    d.call(0x41B27C, 5, "java/util/ArrayList", "<init>")
    page = 0x41B2A4
    assert d.ins(0x41B27C, 8)[1] == d.ins(page, 15)[1]
    for pc, name in zip((12, 22, 30), ("ql1", "rl1", "sl1")):
        d.call(page, pc, name, "<init>")
    pager = "androidx/viewpager2/widget/ViewPager2"
    d.call(page, 0x2F, pager, "setAdapter")
    d.call(page, 0x39, pager, "setOffscreenPageLimit")
    d.call(page, 0x43, pager, "setUserInputEnabled")
    assert d.ins(page, 0x38)[0] == 0x3112 and d.ins(page, 0x42)[0] == 0x112
    assert literal(d, page, 0x4A) == "mac"
    d.call(page, 0x4C, "android/content/Intent", "getStringExtra")
    for read, save, table, blob in (
        (0x40BF9C, 0x40C2C0, "charge_test_table", "data"),
        (0x40C744, 0x40CA88, "crank_test_table", "databean"),
    ):
        d.call(read, 0, "android/text/TextUtils", "isEmpty")
        assert literal(d, read, 8) == literal(d, save, 0x3F) == blob
        assert literal(d, read, 0x1C) == literal(d, save, 0x69) == table
        assert literal(d, read, 0x1E) == "mac=?"
        assert literal(d, read, 0x21) == "test_time DESC"
        d.call(read, 0x29, "android/database/Cursor", "moveToNext")
        d.call(read, 0x41, "java/io/ObjectInputStream", "readObject")
        d.call(read, 0x60, "android/database/Cursor", "close")
        d.call(save, 13, "java/io/ObjectOutputStream", "writeObject")
        d.call(save, 0x6C, "android/database/sqlite/SQLiteDatabase", "replace")
        assert d.ins(save, 0x6F)[0] == 14


def route(d, flags, prefix):
    # Interpret only the post-decode prefix dispatcher. Stop at branch entry.
    item = 0x19A258
    pc = 0x180
    regs = {0: literal(d, item, 0x124), 3: prefix}
    ends = {
        0x18C: "preflight", 0x1F2: "curve", 0x244: "history",
        0x2D3: "version", 0x406: "profile", 0x442: "authorization",
        0x477: "crank", 0x4D3: "first", 0x4F5: "second", 0x517: "final",
        0x53A: "history_header", 0x5AE: "other",
    }
    for _ in range(64):
        if pc in ends:
            return ends[pc]
        word, arg = d.ins(item, pc)
        op, dest = word & 255, word >> 8
        if op == 0x55:
            owner, kind, field = d.field(arg)
            assert (owner, kind, dest >> 4) == ("Lbg;", "Z", 4)
            regs[dest & 15] = flags[field]
            pc += 2
        elif op == 0x1A:
            regs[dest] = d.string(arg)
            pc += 2
        elif op == 0x6E:
            d.call(item, pc, "java/lang/String", "startsWith")
            operands = d.ins(item, pc + 2)[0]
            result = regs[operands & 15].startswith(regs[operands >> 4 & 15])
            pc += 3
        elif op == 0x0A:
            regs[dest] = result
            pc += 1
        elif op in (0x38, 0x39):
            pc += arg if bool(regs[dest]) == (op == 0x39) else 2
        elif op in (0x12, 0x13):
            pc += op - 0x11  # substring bounds outside the prefix predicates
        else:
            raise AssertionError((hex(pc), hex(op)))
    raise AssertionError("Dispatch did not terminate")


def transitions(d):
    item = 0x19A258
    for pc, field in ((0x41E, "p"), (0x586, "j"), (0x58A, "j"),
                      (0x58C, "k"), (0x593, "i"), (0x4C1, "h"), (0x223, "h")):
        assert d.field(d.ins(item, pc)[1]) == ("Lbg;", "Z", field)
    assert literal(d, item, 0x493) == "FF"
    assert literal(d, item, 0x211) == "FFFFFE"
    assert literal(d, item, 0x182) == "FFFEFE"
    for pc, target in ((0x420, 0x42D), (0x466, 0x636), (0x499, 0x4C1),
                       (0x217, 0x636), (0x221, 0x636), (0x588, 0x593)):
        op, distance = d.ins(item, pc)
        assert op & 255 == (0x39 if pc in (0x420, 0x466) else 0x38)
        assert pc + distance == target
    for pc, name in ((0x435, "j"), (0x46A, "l"), (0x229, "c"),
                     (0x52F, "b"), (0x1DB, "i"), (0x1D2, "h")):
        d.call(item, pc, "bg", name)
    assert d.ins(0x1C6338, 0x168)[1] == 500
    d.call(0x1C6338, 0x16C, "io/reactivex/Observable", "timer")
    assert d.ins(0x1C5D78, 0x7C, "HI")[1] == 120000
    assert d.ins(0x1C5D78, 0x83, "HI")[1] == 51840
    for click, dispose in ((0x293664, 0x29371C), (0x293968, 0x293A24),
                           (0x293C38, 0x293CF4)):
        d.call(click, 0x12, "rx", "g")
        assert d.ins(click, 0x11)[0] == 0x312
        d.call(dispose, 15, "io/reactivex/disposables/Disposable", "dispose")
    for pc in (0x61, 0x90):
        d.call(0x293394, pc, "androidx/viewpager2/widget/ViewPager2", "d")
    d.call(0x293394, 0x32, "android/app/Activity", "finish")
    send = 0x1C19B0
    assert d.ins(send, 0x77)[1] == 100
    assert d.ins(send, 0x79)[1] == 0xFF00
    assert d.ins(send, 0x81)[1] == 10
    assert d.ins(send, 0x97)[0] == 0x3212
    d.call(send, 0xAD, "nf", "b")
    d.call(send, 0xC5, "nf", "g")
    assert d.ins(send, 0xC8)[0] == 0x328  # skip to outer return
    assert d.ins(send, 0x7D)[1] == d.ins(0x1C1FE8, 0x2E)[1]


def compare_rc6(d):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7"))
    from advanced_toolkit.capture import Capture, capture_request
    from advanced_toolkit.protocol import encrypt_command

    assert capture_request("history", 10).hex() == "d1550500000000000a"
    assert capture_request("cranking").hex() == "d15503"
    for stage in range(1, 4):
        assert capture_request(f"charging_stage_{stage}").hex() == f"d155040{stage}"

    def packet(value):
        return encrypt_command(bytes.fromhex(value))

    c = Capture("cranking")
    c.feed(packet("d1550301"))
    initial = bytes(c.payload)
    assert initial.startswith(bytes.fromhex("d1550301"))
    for code in ("D15507", "D15505"):
        c.feed(packet(code))
        assert bytes(c.payload) == initial
    final = "D1550403010528053C000A"
    assert route(d, dict(k=False, h=True, i=False), final) == "curve"
    c.feed(packet(final))
    assert c.payload[len(initial):].startswith(bytes.fromhex(final))
    assert c.outcome == "pending"
    print("PASS five request encodings and synthetic interleaved crank stream")


def check(d):
    compare_rc6(d)
    transitions(d)
    bodies(d)
    cases = {"01": "version", "02": "authorization", "03": "crank",
             "0401": "first", "0402": "second", "0403": "final",
             "05": "history_header", "07": "other", "08": "profile"}
    for k, h, i in product((False, True), repeat=3):
        for code, normal in cases.items():
            expected = normal
            if code != "07":
                if k:
                    expected = "preflight"
                elif h and code != "05":
                    expected = "curve"
                elif i:
                    expected = "history"
            actual = route(d, dict(k=k, h=h, i=i), "D155" + code)
            assert actual == expected, (k, h, i, code, actual)
    print("PASS 72 DEX dispatch cases and six named bodies")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    check(Code(Path(sys.argv[1]), "classes.dex"))
