"""Offline G14-04/08 audit. Synthetic framing is not an observed tracker transfer."""

import asyncio
import struct
import sys
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "custom_components/bm7"))
from advanced_toolkit import history, manager, protocol, report, sync


def trace(source):
    with (source / "apk-audit/classes.dex").open("rb") as dex:

        def ins(item, pc, fmt):
            dex.seek(item + 16 + pc * 2)
            return struct.unpack("<" + fmt, dex.read(struct.calcsize("<" + fmt)))

        for item in (0x40F78C, 0x40F8D4):
            assert ins(item, 0x13, "Hi")[1] == 120000
        assert ins(0x1C4378, 0x494, "Hh")[1] == 500
        # No GPS fixes required on the branch to the duration guard.
        for pc in (0x68C, 0x6AA):
            assert pc + ins(0x1C4378, pc, "Hh")[1] == 0x770
        for item, duration, guard, skip in (
            (0x1C4378, 0x68A, 0x78A, 0x799),
            (0x1C5F70, 0xA9, 0xAE, 0x1B8),
        ):
            assert ins(item, duration, "Hh")[1] == 1000
            op, distance = ins(item, guard, "Hh")
            assert op & 255 == 0x3D and guard + distance == skip
    print(
        "DEX time windows, motion threshold, GPS bypass and duration branches passed"
    )


def capture(payload):
    # Count is a synthetic word count. Event framing remains hardware-dependent.
    count = len(payload) // 4
    body = payload + history.END
    frames = [history.HISTORY_HEADER + count.to_bytes(2, "big")]
    frames.extend(body[i : i + 16] for i in range(0, len(body), 16))
    return {
        "kind": "history",
        "requested_records": count,
        "outcome": "end_marker_candidate",
        "frames_hex": [protocol.encrypt_command(f).hex() for f in frames],
    }


def activity():
    anchor = datetime(2025, 1, 1, 0, 5, tzinfo=UTC)
    start, sample, stop = map(bytes.fromhex, ("4b032142", "4b032140", "4b032144"))
    a, b = (
        manager.AdvancedManager(asyncio.Lock(), AsyncMock(), AsyncMock())
        for _ in range(2)
    )
    assert sync.ordinary_history_span(capture(sample * 4)) == sample * 4
    for first, second in [(2, 7), (7, 2), (0, 0), (65535, 10)]:
        event = stop + struct.pack(">HH", first, second)
        payload = event + sample + start
        record = capture(payload)
        assert sync.ordinary_history_span(record) is None
        assert report.replay(record)["decoded"] is None
        decoded = report.replay(
            record, history_payload=payload, first_timestamp=anchor
        )["decoded"]
        assert decoded["anchor_source"] == "caller_supplied"
        assert decoded["timestamps_hardware_validated"] is False
        rows = decoded["records"]
        assert [r["kind"] for r in rows] == [
            "engine_stop",
            "measurement",
            "engine_start",
        ]
        assert (rows[0]["motion_a_raw"], rows[0]["motion_b_raw"]) == (first, second)
        points = history.decode_records(payload, newest_first=True)
        assert (points[0].rapid_acce, points[0].rapid_dece) == (first, second)
        assert not history.reconstruct_trips(points)
        assert (
            len(decoded["trips"]) == 1
            and decoded["trips"][0]["duration_seconds"] == 240
        )
        a._retain_history({"capture": record, "received_at": anchor.isoformat()})
        assert a.pending_history and not any(
            row["eligible"] for row in a.pending_history.values()
        )
        assert (
            not a.journey_candidate
            and not b.pending_history
            and not b.journey_candidate
        )
    try:
        history.decode_records(stop, newest_first=True)
    except ValueError as exc:
        assert "extension" in str(exc)
    else:
        raise AssertionError("Missing motion extension accepted")
    a.connect.assert_not_called()
    b.connect.assert_not_called()
    print(
        "Four wire-order cases, anchored versus unanchored replay, isolation and truncation passed"
    )
    print(
        "Observed gap: mixed capture held outside ordinary history. No automatic ride created."
    )


if __name__ == "__main__":
    trace(Path(sys.argv[1]))
    activity()
