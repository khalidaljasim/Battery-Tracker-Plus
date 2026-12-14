import importlib.util
import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta

spec = importlib.util.spec_from_file_location("poll_stats_test", Path(__file__).resolve().parents[1] / "custom_components/bm7/poll_stats.py")
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
PollStats = module.PollStats

class PollStatsTests(unittest.TestCase):
    def test_initial_state(self):
        stats = PollStats()
        self.assertIsNone(stats.last_success)
        self.assertIsNone(stats.success_rate)
        self.assertEqual(stats.last_outcome, "not_polled")

    def test_failure_preserves_success_timestamp(self):
        stats = PollStats()
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        stats.record(True, 2.3, now)
        stats.record(False, 10.1234, now + timedelta(minutes=5))
        self.assertEqual(stats.last_success, now)
        self.assertEqual(stats.last_attempt, now + timedelta(minutes=5))
        self.assertEqual(stats.last_duration, 10.123)
        self.assertEqual(stats.success_rate, 50)
        self.assertEqual(stats.consecutive_failures, 1)
        self.assertEqual(stats.last_outcome, "failed")

    def test_recovery(self):
        stats = PollStats()
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        stats.record(False, 10, now)
        stats.record(False, 10, now)
        stats.record(True, 2, now + timedelta(minutes=10))
        self.assertEqual(stats.consecutive_failures, 0)
        self.assertEqual(stats.success_rate, 33.3)
        self.assertEqual(stats.diagnostics()["scope"], "since_statistics_storage_created")
        self.assertEqual(stats.last_outcome, "success")
        self.assertEqual(stats.successful, 1)
        self.assertEqual(stats.failed, 2)

    def test_storage_roundtrip(self):
        stats = PollStats()
        stats.record(True, 1)
        stats.record(False, 2)
        restored = PollStats.restore(stats.diagnostics())
        self.assertEqual(restored.diagnostics(), stats.diagnostics())
        self.assertEqual(PollStats.restore({"successful_polls": -1}).successful, 0)

    def test_devices_are_independent(self):
        a, b = PollStats(), PollStats()
        a.record(True, 1)
        self.assertEqual(b.successful, 0)
        self.assertIsNone(b.last_success)

if __name__ == "__main__":
    unittest.main()
