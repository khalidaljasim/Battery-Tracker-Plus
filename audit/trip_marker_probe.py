"""Trace history marker candidates and the latest-start barrier query."""

import sqlite3
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from storage_probe import statements

src, stage = map(Path, sys.argv[1:])
sys.path.insert(0, str(stage / "custom_components/bm7"))
from advanced_toolkit.history import decode_records

db = sqlite3.connect(":memory:")
for sql in statements((src / "apk-audit/classes.dex").read_bytes()):
    db.execute(sql)


def latest():
    for mark, stamp in db.execute(
        "SELECT mark,time FROM Trip_Point_Table WHERE mac=? ORDER BY time DESC", ("A",)
    ):
        if int(mark) in (2, 3):
            break
        if int(mark) == 1:
            return int(stamp)
    return -1


for stamp, mark, expected in [
    (100, 1, 100),
    (101, 2, -1),
    (102, 1, 102),
    (103, 3, -1),
    (103, 1, 103),
]:
    db.execute(
        "replace into Trip_Point_Table(mac,time,mark) values('A',?,?)", (stamp, mark)
    )
    assert latest() == expected
db.close()
anchor = datetime(2025, 1, 2, tzinfo=UTC)
for minute in (58, 59):
    event = anchor.replace(day=1, hour=23, minute=minute)
    epoch = int(event.timestamp()).to_bytes(4, "big")
    for sign in (0, 8):
        for a in (0, 499, 500, 501):
            raw = (
                bytes.fromhex("4b03214" + format(5 | sign, "x"))
                + epoch
                + a.to_bytes(2, "big")
                + bytes.fromhex("0010")
            )
            items = decode_records(
                raw, newest_first=True, first_timestamp=anchor, gap_observed_at=anchor
            )
            assert items[0].timestamp == event - timedelta(minutes=int(minute == 58))
            if a < 500:
                assert len(items) == 1 and items[0].apk_journey_marker_candidate == 2
                assert (items[0].motion_a_raw, items[0].motion_b_raw) == (a, 16)
            else:
                assert len(items) == 2 and items[0].apk_journey_marker_candidate == 3
                assert items[1].index == 2
print("Five latest-start SQLite cases and 16 staged flag-5 boundary fixtures passed")
