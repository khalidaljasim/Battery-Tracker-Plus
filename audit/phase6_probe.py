"""Offline RC3 characterization. Expected differences are not acceptance passes."""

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
from advanced_toolkit import manager, protocol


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
        receipt = await read(unit, {"kind": "cranking"}, None)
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
        assert attr["crank_result"] == receipt["archive"] == expected
        assert attr["crank_attempt"] == receipt["received_at"]
        store.async_load.return_value = store.async_save.call_args.args[0]
        restored = manager.AdvancedManager(asyncio.Lock(), connect, store)
        before = connect.call_count
        await restored.load()
        record = restored.latest["cranking"]
        assert manager.crank_outcome(record) == expected
        assert record["capture"]["outcome"] == outcome
        assert len(restored.test_archive) == len(unit.test_archive)
        assert connect.call_count == before
        print(label, outcome, frames, expected)
    assert len(restored.test_archive) == 1
    # Compare known Android filter cases against the same RC3 entry points.
    body = "d15503ff"
    for voltage, scene in [(12, 1), (6, 1), (12, 7)]:
        await unit.save_named_profile(
            nominal_voltage=voltage, profile="lead_acid", scene=scene, commit=True
        )
        before = connect.call_count
        await read(unit, {"kind": "cranking"}, None)
        unit._history_task = asyncio.current_task()
        unit.notification_settings.update(
            abnormal_enabled=True, scheduled_crank_enabled=True
        )
        await unit._scheduled_crank_after_history(
            {"capture": {"outcome": "no_data_candidate"}}
        )
        assert (
            connect.call_count == before + 2
            and unit._scheduled_crank_result == "no_data_candidate"
        )
        assert len(unit.test_archive) == 1
        print(voltage, scene, "manual and scheduled reached mock connection")
    before = connect.call_count
    for stage in (1, 2, 3):
        try:
            await original(f"charging_stage_{stage}", enable=True)
        except PermissionError:
            continue
        raise AssertionError("Active charging permitted")
    assert connect.call_count == before
    print("All three charging sends blocked")


if __name__ == "__main__":
    asyncio.run(check())
