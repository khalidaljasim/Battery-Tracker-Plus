"""Offline workflow model. DEX prefix routing, parser slices and SQLite schema.
Synthetic prerequisites, callbacks, clocks and rows. No Android runtime or radio.
"""

import json
import sqlite3
import sys
from pathlib import Path

from action_path_probe import packed
from event_parser_probe import CHARGE, CRANK, parse
from event_routes_probe import literal, route
from vendor_dispatch_probe import Code


def exception_checks(d):
    # Inspect DEX try_item ranges and typed handler offsets independently.
    for item, pc, exception, target in [
        (0x19A258, 0x229, "java/lang/Exception", 0x631),
        (0x19A258, 0x52F, "java/lang/Exception", 0x631),
        (0x194118, 0x173, "java/lang/Exception", 0x177),
        (0x40CA88, 13, "java/io/IOException", 0x70),
        (0x40C2C0, 13, "java/io/IOException", 0x70),
        (0x40C744, 0x41, "java/lang/Exception", 0x49),
        (0x40BF9C, 0x41, "java/lang/Exception", 0x49),
    ]:
        count = d.read(item + 6, "H")[0]
        n = d.word(item + 12)
        start = item + 16 + 2 * (n + n % 2)
        entries = [d.read(start + 8 * i, "IHH") for i in range(count)]
        (offset,) = [off for base, size, off in entries if base <= pc < base + size]
        p, size = d.leb(start + 8 * count + offset)
        assert size == 1
        p, typ = d.leb(p)
        assert d.typename(typ) == "L" + exception + ";" and d.leb(p)[1] == target
    for item in (CRANK, CHARGE, 0x412BCC):
        assert d.read(item + 6, "H")[0] == 0
    d.call(0x19A258, 0x633, "java/lang/Throwable", "printStackTrace")
    d.call(CRANK, 0xC8, "yh0", "k")
    d.call(CRANK, 0xD6, "i40", "e")
    d.call(CHARGE, 0x82, "i40", "e")
    d.call(0x194118, 0x173, "yh0", "k")
    for click in (0x293664, 0x293968, 0x293C38):
        assert [d.ins(click, pc)[1] for pc in (0x29, 0x2D, 0x33)] == [1, 0, 7]
    for item in (0x293328, 0x29337C):
        assert d.ins(item, 2, "H")[0] == 14


class Device:
    def __init__(self, dex, db, address):
        self.dex, self.db, self.address = dex, db, address
        self.ready = False
        self.flags = {"h": False, "k": False, "i": False}
        self.profile = True
        self.page = None
        self.packets = ""

    def disconnect(self):
        self.ready = False

    def connect(self):
        self.ready = True
        self.flags = {"h": False, "k": False, "i": False}
        self.packets = ""

    def history_exit(self, v, w):
        # Resolve the two actual conditional jump destinations.
        pc = 4
        for value in (v, w):
            op, offset = self.dex.ins(0x1C5F70, pc + 3)
            assert op == 0x238
            if value:
                return "skip" if pc == 4 else "trip"
            pc += 3 + offset
        assert pc == 0x1CF
        return "crank"

    def synchronize(self, auth_status, profile_pending, count, chart=False, trip=False):
        if not self.ready:
            return "offline"
        if auth_status or not profile_pending:
            return "blocked"
        if count <= 0:
            return self.history_exit(False, trip)
        self.flags["k"] = True
        assert route(self.dex, self.flags, "01FFFEFE") == "preflight"
        self.flags["k"] = False
        self.flags["i"] = True
        assert route(self.dex, self.flags, "01FFFEFE") == "history"
        self.flags["i"] = False
        return self.history_exit(chart, trip)

    def start_test(self):
        if self.ready:
            self.page = 1

    def tap_and_tick(self, destroy_at=None):
        d = self.dex
        assert self.page in (1, 2, 3)
        click = (0x293664, 0x293968, 0x293C38)[self.page - 1]
        selector = d.ins(click, 0x3B)[0] >> 12
        base = packed(d, 0x1C2734, 4, selector) if selector < 4 else 7
        assert d.ins(0x1C2734, base + 6)[0] & 255 == 0xBC
        ticks = []
        for tick in range(d.ins(click, 0x33)[1]):
            if tick == destroy_at:
                self.page = None
                return ticks
            remaining = d.ins(0x1C2734, 2)[1] - tick
            ticks.append(remaining)
            if remaining == 0:
                tag = d.ins(click, 0x11 if self.page == 1 else 0x4D)[0] >> 12
                observer = packed(d, 0x293394, 11, tag) if tag < 2 else 14
                if observer == 14:
                    self.page = None
                else:
                    self.page = 1 + (d.ins(0x293394, observer + 42)[0] >> 12)
        return ticks

    def receive(self, packet, now=1234567):
        path = route(self.dex, self.flags, packet)
        if path == "crank":
            if packet[6:8] == "FF":
                return "live"
            self.packets = packet
            self.flags["h"] = True
            return "wait"
        if path == "curve":
            self.packets += packet
            if not all(m in self.packets for m in ("FFFFFE", "FFFEFE")):
                return "wait"
            self.flags["h"] = False
            packet = self.packets
        elif path != "final":
            return path
        try:
            data = parse(self.dex, CRANK if path == "curve" else CHARGE, packet, now)
        except (OverflowError, IndexError):
            return "parse exception"
        if not self.profile:
            return "missing profile"
        table, blob = (
            ("crank_test_table", "databean")
            if path == "curve"
            else ("charge_test_table", "data")
        )
        self.db.execute(
            f"REPLACE INTO {table} (mac,test_time,{blob}) VALUES(?,?,?)",
            (self.address, data["testTimestamp"], json.dumps(data)),
        )
        return "live" if path == "curve" else "result"

    def latest(self, item):
        table, blob, where, order = [
            literal(self.dex, item, i) for i in (28, 8, 30, 33)
        ]
        row = self.db.execute(
            f"SELECT {blob} FROM {table} WHERE {where} ORDER BY {order}",
            (self.address,),
        ).fetchone()
        return json.loads(row[0]) if row else None


