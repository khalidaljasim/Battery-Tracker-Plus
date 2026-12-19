"""Offline mixed transfers. No HA runtime, radio, network or tracker needed."""

import sys
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7"))
from advanced_toolkit import history, protocol, reconcile, sync

S = bytes.fromhex("4b032140")
START = bytes.fromhex("4b032142")
STOP = bytes.fromhex("4b032144")
MOTION = bytes.fromhex("00020007")
ANCHOR = datetime(2025, 1, 1, 0, 1, tzinfo=UTC)


def capture(payload, *, count=None, trailer=history.END):
    n = len(payload) // 4 if count is None else count
    frames = [history.HISTORY_HEADER + n.to_bytes(2, "big")]
    body = payload + trailer
    frames.extend(body[i : i + 16] for i in range(0, len(body), 16))
    return {
        "kind": "history",
        "outcome": "end_marker_candidate",
        "requested_records": n,
        "frames_hex": [protocol.encrypt_command(frame).hex() for frame in frames],
    }


def recover(cap, existing=None, anchor=ANCHOR, source="matched fixture"):
    return reconcile.merge_ordinary(
        existing or {}, cap, anchor, reference_source=source, samples_only=True
    )


class MixedHistory(unittest.TestCase):
    def test_leading_event_and_split_stop(self):
        # Stop at the end of the first notification. Zero motion is valid.
        cap = capture(START + S + START + STOP + bytes(4) + S)
        self.assertIsNone(sync.ordinary_history_span(cap))
        result = recover(cap)
        self.assertEqual(result["event_records_held"], 3)
        self.assertEqual(result["anchor_word_index"], 1)
        rows = result["records"]
        self.assertEqual(
            list(rows),
            [ANCHOR.isoformat(), (ANCHOR - timedelta(minutes=6)).isoformat()],
        )
        self.assertEqual([r["index"] for r in rows.values()], [1, 5])
        self.assertTrue(
            all(
                r["mixed_capture"] and r["kind"] == "measurement" for r in rows.values()
            )
        )

    def test_voltage_floor_and_sign(self):
        # 2.99 V stop consumes motion but no slot. 3.00 V start uses one.
        cap = capture(
            S
            + bytes.fromhex("12b3214c")
            + MOTION
            + bytes.fromhex("12c3214a12b3214012c32148")
        )
        rows = recover(cap)["records"]
        last = rows[(ANCHOR - timedelta(minutes=4)).isoformat()]
        self.assertEqual(
            (last["voltage_v"], last["temperature_c"], last["index"]), (3.0, -20, 5)
        )
        self.assertEqual(len(rows), 2)

    def test_unknown_boundaries(self):
        for bad in (
            bytes(4),
            bytes.fromhex("4b0ff142"),
            bytes.fromhex("d1550700"),
            history.EMPTY + b"\\0",
            history.END + b"\\0",
            history.CRANK_CURVE_START + b"\\0",
            *(S[:3] + bytes([0x40 + i]) for i in (1, 3, 5, 6, 7)),
        ):
            with self.subTest(word=bad.hex()), self.assertRaises(ValueError):
                recover(capture(S + START + bad + S))
        for payload in (
            S + STOP,
            STOP + MOTION + START,
            S + S,
            START + bytes.fromhex("12b32140"),
        ):
            with self.subTest(payload=payload.hex()), self.assertRaises(ValueError):
                recover(capture(payload))

    def test_trailing_live_only_after_boundary(self):
        cap = capture(S + START + S)
        live = protocol.encrypt_command(bytes.fromhex("d155070015005e0532")).hex()

        def suffix(*extra):
            return {**cap, "frames_hex": cap["frames_hex"] + list(extra)}

        self.assertEqual(recover(suffix(live))["inserted"], 2)
        for bad in (
            live + live,
            protocol.encrypt_command(bytes.fromhex("d15507ff")).hex(),
            protocol.encrypt_command(bytes.fromhex("d1550700150065")).hex(),
        ):
            with self.assertRaises(ValueError):
                recover(suffix(bad))
        with self.assertRaises(ValueError):
            recover(
                {
                    **cap,
                    "frames_hex": [cap["frames_hex"][0], live, *cap["frames_hex"][1:]],
                }
            )

    def test_frame_errors(self):
        payload = S + STOP + MOTION + S
        cap = capture(payload)
        for invalid in (
            capture(payload, count=3),
            capture(payload, count=5),
            capture(payload, trailer=history.END + b"\\1"),
            capture(payload, trailer=b""),
            {**cap, "frames_hex": cap["frames_hex"] + [bytes(16).hex()]},
            {**cap, "frames_hex": cap["frames_hex"][:-1] + ["00"]},
            {**cap, "frames_hex": cap["frames_hex"][1:]},
        ):
            with self.subTest(cap=invalid), self.assertRaises(ValueError):
                recover(invalid)
        for key, value in {
            "kind": "cranking",
            "requested_records": 3,
            "advertised_count_candidate": 2,
            "invalid_frames": 1,
            "history_start_offset": 1,
            "raw_offset_probe": True,
            "request_hex": "00",
            "outcome": "cancelled",
            "frame_times_ms": [2, 1, 0],
            "rejected_notification_bytes": 1,
            "transport_error": "error",
            "notification_cleanup_error": "error",
        }.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                recover({**cap, key: value})

    def test_independent_anchor_and_atomic_conflicts(self):
        cap = capture(S + START + S)
        for source in ("", "scheduled_apk_reference"):
            with self.assertRaises(ValueError):
                recover(cap, source=source)
        with self.assertRaises(ValueError):
            recover(cap, anchor=ANCHOR.replace(tzinfo=None))
        rows = recover(cap)["records"]
        self.assertEqual(recover(cap, rows)["duplicates"], 2)
        prior = {min(rows): {**rows[min(rows)], "raw_hex": "12345678"}}
        conflict = recover(cap, prior)
        self.assertFalse(conflict["committed"])
        self.assertEqual(conflict["records"], prior)
        self.assertEqual(conflict["inserted"], 0)
        self.assertEqual(len(conflict["conflicts"]), 1)
