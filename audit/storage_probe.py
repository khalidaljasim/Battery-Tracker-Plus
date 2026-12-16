"""Replay only the known DBHelper.onCreate DDL against disposable SQLite."""

import hashlib
import json
import sqlite3
import struct
import sys
from pathlib import Path


def statements(data):
    source = json.loads(Path(__file__).with_name("COVERAGE.json").read_text())
    assert hashlib.sha256(data).hexdigest() == source["expected_hashes"]["classes.dex"]
    pool = struct.unpack_from("<I", data, 60)[0]
    for pc in range(0, 55, 5):
        offset = 0x40AC14 + 16 + 2 * pc
        opcode, index = struct.unpack_from("<HH", data, offset)
        assert opcode == 0x1A and data[offset + 4] == 0x6E
        pos = struct.unpack_from("<I", data, pool + 4 * index)[0]
        while data[pos] & 128:
            pos += 1
        sql = data[pos + 1 : data.index(b"\0", pos + 1)].decode("ascii")
        assert sql.startswith("CREATE TABLE IF NOT EXISTS ")
        yield sql


def run(root):
    conn = sqlite3.connect(":memory:")
    try:
        for sql in statements((root / "apk-audit/classes.dex").read_bytes()):
            conn.execute(sql)
        keys = [
            "mac,test_time",
            "mac,test_time",
            "mac",
            "mac",
            "mac,time",
            "mac,timeline",
            "mac,startTime",
            "mac_list,time",
            "mac",
            "mac,yyyyMMdd",
            "mac,time",
        ]
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name!='sqlite_sequence' ORDER BY rowid"
            )
        ]
        assert len(tables) == 11
        for table, key in zip(tables, keys, strict=True):
            values = ["A"] + ["123"] * key.count(",")
            insert = f'REPLACE INTO "{table}" ({key}) VALUES ({",".join("?" for _ in values)})'
            for identity in ("A", "A", "B"):
                values[0] = identity
                conn.execute(insert, values)
            count = conn.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
            assert count == (3 if table == "GPSLocation_Table" else 2), table
        for stamp in (94, 95, 100, 105, 106):
            conn.execute(
                "INSERT INTO crank_test_table(mac,test_time) VALUES('C',?)", (stamp,)
            )
        assert conn.execute(
            "SELECT test_time FROM crank_test_table WHERE mac=? AND test_time<=? AND test_time>=? ORDER BY test_time",
            ("C", 105, 95),
        ).fetchall() == [(95,), (100,), (105,)]
        print(
            "11 synthetic conflict/isolation checks and inclusive crank window passed"
        )
    finally:
        conn.close()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
