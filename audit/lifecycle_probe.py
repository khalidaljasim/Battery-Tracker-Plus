"""Exercise staged unload and manager restart with in-memory HA doubles."""

import ast
import asyncio
import sys
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

root = Path(sys.argv[1]) / "custom_components/bm7"
sys.path.insert(0, str(root))
from advanced_toolkit.manager import AdvancedManager


class Memory:
    def __init__(self):
        self.data = {}

    async def async_load(self):
        return deepcopy(self.data)

    async def async_save(self, data):
        self.data = deepcopy(data)


def unload_hook():
    path = root / "__init__.py"
    tree = ast.parse(path.read_text())
    fn = next(
        n
        for n in tree.body
        if isinstance(n, ast.AsyncFunctionDef) and n.name == "async_unload_entry"
    )
    ns = {
        "DOMAIN": "bm7",
        "PLATFORMS": (),
        "HomeAssistant": object,
        "BM7ConfigEntry": object,
    }
    # Load just the staged hook, without importing HA or registering services.
    code = compile(ast.Module(body=[fn], type_ignores=[]), str(path), "exec")
    exec(code, ns)  # noqa: S102
    return ns["async_unload_entry"]


async def run():
    errors = []
    for case in ("ok", "refused", "raised", "cancelled"):
        store = Memory()
        connect = AsyncMock(side_effect=AssertionError("No Bluetooth expected"))
        manager = AdvancedManager(asyncio.Lock(), connect, store)
        await manager.start_history_schedule(enable=True, persist=True)
        await asyncio.sleep(0)
        outcome = {"raised": RuntimeError, "cancelled": asyncio.CancelledError}.get(
            case
        )
        platforms = AsyncMock(return_value=case == "ok", side_effect=outcome)
        hass = SimpleNamespace(
            config_entries=SimpleNamespace(async_unload_platforms=platforms),
            data={"bm7": {"a": {}, "b": {}}},
        )
        entry = SimpleNamespace(
            entry_id="a",
            runtime_data=SimpleNamespace(
                coordinator=SimpleNamespace(advanced_manager=manager)
            ),
        )
        try:
            try:
                ok = await unload_hook()(hass, entry)
            except (RuntimeError, asyncio.CancelledError) as exc:
                assert type(exc) is outcome
            else:
                assert outcome is None and ok == (case == "ok")
            assert ("a" in hass.data["bm7"]) == (case != "ok") and "b" in hass.data[
                "bm7"
            ]
            state = manager.history_schedule_status()
            assert state["restart_persistence"]
            if state["running"] != (case != "ok"):
                errors.append(case)
        finally:
            await manager.close()
        fresh = AdvancedManager(asyncio.Lock(), connect, store)
        try:
            await fresh.load()
            await fresh.restore_history_schedule()
            assert fresh.history_schedule_status()["running"]
        finally:
            await fresh.close()
        connect.assert_not_called()
    print(
        "Entry isolation and four fresh restores passed. Schedule state mismatches after unload:",
        errors,
    )
    return bool(errors)


sys.exit(asyncio.run(run()))
