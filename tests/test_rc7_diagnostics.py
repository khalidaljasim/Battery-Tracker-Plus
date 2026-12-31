"""Supported HA diagnostics must not mix sessions, disclose bytes or send requests."""
import json
import unittest
from test_rc7_sync import Link, ZERO, POSITIVE, CRANK, protocol
from advanced_toolkit.sync_diagnostics import saved_replies


class Observed(Link):
    async def write_gatt_char(self, char, data, *, response):
        if protocol.decrypt_notification(data)[:3].hex() == "d15501":
            for raw in ["d1550200", "d1550201", "d1550800"]:
                self.callbacks[-1](None, protocol.encrypt_command(bytes.fromhex(raw)))
        await super().write_gatt_char(char, data, response=response)


class TestSyncDiagnostics(unittest.IsolatedAsyncioTestCase):
    async def test_different_attempts_stay_separate(self):
        device = Observed(ZERO)
        await device.cycle()
        first = device.manager.recent_syncs[-1]
        self.assertEqual(first["authorization_status_seen"], "mixed")
        self.assertTrue(first["profile_header_seen"])
        self.assertEqual(first["version_byte_5"], "zero")
        self.assertEqual(first["preflight"]["advertised"], 0)
        self.assertEqual(first["crank"], "no_data_candidate")
        self.assertEqual(first["live_return"], "measurement_received")
        device.fail = "subscribe"
        await device.cycle()
        second = device.manager.recent_syncs[-1]
        self.assertEqual(second["stage"], "subscribe")
        self.assertEqual(second["error"], "OSError")
        self.assertEqual(second["crank"], "not_reached")
        self.assertNotIn("authorization_status_seen", second)
        self.assertEqual(device.commands, [10, "crank"])

    async def test_empty_replay_independent_of_cached_result(self):
        device = Link(ZERO, ("d15501020101", "d15503ff"))
        await device.cycle()
        record = device.manager.latest["cranking"]
        result = saved_replies(None, None, record)
        self.assertEqual(result["latest_crank"]["state"], "empty_header_ff")
        self.assertEqual(result["latest_crank"]["frames"], 2)
        self.assertEqual(result["same_session"], "unknown")
        self.assertNotIn("hex", json.dumps(result))
        record["capture"]["outcome"] = "end_marker_candidate"
        self.assertEqual(saved_replies(None, None, record)["latest_crank"]["state"], "indeterminate")

    async def test_history_and_trace_isolation(self):
        device = Link(POSITIVE, CRANK)
        await device.cycle()
        row = device.manager.recent_syncs[-1]
        self.assertEqual(row["history"]["requested"], 51840)
        self.assertEqual(row["crank"], "end_marker_candidate")
        self.assertNotIn("frames_hex", json.dumps(row))
        other = Link(ZERO)
        await other.cycle(9)
        self.assertEqual(len(other.manager.recent_syncs), 8)
        self.assertEqual(len(device.manager.recent_syncs), 1)
        self.assertNotIn("history", other.manager.recent_syncs[-1])
