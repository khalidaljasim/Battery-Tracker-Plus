"""RC3 event regressions. The original characterization is pinned at 495ecb1."""

import ast
import asyncio
import sys
from contextlib import nullcontext
from pathlib import Path
from types import CodeType, FunctionType, SimpleNamespace
from unittest.mock import AsyncMock, Mock

ROOT = Path(__file__).resolve().parents[1]
BM = ROOT / "custom_components/bm7"
sys.path.insert(0, str(BM))
from advanced_toolkit import manager, notifications, protocol


def isolated(file, name, owner=None):
    """Exercise actual method bodies with HA imports and decorators omitted."""
    tree = ast.parse((BM / file).read_text())
    if owner:
        tree = next(
            n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == owner
        )
    nodes = [
        n
        for n in tree.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name
    ]
    (fn,) = nodes
    fn.decorator_list = []
    scope = {"asyncio": asyncio, "HomeAssistantError": RuntimeError}
    module = compile(ast.Module(body=[fn], type_ignores=[]), file, "exec")
    (code,) = (
        c for c in module.co_consts if isinstance(c, CodeType) and c.co_name == name
    )
    return FunctionType(code, scope)


async def check():
    read = isolated("actions.py", "_read")
    publish = isolated("coordinator.py", "radio_update", "BM7DataUpdateCoordinator")
    attributes = isolated("sensor.py", "extra_state_attributes", "BM7PollOutcomeSensor")
    client = Mock(is_connected=True)
    client.services.get_characteristic.return_value.properties = ["write"]
    client.start_notify = AsyncMock()
    client.stop_notify = AsyncMock()
    connect = Mock(side_effect=lambda: nullcontext(client))
    store = AsyncMock()
    radio = SimpleNamespace(
        poll_stats=SimpleNamespace(restored=False, diagnostics=dict)
    )
    unit = manager.AdvancedManager(asyncio.Lock(), connect, store)
    unit.report_radio = lambda **data: publish(radio, **data)
    # Reduce only the capture wait. Exercise the same action, manager and decoder.
    original = unit.run
    unit.run = lambda *a, **kw: original(*a, timeout=0.03, **kw)
    positive = "d15503010384012c00000001fffffe38438efffefe"
    body = ""

    async def send(*args, **kwargs):
        notify = client.start_notify.call_args.args[1]
        for i in range(0, len(body), 32):
            notify(None, protocol.encrypt_command(bytes.fromhex(body[i : i + 32])))

    client.write_gatt_char = send
    for label, body, outcome, frames in [
        ("FF", "d15503ff", "no_data_candidate", 1),
        ("silent", "", "timeout", 0),
        ("header", positive[:32], "timeout", 1),
        ("link loss", "", "remote_disconnect", 0),
        ("positive", positive, "end_marker_candidate", 2),
        ("repeat", positive, "end_marker_candidate", 2),
        ("late FF", "d15503ff", "no_data_candidate", 1),
    ]:
        client.is_connected = label != "link loss"
        receipt = await read(unit, {"kind": "cranking", "synchronize": False}, None)
        cap = unit.latest["cranking"]["capture"]
        assert receipt["outcome"] == outcome and len(cap["frames_hex"]) == frames, (
            label,
            receipt,
            cap.keys(),
        )
        expected = {"positive": "archived_candidate", "repeat": "duplicate"}.get(
            label, "not_positive_candidate"
        )
        attr = attributes(SimpleNamespace(coordinator=radio))
        assert attr["crank_result"] == outcome
        assert attr["crank_archive"] == receipt["archive"] == expected
        assert attr["crank_frames"] == receipt["frames"] == frames
        assert attr["crank_header"] == receipt["header_seen"] == bool(body)
        assert attr["crank_attempt"] == receipt["received_at"]
        store.async_load.return_value = store.async_save.call_args.args[0]
        restored = manager.AdvancedManager(asyncio.Lock(), connect, store)
        before = connect.call_count
        await restored.load()
        record = restored.latest["cranking"]
        assert manager.crank_outcome(record) == outcome
        for field, value in manager.crank_fields(record).items():
            assert attr[field] == value
        assert record["capture"]["outcome"] == outcome
        assert len(restored.test_archive) == len(unit.test_archive)
        assert connect.call_count == before
        print(label, outcome, frames, expected)
    assert len(restored.test_archive) == 1
    # RC7 opt-in survives independent alert changes and reload.
    option_store = AsyncMock()
    m = manager.AdvancedManager(asyncio.Lock(), connect, option_store)
    before = connect.call_count
    await m.save_app_alerts(
        daily_enabled=False, daily_hours=9, abnormal_enabled=False,
        abnormal_hours=9, scheduled_crank_enabled=True, alarm_enabled=False,
        lower_threshold=20, upper_threshold=50,
    )
    assert not m.scheduled_crank_allowed()
    await m.configure_notifications(abnormal_enabled=True)
    await m.configure_notifications(abnormal_enabled=False)
    option_store.async_load.return_value = option_store.async_save.await_args.args[0]
    restored_settings = manager.AdvancedManager(asyncio.Lock(), connect, option_store)
    await restored_settings.load()
    m = restored_settings
    assert m.notification_settings["scheduled_crank_enabled"]
    assert not m.history_schedule_status()["crank_alerts_enabled"]
    event = {"status_raw": 2, "voltage_v": 8, "timestamp_raw": 1}
    assert notifications.abnormal(m.notification_settings, {}, event, 100000) == ([], {})
    m._history_task = asyncio.current_task()
    assert m.scheduled_crank_allowed()
    await m._scheduled_crank_after_history({"capture": {"outcome": "timeout"}})
    assert m._scheduled_crank_result == "history_not_clean_skipped"
    m.pending_history = {i: {"purpose": "ordinary"} for i in range(manager.MAX_PENDING)}
    assert not m.history_schedule_status()["crank_ready"]
    m.pending_history.clear()
    await m.configure_notifications(scheduled_crank_enabled=False, abnormal_enabled=True)
    await m._scheduled_crank_after_history({"capture": {"outcome":"no_data_candidate"}})
    assert connect.call_count == before
    # Compare known Android filter cases against the same RC3 entry points.
    body = "d15503ff"
    for voltage, scene in [(12, 1), (6, 1), (12, 7), (24, 7), (24, 3)]:
        await unit.save_named_profile(
            nominal_voltage=voltage, profile="lead_acid", scene=scene, commit=True
        )
        before = connect.call_count
        blocked = voltage == 6 or scene == 7
        try:
            await read(unit, {"kind": "cranking", "synchronize": False}, None)
        except ValueError as exc:
            assert blocked and "profile" in str(exc)
        else:
            assert not blocked
        unit._history_task = asyncio.current_task()
        unit.notification_settings.update(
            abnormal_enabled=False, scheduled_crank_enabled=True
        )
        await unit._scheduled_crank_after_history(
            {"capture": {"outcome": "no_data_candidate"}}
        )
        assert connect.call_count == before + (0 if blocked else 2)
        assert unit._scheduled_crank_result == (
            "profile_ineligible" if blocked else "no_data_candidate"
        )
        assert unit.history_schedule_status()["crank_ready"] == (not blocked)
        assert len(unit.test_archive) == 1
        print(voltage, scene, "blocked" if blocked else "allowed")
    async with unit.lock:
        queued = asyncio.create_task(unit.run("cranking", enable=True))
        await asyncio.sleep(0)
        assert not queued.done()
        unit.app_profile_settings["scene"] = 7
    before = connect.call_count
    try:
        await queued
    except ValueError:
        pass
    else:
        raise AssertionError("Profile change bypassed the operation lock")
    assert connect.call_count == before
    assert (
        len(
            (await unit.read_test_archive(kind="cranking", offset=0, limit=8))[
                "records"
            ]
        )
        == 1
    )
    unit.app_profile_settings = None
    store.async_save.side_effect = OSError("test")
    try:
        await unit.run("cranking", enable=True)
    except OSError:
        pass
    else:
        raise AssertionError("Expected save failure")
    assert radio.radio["crank_archive"] == "save_failed" and len(unit.test_archive) == 1
    store.async_save.side_effect = None
    before = connect.call_count
    for stage in (1, 2, 3):
        try:
            await original(f"charging_stage_{stage}", enable=True)
        except PermissionError:
            continue
        raise AssertionError("Active charging permitted")
    assert connect.call_count == before
    print("All three unsequenced charging sends blocked")


if __name__ == "__main__":
    asyncio.run(check())
