"""Separate Android stall-time cursor behavior from local HA paging."""

import sqlite3
import sys
from datetime import UTC, datetime
from pathlib import Path

from storage_probe import statements

src, stage = map(Path, sys.argv[1:])
sys.path.insert(0, str(stage / "custom_components/bm7"))
from advanced_toolkit.journey_archive import rebuild
from advanced_toolkit.journey_view import view

db = sqlite3.connect(":memory:")
for sql in statements((src / "apk-audit/classes.dex").read_bytes()):
    db.execute(sql)
base = 1704067200000
end = base + 86400000 - 1000


def put(start, stop, kind=0):
    db.execute(
        "insert into trip_table(mac,startTime,stallTime,type) values ('A',?,?,?)",
        (str(start), str(stop), kind),
    )


def page(cursor):
    return [
        int(t)
        for (t,) in db.execute(
            "select startTime from trip_table where mac=? and startTime>=? and stallTime<? and type=? order by startTime DESC limit 20",
            ("A", str(base), str(cursor), 0),
        )
    ]


def totals():
    return db.execute(
        "select count(*) from trip_table where mac=? and startTime>=? and startTime<=?",
        ("A", str(base), str(end)),
    ).fetchone()[0]


for i in range(21):
    put(base + 2000 * i, base + 2000 * i + 1000)
put(base + 42000, end)
put(base + 44000, end + 1, 1)
first = page(end)
assert len(first) == 20 and first[-1] == base + 2000
assert page(first[-1]) == [base] and totals() == 23
db.execute(
    "update trip_table set stallTime=? where startTime=?", (str(first[-1]), str(base))
)
assert not page(first[-1]) and totals() == 23
db.close()
print(
    "SQLite page limit, cross-boundary omission, mixed counts and adjacent stall omission confirmed"
)
stamp = datetime.fromtimestamp(base / 1000, UTC).isoformat()
journeys = {f"j{i:02}": {"start": stamp, "duration_seconds": i + 1} for i in range(21)}


def query(**kw):
    return view(journeys, {}, month="2024-01", timezone_name="UTC", limit=20, **kw)


p = query()
assert (
    p["total"] == 21
    and p["duration_seconds_candidate"] == 231
    and p["next_offset"] == 20
)
args = {"offset": 20, "revision": p["revision"]}
q = query(**args)
assert [r["journey_id"] for r in p["rows"] + q["rows"]] == sorted(
    journeys, reverse=True
)
assert q["next_offset"] is None
journeys["j00"]["duration_seconds"] = 2
try:
    query(**args)
except ValueError as error:
    assert "changed" in str(error)
else:
    raise AssertionError("stale page accepted")
print(
    "Synthetic staged view retained 21 tied starts, whole-set duration and rejected stale revision"
)


def slot(i):
    return datetime.fromtimestamp(base / 1000 + 120 * i, UTC).isoformat()


points = {
    slot(i): {"index": i, "raw_hex": "", "kind": kind}
    for i, kind in enumerate(("engine_start", "measurement", "engine_stop"))
}
key = slot(0) + "/" + slot(2)
assert rebuild(points, {}, {}, {})["journeys"][key]["duration_seconds"] == 240
for barrier in ("before", "after"):
    assert not rebuild(points, {slot(1) + "/" + barrier: True}, {}, {})["journeys"]
for omitted in points:
    assert not rebuild({k: r for k, r in points.items() if k != omitted}, {}, {}, {})[
        "journeys"
    ]
prior = {key: {"duration_seconds": 240}}
result = rebuild(
    points,
    {},
    {slot(1): {"timestamp": slot(1), "kind": "measurement", "raw_hex": "4b000000"}},
    prior,
)
assert (
    result["reason"] == "candidate_conflict"
    and result["journeys"] == prior
    and result["points"] == points
)
print(
    "Staged rebuild verified complete pair, two barriers, three missing slots and conflict rollback"
)
