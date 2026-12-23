"""Offline application-error callback checks and synthetic SQLite replay."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from action_path_probe import APP, DAO, string
from storage_probe import statements
from vendor_dispatch_probe import Code

DELETES = (
    (0x40B228, "BatteryInfo", "battery_info_table"),
    (0x40BF10, "Charge", "charge_test_table"),
    (0x40C590, "Crank", "crank_test_table"),
    (0x40CCDC, "GSP", "GPSLocation_Table"),
    (0x40D23C, "History", "History"),
    (0x40D920, "HistoryUpload", "HistoryUpload"),
    (0x40DD1C, "Real", "real_time_table"),
    (0x40E970, "Trip", "trip_table"),
)
RETAINED = {"Version_Table", "Record_Table", "Trip_Point_Table"}


def cleanup(d):
    assert d.ins(0x1B2C54, 7) == (0x213, 401)
    assert d.ins(0x1B2C54, 9) == (0x2333, 0x8F)
    d.call(0x1B2C54, 0x36, "rx", "a")
    d.call(0x1F796C, 0x2B, "nf", "b")
    d.call(0x1C1F78, 0x10, "android/bluetooth/BluetoothGatt", "disconnect")
    d.call(0x1F796C, 0x33, "android/os/Handler", "removeCallbacksAndMessages")
    d.call(0x1F796C, 0x37, "java/util/HashMap", "clear")
    for n, (item, owner, table) in enumerate(DELETES):
        pc = 0x3D + 7 * n
        d.call(0x1B2C54, pc, DAO + owner + "Dao", "deleteAll")
        assert d.ins(0x1B2C54, pc + 3, "B")[0] == 0x71
        assert string(d, item, 9) == table
        assert d.ins(item, 0xB, "H")[0] == 0x212
        d.call(item, 0xC, "android/database/sqlite/SQLiteDatabase", "delete")
        assert d.ins(item, 0xE, "H")[0] == 0x2210
        assert d.ins(item, 0x10) == (0x3D, 3)
        assert d.ins(item, 0x13, "H")[0] == d.ins(item, 0x27, "H")[0] == 0x30F
        # Single try item covers the delete, with Exception caught at PC 0x14.
        assert d.read(item + 6, "H") == (1,)
        assert d.word(item + 12) == 40
        off = item + 16 + 80
        assert d.read(off, "IHHBB") == (1, 15, 1, 1, 1)
        pos, typ = d.leb(off + 10)
        assert d.typename(typ) == "Ljava/lang/Exception;"
        assert d.leb(pos)[1] == 0x14
    print("PASS conditional handle teardown and eight unfiltered DAO deletions")


def replay(d, failed=None):
    # Only exercise SQL scope. The catch below models a DAO returning false.
    with closing(sqlite3.connect(":memory:")) as db:
        for sql in statements(d.data):
            db.execute(sql)
        tables = {
            r[0]
            for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        assert tables == RETAINED | {table for _, _, table in DELETES}
        for table in tables:
            col = "mac_list" if table == "GPSLocation_Table" else "mac"
            db.executemany(
                f'INSERT INTO "{table}" ({col}) VALUES (?)',
                [("fixture-A",), ("fixture-B",)],
            )
        if failed:
            db.execute(f"""CREATE TRIGGER fail_one BEFORE DELETE ON "{failed}"
                        BEGIN SELECT RAISE(ABORT, 'fixture'); END""")
        errors = []
        for _, _, table in DELETES:
            try:
                db.execute(f'DELETE FROM "{table}"')
            except sqlite3.IntegrityError:
                errors.append(table)
        assert errors == ([failed] if failed else [])
        for table in tables:
            expected = 2 if table in RETAINED or table == failed else 0
            assert db.execute(f'SELECT count(*) FROM "{table}"').fetchone() == (
                expected,
            )
    print("PASS synthetic two-address cleanup", failed or "all eight succeeded")


def observers(d):
    for pc, code in ((0x80, 12), (0x90, 13)):
        assert d.ins(0x1B2C54, pc) == (0x13, code)
    assert d.field(d.ins(0x1B2C54, 0x82)[1])[2] == "FALSE"
    for pc in (0x87, 0x95):
        d.call(0x1B2C54, pc, "i40", "e")
    assert d.ins(0x2892D0, 4) == (0x232, 15)
    d.call(0x2892D0, 0x13, "ph1", "onResume")
    assert string(d, 0x289310, 7) == "language_code"
    assert d.ins(0x2969D0, 7, "H")[0] == 0x212
    d.call(0x2969D0, 8, "rn1", "p")
    assert d.ins(0x2969F8, 8) == (0x438, 0x1B)
    d.call(0x2969F8, 0x29, "androidx/viewpager2/widget/ViewPager2", "d")
    assert d.ins(0x2969F8, 0x32) == (0x13, 32)
    assert d.ins(0x40967C, 0x18) == (0x8232, 0x299)
    d.call(0x40967C, 0x2C0, "rx", "c")
    assert d.ins(0x40967C, 0x2C4) == (0x4133, 6)
    for pc, name in ((0x2C6, "g"), (0x2CA, "f"), (0x2CE, "f")):
        d.call(0x40967C, pc, APP + "ble/BleService", name)
    for item, pc in (
        (0x406F7C, 0xD),
        (0x19BD6C, 0x53),
        (0x1C1024, 0x434),
        (0x411538, 0x85),
        (0x415D58, 0x3F),
    ):
        assert string(d, item, pc) == "user_ssid"
        d.call(item, pc + 2, "com/blankj/utilcode/util/SPUtils", "getString")
    d.call(0x41175C, 0xF7, DAO + "BatteryInfoDao", "hasBattery")
    assert d.ins(0x41175C, 0xFB) == (0xA39, 6)
    for pc in (0xFD, 0x101):
        d.call(0x41175C, pc, APP + "mvp/main/activity/MainActivity", "s")
    assert d.ins(0x411B2C, 6) == (0x213, 37)
    d.call(0x411B2C, 0xF, "i40", "e")
    d.call(0x1B9F0C, 0x4A, "re", "v")
    d.call(0x2A6768, 0x11E, "et1", "t")
    assert d.ins(0x2A6E8C, 0x33) == (0x739, 0x59)
    print("PASS event dispatch, display, scan gates and five session readers")


if __name__ == "__main__":
    dex = Code(Path(sys.argv[1]), "classes.dex")
    cleanup(dex)
    replay(dex)
    replay(dex, "crank_test_table")
    observers(dex)
