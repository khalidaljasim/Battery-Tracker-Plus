"""Offline Phase 2 evidence checks. No Bluetooth client, HA or network."""

import asyncio
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from vendor_dispatch_probe import Code


def phone(source):
    dex = Code(source, "classes.dex")
    dao = "com/dc/bm7_tracker/db/dao/"
    sql = "android/database/sqlite/SQLiteDatabase"
    for name, parser, save, latest, month, consumer, target, screen, retry, remove in (
        ("CrankDao", 0x1C4080, 0x40CA88, 0x40C744, 0x40C82C,
         0x297F38, 0x13, "vn1", 0x40A360, 0x2B),
        ("ChargeDao", 0x1C3E68, 0x40C2C0, 0x40BF9C, 0x40C084,
         0x2976FC, 0x14, "sn1", 0x40A1B8, 0x26),
    ):
        crank = name == "CrankDao"
        dex.call(parser, 0xB9 if crank else 0x76, dao + name, "replace")
        dex.call(save, 0x6C, sql, "replace")
        dex.call(0x1E7E68, 0xB if crank else 0x24, dao + name, "getLast")
        dex.call(latest, 0x23, sql, "query")
        dex.call(latest, 0x41, "java/io/ObjectInputStream", "readObject")
        dex.call(0x1B6D34, 0x1B if crank else 0x23, dao + name, "getAll")
        dex.call(0x1C3978, 0xC4 if crank else 0xA9, dao + name, "replace")
        dex.call(0x1C3308, 0x99 if crank else 0x64, dao + name, "replace")
        dex.call(retry, remove, dao + name, "delete")
        for item, pc, value in (
            (latest, 0x1E, "mac=?"),
            (latest, 0x21, "test_time DESC"),
            (month, 0x2C, "mac = ? and test_time_cn = ?"),
            (0x2200C0, 2, "yyyy-MM"),
        ):
            op, index = dex.ins(item, pc)
            assert op & 255 == 0x1A and dex.string(index) == value
        assert dex.ins(consumer, 2, "HI")[1] == 0x20
        assert dex.ins(consumer, 0x22, "HHIi") == (256, 1, 0, target - 2)
        dex.call(consumer, target + 10, screen, "r")
    print("PASS Android storage, lookup, render, sync and cleanup sites")


async def archive():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7"))
    from advanced_toolkit import manager, protocol


    def frame(body):
        return protocol.encrypt_command(bytes.fromhex(body))

    client = Mock(is_connected=True)
    client.services.get_characteristic.return_value.properties = ["write"]
    client.start_notify = AsyncMock()
    client.stop_notify = AsyncMock()
    connect = Mock(side_effect=lambda: nullcontext(client))
    store = AsyncMock()
    unit = manager.AdvancedManager(asyncio.Lock(), connect, store)
    unit.report_radio = Mock()
    peer = manager.AdvancedManager(asyncio.Lock(), connect, AsyncMock())

    async def count(device, kind="cranking"):
        before = connect.call_count
        page = await device.read_test_archive(kind=kind, offset=0, limit=8)
        assert connect.call_count == before
        return len(page["records"])

    assert await count(unit) == 0
    positive = "d15503010384012c00000001fffffe38438efffefe"
    for label, body, expected, total in (
        ("empty", "d15503ff", "no_data_candidate", 0),
        ("silent", "", "timeout", 0),
        ("partial", positive[:32], "timeout", 0),
        ("disconnect", "", "remote_disconnect", 0),
        ("complete", positive, "end_marker_candidate", 1),
        ("repeat", positive, "end_marker_candidate", 1),
        ("later empty", "d15503ff", "no_data_candidate", 1),
    ):
        async def respond(*args, packets=body, **kwargs):
            notify = client.start_notify.call_args.args[1]
            for offset in range(0, len(packets), 32):
                notify(None, frame(packets[offset:offset + 32]))

        client.is_connected = label != "disconnect"
        client.write_gatt_char = respond
        record = await unit.run("cranking", enable=True, timeout=0.02)
        assert unit.report_radio.call_args.kwargs["crank_result"] == manager.crank_outcome(record)
        assert record["capture"]["outcome"] == expected
        assert await count(unit) == total and await count(peer) == 0
        print(label, expected, manager.crank_outcome(record), total)
    with patch.object(manager, "capture_session", side_effect=TimeoutError):
        failed = await unit.run("cranking", enable=True)
    assert manager.crank_outcome(failed) == "incomplete" and await count(unit) == 1
    before = connect.call_count
    when = "2025-01-01T00:00:00+00:00"
    await unit.import_charge(frame("d1550403010528053c000a").hex(), when)
    assert await count(unit, "charging_stage_3") == 1
    assert await count(peer, "charging_stage_3") == 0
    store.async_load.return_value = store.async_save.call_args.args[0]
    restored = manager.AdvancedManager(asyncio.Lock(), connect, store)
    await restored.load()
    assert await count(restored) == await count(restored, "charging_stage_3") == 1
    assert connect.call_count == before
    print("PASS failure retention, charge import, isolated read-only queries and restore")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    phone(Path(sys.argv[1]))
    asyncio.run(archive())
