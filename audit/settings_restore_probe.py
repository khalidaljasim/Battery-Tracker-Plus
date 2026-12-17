"""Check the staged manager's option edits and reload against memory storage."""

import asyncio
import sys
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(sys.argv[1]) / "custom_components/bm7"))
from advanced_toolkit.manager import AdvancedManager


async def run():
    old = {"enabled": True, "thresholds": [60, 79]}
    store = AsyncMock()
    store.async_load.return_value = {"alarm_settings": deepcopy(old)}
    connect = AsyncMock()
    m = AdvancedManager(asyncio.Lock(), connect, store)
    await m.load()
    assert m.alarm_settings == old
    store.async_save.assert_not_called()
    await m.configure_alarms(enabled=False)
    assert m.alarm_settings["thresholds"] == old["thresholds"]
    extra = {
        "daily_enabled": False,
        "daily_hours": 9,
        "abnormal_enabled": True,
        "abnormal_hours": 9,
        "scheduled_crank_enabled": False,
        "alarm_enabled": True,
        "lower_threshold": 60,
    }
    await m.save_app_alerts(**extra, upper_threshold=79)
    assert m.alarm_settings == old
    for edit in (
        lambda: m.configure_alarms(lower_threshold=61),
        lambda: m.save_app_alerts(**extra, upper_threshold=78),
    ):
        try:
            await edit()
        except ValueError:
            pass
        else:
            raise AssertionError("New narrow pair accepted")
        assert m.alarm_settings == old
    await m.configure_alarms(upper_threshold=80)
    assert m.alarm_settings["thresholds"] == [60, 80]
    profile = {"nominal_voltage": 12, "battery_type": 1, "soc_type": 1, "scene": 1}
    saved = await m.save_app_profile(**profile, lead_type=3)
    curve = list(saved["settings"]["effective_curve_v"])
    curve[0] = 13.25
    await m.save_app_profile(**profile, lead_type=3, curve=curve, commit=True)
    before = deepcopy(m.app_profile_settings)
    preview = await m.save_app_profile(**profile, lead_type=2)
    assert m.app_profile_settings == before and before["stored_curve_v"] == curve
    assert preview["settings"]["stored_curve_v"] is None
    await m.save_app_profile(
        **profile,
        lead_type=2,
        commit=True,
        expected_preview_sha256=preview["settings"]["local_preview_sha256"],
    )
    assert m.app_profile_settings["stored_curve_v"] is None
    assert (await m.save_app_profile(**profile, lead_type=3))["settings"][
        "effective_curve_v"
    ] != curve
    connect.assert_not_called()
    print(
        "Legacy alarm restore, edits, preview isolation and confirmed curve reset passed"
    )


asyncio.run(run())
