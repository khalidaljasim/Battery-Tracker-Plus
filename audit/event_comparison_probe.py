"""Compare reconstructed Android event paths with the actual offline HA scheduler."""

import asyncio
import sqlite3
import sys
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from event_sequence_probe import Device, literal
from vendor_dispatch_probe import Code


async def compare(d, positive, alert=True, manual=False):
    sys.path.insert(
        0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7")
    )
    from advanced_toolkit import manager, protocol

    packets = (
        ["D15503010384012C00000001FFFFFE38", "438EFFFEFE"] if positive else ["D15503FF"]
    )
    db = sqlite3.connect(":memory:")
    for pc in (0, 5):
        db.execute(literal(d, 0x40AC14, pc))
    phone = Device(d, db, "A")
    phone.connect()
    assert phone.synchronize(0, True, 0) == "crank"
    assert [phone.receive(p) for p in packets] == (
        ["wait", "live"] if positive else ["live"]
    )
    row = phone.latest(0x40C744)
    assert (row["duration"] if row else None) == (300 if positive else None)
    db.close()
    sessions = []

    @asynccontextmanager
    async def connect():
        sent = []
        sessions.append(sent)
        client = Mock(is_connected=True)
        client.services.get_characteristic.return_value.properties = ["write"]
        client.start_notify = AsyncMock()
        client.stop_notify = AsyncMock()

        async def write(char, data, **kwargs):
            cmd = protocol.decrypt_notification(data)[:3].hex()
            sent.append(cmd)
            notify = client.start_notify.call_args.args[1]
            for body in {"d15505": ["D155050000"], "d15503": packets}[cmd]:
                notify(None, protocol.encrypt_command(bytes.fromhex(body)))

        client.write_gatt_char = write
        yield client

    unit = manager.AdvancedManager(asyncio.Lock(), connect, AsyncMock())
    unit.report_radio = Mock()
    unit._history_task = asyncio.current_task()
    unit.notification_settings.update(
        abnormal_enabled=alert, scheduled_crank_enabled=True
    )
    if manual:
        await unit.run("cranking", enable=True, timeout=0.1)
    else:
        now = datetime.now(UTC)
        await unit._history_tick(now, now)
    for stage in (1, 2, 3):
        try:
            await unit.run(f"charging_stage_{stage}", enable=True)
        except PermissionError as exc:
            assert "Active charging tests are disabled" in str(exc)
        else:
            raise AssertionError("active charging allowed")
    page = await unit.read_test_archive(kind="cranking", offset=0, limit=8)
    expected = [] if manual else [["d15505"]]
    if manual or alert:
        expected.append(["d15503"])
    assert sessions == expected, (
        sessions,
        unit._history_result,
        unit._scheduled_crank_result,
    )
    assert len(page["records"]) == int(positive and (manual or alert))
    if page["records"]:
        decoded = page["records"][0]["decoded_summary"]
        assert decoded["duration_ms"] == row["duration"]
        assert decoded["voltage_v"] == row["voltage"]
        assert decoded["status_raw"] == row["status"]
        assert decoded["timestamp_raw"] * 1000 == row["testTimestamp"]
        assert decoded["apk_curve_sample_count"] == len(row["chartData"])
    print("PASS", sessions, len(page["records"]))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    d = Code(Path(sys.argv[1]), "classes.dex")
    for case in [(False,), (True,), (True, False), (True, False, True)]:
        asyncio.run(compare(d, *case))
