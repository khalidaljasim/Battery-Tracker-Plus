"""Reproduce candidate limitations on the private stage, not release acceptance."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "custom_components/bm7"))
from advanced_toolkit import app_records, journey_archive, journey_view


def stamp(minutes):
    return (datetime(2025, 1, 1, tzinfo=UTC) + timedelta(minutes=minutes)).isoformat()


def build(shift, prior):
    points = {
        stamp(shift + i * 2): {"kind": kind, "index": i, "raw_hex": raw}
        for i, (kind, raw) in enumerate(
            [
                ("engine_start", "4b032142"),
                ("measurement", "4b032140"),
                ("engine_stop", "4b03214400020007"),
            ]
        )
    }
    result = journey_archive.rebuild(points, {}, {}, prior)
    assert result["accepted"]
    return result["journeys"]


def audit_reanchor():
    trips = build(0, {})
    (key,) = trips
    notes = {
        key: app_records.trip_metadata(
            None,
            app_records.device_settings(),
            remarks="saved note",
            trip_type="Business",
        )
    }

    def view(records):
        return journey_view.view(records, notes, month="2025-01", timezone_name="UTC")[
            "rows"
        ][0]

    assert view(build(0, trips))["metadata"]["remarks"] == "saved note"
    moved = build(2, trips)
    print(
        "Staged replacement archive after +120s correction:",
        {
            "old_key_retained": key in moved,
            "note_still_stored": key in notes,
            "note_attached_to_new_row": view(moved)["metadata"] is not None,
            "has_motion_fields": "motion_a_raw" in view(moved),
        },
    )


def audit_export():
    rows = {stamp(i): {"timestamp": stamp(i), "voltage_v": 12.5} for i in (1, 2, 3)}

    def page(offset):
        return app_records.report(
            rows,
            {},
            {},
            kind="history",
            start=stamp(0),
            end=stamp(3),
            limit=1,
            offset=offset,
        )

    first = page(0)
    assert first["matched_count"] == 2 and first["next_offset"] == 1
    assert first["data"][0]["timestamp"] == stamp(1)
    rows[stamp(0)] = {"timestamp": stamp(0), "voltage_v": 12.4}
    second = page(first["next_offset"])
    print(
        "Staged offset export after an earlier insertion:",
        {
            "snapshot_locked": first["pagination_snapshot_locked"],
            "repeated_first_row": first["data"] == second["data"],
        },
    )
    rows[stamp(0)]["reference_source"] = "  =synthetic"
    csv = app_records.report(
        rows, {}, {}, kind="history", format="csv", start=stamp(0), end=stamp(1)
    )
    assert csv["returned_count"] == 1 and "'  =synthetic" in csv["data"]
    assert not csv["file_written"] and not csv["tracker_write_performed"]
    print("Exclusive upper bound and CSV formula neutralization confirmed")


if __name__ == "__main__":
    audit_reanchor()
    audit_export()
