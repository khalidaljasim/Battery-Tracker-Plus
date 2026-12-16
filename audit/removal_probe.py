"""Check the ten DAO predicates using the original DDL in disposable SQLite."""

import sqlite3
import struct
import sys
from pathlib import Path

from storage_probe import statements

ITEMS = (
    0x40B1AC,
    0x40BE94,
    0x40C514,
    0x40D1C0,
    0x40D8A4,
    0x40DCA0,
    0x40E1A4,
    0x40E8F4,
    0x40FF3C,
    0x4104C8,
)


def run(root):
    data = (root / "apk-audit/classes.dex").read_bytes()
    pool = struct.unpack_from("<I", data, 60)[0]

    def literal(item, pc):
        opcode, index = struct.unpack_from("<HH", data, item + 16 + pc * 2)
        assert opcode & 255 == 26
        pos = struct.unpack_from("<I", data, pool + index * 4)[0]
        return data[pos + 1 : pos + 1 + data[pos]].decode("ascii")

    db = sqlite3.connect(":memory:")
    try:
        for sql in statements(data):
            db.execute(sql)
        seen = set()
        db.execute("insert into GPSLocation_Table(mac_list) values ('A,B')")
        for item in ITEMS:
            table = literal(item, 9)
            where = literal(item, 11)
            assert where == "mac=?" and table.isidentifier() and table not in seen
            seen.add(table)
            db.executemany(f"insert into {table}(mac) values (?)", [("A",), ("B",)])
            assert (
                db.execute(f"delete from {table} where {where}", ("A",)).rowcount == 1
            )
            assert db.execute(f"select mac from {table}").fetchall() == [("B",)]
        assert db.execute("select mac_list from GPSLocation_Table").fetchall() == [
            ("A,B",)
        ]
        print(
            "Ten DAO predicates isolated the selected device. Shared GPS row retained."
        )
    finally:
        db.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
