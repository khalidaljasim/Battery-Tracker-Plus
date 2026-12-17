"""Exercise staged unload and manager restart with in-memory HA doubles."""

import ast
import asyncio
import sys
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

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


async def check_interruption():
    for mode in ("inactive", "temporary", "auto"):
        store = Memory()
        connect = AsyncMock(side_effect=AssertionError("No Bluetooth expected"))
        manager = AdvancedManager(asyncio.Lock(), connect, store)
        automatic = mode == "auto"
        await manager.start_history_schedule(
            enable=True,
            persist=mode != "temporary",
            interval_seconds=900 if automatic else 1800,
            auto_import=automatic,
            reference_timezone="UTC" if automatic else None,
        )
        if mode == "inactive":
            await manager.stop_history_schedule(preserve=True)
        saved = deepcopy(store.data)
        original = manager.history_schedule_status()
        entered = asyncio.Event()

        async def platforms(*args, entered=entered):
            entered.set()
            await asyncio.Future()

        hass = SimpleNamespace(
            config_entries=SimpleNamespace(async_unload_platforms=platforms),
            data={"bm7": {"a": {}}},
        )
        entry = SimpleNamespace(
            entry_id="a",
            runtime_data=SimpleNamespace(
                coordinator=SimpleNamespace(advanced_manager=manager)
            ),
        )
        pending = asyncio.create_task(unload_hook()(hass, entry))
        try:
            await asyncio.wait_for(entered.wait(), timeout=2)
            pending.cancel()
            try:
                await pending
            except asyncio.CancelledError:
                pass
            else:
                raise AssertionError("cancellation swallowed")
            task = manager._history_task
            manager.reopen(rollback=True)
            await asyncio.sleep(0)
            assert manager._history_task is task
            assert manager.history_schedule_status() == original
            assert store.data == saved
            if automatic:
                assert manager._history_zone.key == "UTC"
            connect.assert_not_called()
        finally:
            await manager.close()


async def check_next_tick():
    connect = AsyncMock(side_effect=AssertionError("No Bluetooth expected"))
    manager = AdvancedManager(asyncio.Lock(), connect, Memory())
    await manager.start_history_schedule(enable=True, interval_seconds=1800)
    await asyncio.sleep(0)
    ticked = asyncio.Event()
    release = asyncio.Event()
    waiting = asyncio.Event()
    waits = []

    async def sleep(delay):
        waits.append(delay)
        waiting.set()
        await release.wait()
        release.clear()

    manager._history_tick = AsyncMock(side_effect=lambda *_: ticked.set())
    hass = SimpleNamespace(
        config_entries=SimpleNamespace(
            async_unload_platforms=AsyncMock(return_value=False)
        ),
        data={"bm7": {"a": {}}},
    )
    entry = SimpleNamespace(
        entry_id="a",
        runtime_data=SimpleNamespace(
            coordinator=SimpleNamespace(advanced_manager=manager)
        ),
    )
    try:
        with patch(
            "advanced_toolkit.manager.asyncio",
            SimpleNamespace(
                sleep=sleep,
                create_task=asyncio.create_task,
                gather=asyncio.gather,
                current_task=asyncio.current_task,
            ),
        ):
            assert await unload_hook()(hass, entry) is False
            await asyncio.wait_for(waiting.wait(), timeout=2)
            manager._history_tick.assert_not_awaited()
            release.set()
            await asyncio.wait_for(ticked.wait(), timeout=2)
            manager._history_tick.assert_awaited_once()
            assert waits == [1800, 1800]
            connect.assert_not_called()
    finally:
        await manager.close()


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
    await check_interruption()
    await check_next_tick()
    return bool(errors)


sys.exit(asyncio.run(run()))
