"""Offline compatibility boundaries for previously stored candidates."""

import asyncio
import sys
import unittest
from datetime import UTC, datetime, timedelta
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

    def set_capture(self, payload, count, offset=0):
        record = {
            "capture": capture(payload, count, offset),
            "received_at": "2025-02-02T00:00:00+00:00",
        }
        self.m.latest["history"] = record
        self.m.last_candidate["history"] = record
        return bytes.fromhex(payload)

    async def test_legacy_points_rollback_and_reload(self):
        anchor = datetime(2025, 1, 1, tzinfo=UTC)
        self.assertFalse((await self.m.journey_summary())["available"])
        payload = self.set_capture("5325e1525325e150", 2)
        await self.m.analyze_history(
            payload, first_timestamp=anchor, newest_first=False
        )
        payload = self.set_capture("5325e1505325e15400030005", 2)
        opts = {"first_timestamp": anchor + timedelta(minutes=2), "newest_first": False}
        self.m.storage.async_save.side_effect = OSError
        with self.assertRaises(OSError):
            await self.m.analyze_history(payload, **opts)
        self.assertEqual(len(self.m.journey_points), 2)
        self.assertFalse(self.m.journey_candidate)
        self.m.storage.async_save.side_effect = None
        for _ in range(2):
            await self.m.analyze_history(payload, **opts)
        saved = self.m.storage.async_save.call_args.args[0]
        restored = manager.AdvancedManager(asyncio.Lock(), AsyncMock(), AsyncMock())
        restored.storage.async_load.return_value = saved
        await restored.load()
        info = await restored.journey_summary()
        self.assertEqual(info["journey_count_candidate"], 1)
        self.assertEqual(info["total_duration_seconds_candidate"], 240)
        self.assertFalse(info["timestamps_hardware_validated"])
        self.assertFalse(restored.history_candidate)
        self.assertFalse(restored.pending_history)
        restored.connect.assert_not_called()
        with self.assertRaises(ValueError):
            await restored.analyze_history(
                payload, first_timestamp=anchor + timedelta(days=1), newest_first=False
            )

    async def test_point_barriers_and_unsafe_inputs(self):
        anchor = datetime(2025, 1, 1, tzinfo=UTC)
        raw = "5325e1525325e1505325e15400030005"
        for payload, count, offset in [
            (raw, 4, 0),
            (raw, 3, 720),
            ("5325e15200000000", 2, 0),
            ("5325e1525325e151", 2, 0),
        ]:
            with self.assertRaises(ValueError):
                await self.m.analyze_history(
                    self.set_capture(payload, count, offset),
                    first_timestamp=anchor,
                    newest_first=False,
                )
        data = self.set_capture(raw, 3)
        with self.assertRaises(ValueError):
            await self.m.analyze_history(data)
        with self.assertRaises(ValueError):
            await self.m.analyze_history(data[:-4], first_timestamp=anchor)
        self.m.storage.async_save.assert_not_called()
        self.m.journey_barriers[anchor.isoformat() + "/after"] = {"kind": "gap"}
        await self.m.analyze_history(data, first_timestamp=anchor, newest_first=False)
        self.assertFalse(self.m.journey_candidate)
        self.assertTrue(self.m.journey_barriers)
        with self.assertRaises(ValueError):
            await self.m.analyze_history(
                self.set_capture("5005e152", 1), first_timestamp=anchor
            )
