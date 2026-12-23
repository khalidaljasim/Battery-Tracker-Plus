"""Check Android test upload identity with synthetic SQLite interleavings."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from action_path_probe import APP, DAO, packed, string
from storage_probe import statements
from vendor_dispatch_probe import Code


def trace(d, crank):
    save, pending, owner, select, callback, dao = (
        (0x40CA88, 0x40C924, 0x40A360, 0, 3, "CrankDao")
        if crank
        else (0x40C2C0, 0x40C17C, 0x40A1B8, 1, 4, "ChargeDao")
    )
    d.call(save, 13, "java/io/ObjectOutputStream", "writeObject")
    assert [string(d, save, p) for p in (0x22, 0x2B, 0x44)] == [
        "mac",
        "test_time",
        "isupload",
    ]
    d.call(save, 0x6C, "android/database/sqlite/SQLiteDatabase", "replace")
    assert d.ins(save, 0x6F, "H")[0] == 14
    assert string(d, pending, 5 if crank else 11) == "isupload =?"
    assert string(d, pending, 7 if crank else 13) == "0"
    direct = packed(d, 0x1C3978, 5, select)
    retry = packed(d, 0x1C3308, 9, callback)
    for item, pc, flag, write in ((0x1C3978, direct, 17, 23), (0x1C3308, retry, 8, 14)):
        d.call(item, pc + 2, APP + "mvp/model/HttpResponse", "isSuccess")
        assert d.ins(item, pc + 6)[0] & 255 == 0x38
        op, field = d.ins(item, pc + flag)
        assert op & 255 == 0x5C and d.field(field)[2] == "isUpLoaded"
        d.call(item, pc + write, DAO + dao, "replace")
    d.call(0x1C3308, retry + 17, "java/util/List", "remove")
    d.call(0x1C3308, retry + 49, APP + "ble/BleService", "i" if crank else "h")
    test = 0x1D if crank else 0x18
    d.call(owner, test, DAO + "BatteryInfoDao", "isExist")
    assert d.ins(owner, test + 4)[0] & 255 == 0x39
    d.call(owner, test + 14, DAO + dao, "delete")
    d.call(owner, test + 17, "java/util/List", "remove")
    assert d.ins(0x40B3F8, 0x42) == (0x112, 0x10F)
    return string(d, save, 0x69), string(d, save, 0x3F)


def replay(d, table, blob):
    assert (table, blob) in {
        ("crank_test_table", "databean"),
        ("charge_test_table", "data"),
    }
    with closing(sqlite3.connect(":memory:")) as db:
        for sql in statements(d.data):
            db.execute(sql)

        def save(mac, t, payload, uploaded=0):
            db.execute(
                f"REPLACE INTO {table}(mac,test_time,{blob},isupload) VALUES(?,?,?,?)",
                (mac, t, payload, uploaded),
            )

        def rows():
            return db.execute(
                f"SELECT mac,test_time,{blob},isupload FROM {table} ORDER BY mac,test_time"
            ).fetchall()

        save("B", 10, b"peer")
        save("A", 10, b"first")
        save("A", 11, b"other")
        save("A", 10, b"new")
        assert len(rows()) == 3 and rows()[0][2:] == (b"new", "0")
        save("A", 10, b"first", 1)
        assert rows()[0][2:] == (b"first", "1")
        save("A", 10, b"first")
        assert rows()[0][3] == "0"
        db.execute(f"""CREATE TRIGGER fail BEFORE INSERT ON {table}
         WHEN NEW.isupload='1' BEGIN SELECT RAISE(ABORT,'fixture'); END""")
        try:
            save("A", 10, b"first", 1)
        except sqlite3.IntegrityError as exc:
            assert str(exc) == "fixture"
        else:
            raise AssertionError("failed acknowledgement was not exercised")
        assert rows()[0][3] == "0"
        db.execute("DROP TRIGGER fail")
        db.execute(f"DELETE FROM {table} WHERE mac=?", ("A",))
        assert rows() == [("B", 10, b"peer", "0")]
        save("A", 10, b"first", 1)
        assert rows() == [("A", 10, b"first", "1"), ("B", 10, b"peer", "0")]
        print(
            "PASS",
            table,
            "collision, stale acknowledgement, repeat, failed flag write, owner purge and late replace",
        )


if __name__ == "__main__":
    dex = Code(Path(sys.argv[1]), "classes.dex")
    for is_crank in (True, False):
        replay(dex, *trace(dex, is_crank))
