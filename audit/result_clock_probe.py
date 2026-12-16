"""Compare Android test keys with staged event and receipt clocks."""

import sqlite3
import sys
from pathlib import Path

from storage_probe import statements

src, stage = map(Path, sys.argv[1:])
sys.path.insert(0, str(stage / "custom_components/bm7"))
from advanced_toolkit import protocol, result_archive

db = sqlite3.connect(":memory:")
for sql in statements((src / "apk-audit/classes.dex").read_bytes()):
    db.execute(sql)
rows = {}


def add(kind, ms, body, expected):
    global rows
    received = f"2025-01-01T00:00:00.{ms:03}+00:00"
    raw = bytes.fromhex(body)
    capture = {
        "kind": kind,
        "outcome": "response_candidate"
        if kind != "cranking"
        else "end_marker_candidate",
        "frames_hex": [
            protocol.encrypt_command(raw[i : i + 16]).hex()
            for i in range(0, len(raw), 16)
        ],
    }
    capture["frame_times_ms"] = list(range(len(capture["frames_hex"])))
    item = result_archive.candidate({"received_at": received, "capture": capture})
    assert item is not None
    if kind == "cranking":
        assert item["device_timestamp_raw"] == 1
        table = "crank_test_table"
        when = 1000
    else:
        assert item["device_timestamp_raw"] is None
        table = "charge_test_table"
        when = (1735689600000 + ms) // 1000 * 1000
    db.execute(f"replace into {table}(mac,test_time) values ('A',?)", (when,))
    rows, status = result_archive.add(rows, item)
    assert status == expected


ok = "archived_candidate"
for i in [1, 999]:
    add("charging_stage_3", i, "d1550403010528053c000a", ok)
for i, volt, reason in [(1, "0384", ok), (2, "0384", "duplicate"), (3, "0385", ok)]:
    add("cranking", i, "d1550301" + volt + "012c00000001 fffffe 38438e fffefe", reason)
for table in ("charge_test_table", "crank_test_table"):
    assert db.execute(f"select count(*) from {table}").fetchone() == (1,)
db.close()
assert len(rows) == 4 and result_archive.restore(rows) == rows
assert (
    sum(
        row["conflicting_event_candidate"]
        for row in result_archive.page(rows)["records"]
    )
    == 2
)
print(
    "Android schema retained two keys. Staged restore retained two distinct charge receipts and both conflicting crank payloads."
)
