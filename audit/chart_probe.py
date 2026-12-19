"""Offline DEX endpoint checks and staged local-day chart fixtures."""

import runpy
import sqlite3
import struct
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from storage_probe import statements

src, stage = map(Path, sys.argv[1:])
data = (src / "apk-audit/classes.dex").read_bytes()
view = runpy.run_path(
    str(stage / "custom_components/bm7/advanced_toolkit/history_view.py")
)["view"]
db = sqlite3.connect(":memory:")
for sql in statements(data):
    db.execute(sql)


def operand(item, pc, fmt):
    return struct.unpack_from(fmt, data, item + 16 + 2 * pc)


assert operand(0x4247D8, 0x3D, "<4B") == (0xDA, 1, 0, 2)
assert operand(0x425930, 0x4A, "<BB") == (0x7B, 0)
op, delta = operand(0x424954, 0x18, "<Hi")
assert op == 0x617 and delta == 86399000
day_ms = 86400000
end_day = 1704412800000
for days in (1, 3, 5):
    start = end_day - (days - 1) * day_ms
    end = end_day + delta
    times = (
        start - 1,
        start,
        start + 119999,
        start + 120000,
        end,
        end + 1,
        end_day + day_ms,
    )
    db.execute("DELETE FROM History")
    db.executemany(
        "insert into History(mac,timeline) values (?,?)", [("A", str(t)) for t in times]
    )

    def read(begin, end=end):
        return [
            int(r[0])
            for r in db.execute(
                "select timeline from History where mac=? and timeline >=? and timeline <=? order by timeline ASC",
                ("A", str(begin), str(end)),
            )
        ]

    assert read(start) == list(times[1:-2])
    assert [(t - start) // 120000 for t in read(start)] == [0, 0, 1, 720 * days - 1]
    if days > 1:
        assert not read(end_day + (days - 1) * day_ms)
db.close()
print(
    "Three inclusive queries, collision indices and both inverted reset ranges confirmed"
)
zone = "America/New_York"
for date, count in [("2025-03-09", 690), ("2025-11-02", 750), ("2025-01-02", 720)]:
    midnight = (
        datetime.fromisoformat(date).replace(tzinfo=ZoneInfo(zone)).astimezone(UTC)
    )
    rows = {
        (midnight + timedelta(minutes=i * 2)).isoformat(): {
            "kind": "measurement",
            "flags": 0,
            "voltage_v": 12 + i / 1000,
            "soc_percent": i % 101,
            "temperature_c": (i % 71) - 10,
        }
        for i in range(-1, count + 1)
    }
    for series, low, high in [
        ("voltage", 12, 12 + (count - 1) / 1000),
        ("soc", 0, 100),
        ("temperature", -10, 60),
    ]:
        before = None
        seen = []
        for _ in range(3):
            part = view(
                rows,
                month=date[:7],
                timezone_name=zone,
                day=date,
                series=series,
                limit=300,
                before=before,
            )
            assert part["extrema"] == {"min": low, "max": high, "sample_count": count}
            seen.extend(p["timestamp"] for p in part["points"])
            before = part["next_before"]
            if before is None:
                break
        assert seen == sorted(rows, reverse=True)[1:-1]
    print(date, count, "points per series, all pages and extrema passed")

# Android draws a single visible line's extrema and labels a touched slot at
# its midpoint. Neither this presentation timestamp nor the sentinel is data.
assert operand(0x421444, 0x21F, "<Hh") == (0xB132, 4)
assert operand(0x421444, 0x255, "<Hf")[1] == -1001
assert operand(0x420580, 0x31, "<Hf")[1] == -1001
assert operand(0x421BCC, 0x7F, "<Hf")[1] == -1001
assert operand(0x421BCC, 10, "<4B")[-1] == 120
assert operand(0x421BCC, 13, "<Hh")[1] == 1000
assert operand(0x421BCC, 17, "<Hi")[1] == 60000
print("Android chart extrema gate, sentinel and midpoint operands confirmed")
