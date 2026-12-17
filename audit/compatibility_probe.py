"""Exercise the two conflicting legacy contracts on the staged manager offline."""

import asyncio
import sys
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(sys.argv[1]) / "custom_components/bm7"))
from advanced_toolkit.manager import AdvancedManager


async def run():
    connect = AsyncMock(side_effect=AssertionError("No transport expected"))
    store = AsyncMock()
    manager = AdvancedManager(asyncio.Lock(), connect, store)
    observe = AsyncMock(return_value={"profile": 0x23})
    options = {
        "nominal_voltage": 12,
        "battery_type": 1,
        "lead_type": 1,
        "scene": 1,
        "curve": None,
        "expected_current_profile": 0x22,
        "confirm_profile": 0x21,
        "enable": True,
    }
    try:
        await manager.configure_tracker(observe, soc_type=0, **options)
    except ValueError as exc:
        assert "seven APK battery profiles" in str(exc)
    else:
        raise AssertionError("Unsupported profile accepted")
    observe.assert_not_awaited()
    store.async_save.assert_not_awaited()
    result = await manager.configure_tracker(observe, soc_type=1, **options)
    assert result["outcome"] == "precondition_not_met"
    persisted = deepcopy(store.async_save.await_args.args[0])
    assert persisted["configuration_attempt"]["outcome"] == "precondition_not_met"
    persisted["configuration_attempt"]["outcome"] = "in_progress"
    store.async_load.return_value = persisted
    await manager.load()
    assert manager.configuration_attempt["outcome"] == "interrupted_state_unknown"
    await manager.start_history_schedule(enable=True)
    try:
        await manager.configure_notifications(abnormal_enabled=True)
        assert not manager.scheduled_crank_allowed()
        await manager.configure_notifications(scheduled_crank_enabled=True)
        await manager.configure_notifications(abnormal_enabled=True)
        assert manager.scheduled_crank_allowed()
        await manager.configure_notifications(scheduled_crank_enabled=False)
        assert not manager.scheduled_crank_allowed()
        await manager.configure_notifications(scheduled_crank_enabled=True)
        await manager.configure_notifications(abnormal_enabled=False)
        assert not manager.scheduled_crank_allowed()
    finally:
        await manager.close()
    connect.assert_not_called()
    print(
        "Unsupported profile rejection, interruption recovery and explicit crank preferences passed"
    )


asyncio.run(run())
