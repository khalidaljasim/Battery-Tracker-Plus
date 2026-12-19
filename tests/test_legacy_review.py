"""Offline compatibility boundaries for previously stored candidates."""

import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7"))
from advanced_toolkit import manager, protocol, report


def capture(payload, count, offset=0):
    body = bytes.fromhex(payload + "fffefe")
    frames = [bytes.fromhex("d15505") + count.to_bytes(2, "big")]
    frames.extend(body[i : i + 16] for i in range(0, len(body), 16))
    return {
        "kind": "history",
        "outcome": "end_marker_candidate",
        "requested_records": 10,
        "history_start_offset": offset,
        "command_started_at": "2025-02-01T01:01:00+00:00",
        "frames_hex": [protocol.encrypt_command(frame).hex() for frame in frames],
    }


class Review(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.m = manager.AdvancedManager(asyncio.Lock(), AsyncMock(), AsyncMock())

    def tearDown(self):
        self.m.connect.assert_not_called()

    async def test_review(self):
        cap = capture("5325e150", 1, 720)
        record = {"capture": cap, "received_at": "2025-02-01T01:02:00+00:00"}
        self.m.latest["history"] = record
        self.assertEqual(
            self.m.summary()["history"],
            {
                "received_at": record["received_at"],
                "outcome": "end_marker_candidate",
                "hardware_validated": False,
            },
        )
        self.m._retain_history(record)
        self.assertFalse(self.m.pending_history)
        decoded = report.replay(cap)["decoded"]
        self.assertNotIn("records", decoded)
        self.assertNotIn("request_reference_candidate_utc", decoded)
        self.assertFalse(decoded["offset_observation"]["archive_import_allowed"])
        self.assertEqual(
            await self.m._import_scheduled_record(record),
            "offset_capture_requires_manual_anchor",
        )
        self.assertIsNone(report.replay(capture("5325e150", 2, 720))["decoded"])
        self.assertIsNone(report.replay({**cap, "invalid_frames": 1})["decoded"])
        self.assertFalse(self.m.history_candidate)

    async def test_legacy_schedule_is_held(self):
        row = {"reference_source": "scheduled_apk_request_time_candidate"}
        self.m.history_candidate = {"2025-01-01T00:01:00+00:00": row}
        self.assertEqual(
            await self.m._import_scheduled_record({"pending_id": "x"}),
            "legacy_anchor_review_required",
        )
        self.assertEqual(list(self.m.history_candidate.values()), [row])