def check(d):
    exception_checks(d)
    db = sqlite3.connect(":memory:")
    for pc in (0, 5):
        db.execute(literal(d, 0x40AC14, pc))
    a, b = [Device(d, db, x) for x in ("A", "B")]
    assert a.synchronize(0, True, 10) == "offline"
    a.connect()
    assert a.synchronize(1, True, 10) == a.synchronize(0, False, 10) == "blocked"
    assert a.synchronize(0, True, 10, True) == "skip"
    assert a.synchronize(0, True, 0, True) == "crank"
    assert a.synchronize(0, True, 10, trip=True) == "trip"
    assert a.synchronize(0, True, 10) == "crank"
    crank, charge = 0x40C744, 0x40BF9C
    header = "D1550301044C01FE00000001"
    assert a.receive(header) == "wait"
    assert a.receive("D15507") == "other"
    assert a.receive("FFFFFE44C500") == "wait"
    assert a.latest(crank) is None
    a.disconnect()
    a.connect()
    assert a.receive("FFFEFE") == "other"
    assert a.latest(crank) is None
    assert a.receive(header) == "wait"
    assert a.receive("FFFFFE44C500") == "wait"
    assert a.receive("FFFEFE") == "live"
    assert a.receive("D15503FF") == "live"
    a.disconnect()
    assert a.latest(crank)["duration"] == 510 and b.latest(crank) is None
    b.connect()
    assert b.receive(header.replace("01FE", "02BC")) == "wait"
    assert b.receive("FFFFFE44C500FFFEFE") == "live"
    assert b.latest(crank)["duration"] == 700
    assert a.latest(crank)["duration"] == 510
    b.disconnect()
    a.connect()
    assert a.receive(header) == "wait"
    assert a.receive("FFFEFEFFFFFE") == "parse exception" and not a.flags["h"]
    assert a.latest(crank)["duration"] == 510
    b.start_test()
    assert b.page is None
    a.start_test()
    assert a.tap_and_tick(destroy_at=2) == [6, 5]
    assert a.page is None and a.latest(charge) is None
    a.start_test()
    for stage in (1, 2, 3):
        assert a.page == stage
        assert a.tap_and_tick() == [6, 5, 4, 3, 2, 1, 0]
        if stage < 3:
            assert a.receive("D155040" + str(stage)) == (
                "first" if stage == 1 else "second"
            )
        assert a.latest(charge) is None  # timer alone cannot save
    assert a.page is None
    final = "D155040301056705460003"
    assert a.receive(final) == "result"
    assert a.latest(charge)["rippleVolt"] == 3
    assert a.receive(final[:-1] + "4", 1234999) == "result"
    assert db.execute("SELECT count(*) FROM charge_test_table").fetchone() == (1,)
    assert a.latest(charge)["rippleVolt"] == 4
    b.connect()
    b.profile = False
    assert b.receive(final) == "missing profile" and b.latest(charge) is None
    db.close()
    print(
        "PASS exception tables, synthetic sync, interruption, two devices, SQLite and late result"
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    check(Code(Path(sys.argv[1]), "classes.dex"))
