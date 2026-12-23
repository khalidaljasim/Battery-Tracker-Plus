"""Follow local profile removal, event admission and cache reuse on Android."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from action_path_probe import DAO, INFO, packed, string
from recovery_path_probe import DELETES
from removal_probe import ITEMS
from storage_probe import statements
from vendor_dispatch_probe import Code

SQL = "android/database/sqlite/SQLiteDatabase"
A, B = "02:00:00:00:00:AA", "02:00:00:00:00:BB"
DAY = "2025-03-10"


def trace(d):
    assert packed(d, 0x1E7E68, 4, 6) == 0x39
    d.call(0x1E7E68, 0x54, "lv1", "h")
    for pc, dao in ((0x95, "VersionDao"), (0x9C, "RecordDao")):
        d.call(0x1E7E68, pc, DAO + dao, "delete")
        assert d.ins(0x1E7E68, pc + 3, "B")[0] == 0x71
    for item in (0x40C514, 0x40BE94, 0x4104C8, 0x40E1A4):
        d.call(item, 0x11, SQL, "delete")
        assert d.ins(item, 0x2C, "H")[0] == 0x30F
        off = item + 16 + 2 * (d.word(item + 12) + (d.word(item + 12) % 2))
        assert d.read(off, "IHHBB") == (1, 0x14, 1, 1, 1)
        pos, typ = d.leb(off + 10)
        assert d.typename(typ) == "Ljava/lang/Exception;" and d.leb(pos)[1] == 0x19
    for pc in (0x6B, 0x72):
        assert d.ins(0x1E7E68, pc + 3, "B")[0] == 0x71
    for item in (0x40C744, 0x40BF9C):
        assert (
            string(d, item, 0x1E) == "mac=?"
            and string(d, item, 0x21) == "test_time DESC"
        )
    for item in (0x412018, 0x412D44):
        d.call(item, 2, "lv1", "h")
    d.call(0x40B01C, 7, INFO, "getMac")
    d.call(0x40B4C4, 0x3F, SQL, "insert")
    d.call(0x4252FC, 0xB1, INFO, "getMac")
    d.call(0x40E454, 0x62, "java/util/List", "contains")
    d.call(0x1BA8A8, 0x5D, DAO + "VersionDao", "query")
    assert d.ins(0x1BA8A8, 0x63) == (0x438, 0x11)
    assert d.ins(0x1BA8A8, 0x78, "H")[0] == 0x412
    d.call(0x4106CC, 0x45, "java/lang/Float", "parseFloat")
    d.call(0x19A258, 0x37B, DAO + "VersionDao", "replace")
    d.call(0x1B9F0C, 0x141, "nm1", "O")
    for item, pc in ((0x40E290, 0x49), (0x4105B4, 0x4D)):
        d.call(item, pc, SQL, "replace")
    for item in (0x1C6644, 0x40A554):
        d.call(item, 0x92, DAO + "RecordDao", "replace")
    print(
        "PASS removal selector, formatted keys, first version binding, day filter and replacements"
    )


def profile_gate(d):
    item = 0x40B7A0
    assert string(d, item, 0x10) == "battery_info_table"
    assert string(d, item, 0x12) == "mac=?"
    d.call(item, 0x20, "android/database/Cursor", "moveToNext")
    assert d.ins(item, 4, "H")[0] == 0x112
    assert d.ins(item, 0x24) == (0x38, 10)
    assert d.ins(item, 0x31, "H")[0] == 0x111
    dispatch = 0x19A258
    count = d.word(dispatch + 12)
    tries = d.read(dispatch + 6, "H")[0]
    base = dispatch + 16 + 2 * (count + count % 2)
    start, length, offset = d.read(base + 16, "IHH")
    handler = base + 8 * tries + offset
    assert d.data[handler] == 1
    pos, typ = d.leb(handler + 1)
    assert d.typename(typ) == "Ljava/lang/Exception;"
    assert d.leb(pos)[1] == 0x631
    d.call(dispatch, 0x633, "java/lang/Throwable", "printStackTrace")
    assert d.ins(dispatch, 0x636, "H")[0] == 0xE
    for parser, pc, name, volt, save, dao in (
        (0x1C4080, 0x229, "c", 0xA9, 0xB9, "CrankDao"),
        (0x1C3E68, 0x52F, "b", 0x66, 0x76, "ChargeDao"),
    ):
        assert start <= pc < start + length
        d.call(dispatch, pc, "bg", name)
        assert d.read(parser + 6, "H") == (0,)
        d.call(parser, 6, DAO + "BatteryInfoDao", "getBatteryInfo")
        assert d.ins(parser, 6)[1] == 0x5EBA
        assert d.ins(parser, 9, "H")[0] == 0xC
        d.call(parser, volt, INFO, "getBatteryVolt")
        assert d.ins(parser, volt + 2, "H")[0] == 0
        d.call(parser, volt + 6, INFO, "getType")
        d.call(parser, save, DAO + dao, "replace")
    print(
        "PASS both event parsers require profile before save, dispatcher catches exception"
    )


def replay(d, mode):
    with closing(sqlite3.connect(":memory:")) as db:
        for sql in statements(d.data):
            db.execute(sql)

        def enroll(mac):
            db.execute("INSERT INTO battery_info_table(mac) VALUES (?)", (mac,))

        def version(mac, value):
            db.execute(
                "REPLACE INTO Version_Table(mac,version) VALUES (?,?)", (mac, value)
            )

        def flags(mac, day, value):
            db.execute(
                "REPLACE INTO Record_Table(mac,yyyyMMdd,batteryVolStatus) VALUES (?,?,?)",
                (mac, day, value),
            )

        def read(mac, day=DAY):
            row = db.execute(
                "SELECT version FROM Version_Table WHERE mac=?", (mac,)
            ).fetchone()
            dates = db.execute(string(d, 0x40E454, 0x48), (day,))
            return (
                float(row[0]) if row else None,
                [r[5] for r in dates if r[1] in [mac]],
            )

        for mac, v, flag in ((A, "2.2", 1), (B, "2.1", 0)):
            enroll(mac)
            version(mac, v)
            flags(mac, DAY, flag)
            flags(mac, "2025-03-09", flag)
            for table in ("crank_test_table", "charge_test_table"):
                db.executemany(
                    f"INSERT INTO {table}(mac,test_time) VALUES (?,?)",
                    [(mac, 10), (mac, 20)],
                )

        def latest(item, mac):
            table = string(d, item, 0x1C)
            assert table in ("crank_test_table", "charge_test_table")
            return db.execute(
                f"SELECT test_time FROM {table} WHERE mac=? ORDER BY test_time DESC",
                (mac,),
            ).fetchone()

        failed = mode if mode not in ("explicit", "401") else None
        if failed:
            assert failed in {string(d, item, 9) for item in ITEMS}
            db.execute(f"""CREATE TRIGGER fail_one BEFORE DELETE ON "{failed}"
                        BEGIN SELECT RAISE(ABORT, 'fixture'); END""")
        errors = []
        if mode == "401":
            for _, _, table in DELETES:
                db.execute(f'DELETE FROM "{table}"')
        else:
            for item in ITEMS:
                table = string(d, item, 9)
                assert table.isidentifier() and string(d, item, 11) == "mac=?"
                try:
                    db.execute(f'DELETE FROM "{table}" WHERE mac=?', (A,))
                except sqlite3.IntegrityError:
                    errors.append(table)
        assert errors == ([failed] if failed else [])
        assert (
            db.execute(
                "SELECT mac FROM battery_info_table WHERE mac=?", (A,)
            ).fetchone()
            is None
        )
        enroll(A)
        assert read(A) == (
            2.2 if mode in ("401", "Version_Table") else None,
            [1] if mode in ("401", "Record_Table") else [],
        )
        assert read(A.lower()) == (None, [])
        assert read(A.replace(":", "")) == (None, [])
        for item in (0x40C744, 0x40BF9C):
            assert latest(item, A) == (
                (20,) if failed == string(d, item, 0x1C) else None
            )
            assert latest(item, B) == (None if mode == "401" else (20,))
        version(A, "2.1")
        flags(A, DAY, 0)
        assert read(A) == (2.1, [0])
        assert read(A, "2025-03-09")[1] == (
            [1] if mode in ("401", "Record_Table") else []
        )
        assert read(B) == (2.1, [0])
        print(
            "PASS synthetic",
            mode,
            "same-address re-add, independent replacements and test retention",
        )


if __name__ == "__main__":
    dex = Code(Path(sys.argv[1]), "classes.dex")
    trace(dex)
    profile_gate(dex)
    for scenario in (
        "explicit",
        "401",
        "Version_Table",
        "Record_Table",
        "crank_test_table",
        "charge_test_table",
    ):
        replay(dex, scenario)
