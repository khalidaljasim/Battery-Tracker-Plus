"""Run once under archived Beta 13 then against the package using the same synthetic stores."""

import asyncio
import json
from pathlib import Path
from unittest.mock import patch

from ha_storage_probe import entry
from homeassistant import bootstrap, loader
from homeassistant.config_entries import ConfigEntries
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.bm7.coordinator import BM7DataUpdateCoordinator


async def rehearse():
    root = Path.cwd()
    baseline = root / "expected.json"
    old = not baseline.exists()
    downgrade = (root / "downgrade.json").exists()
    hass = HomeAssistant(str(root))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    hass.config.components.update({"bluetooth_adapters", "device_tracker"})
    hass.config_entries = ConfigEntries(hass, {})
    keys = ("02:00:00:00:00:01", "02:00:00:00:00:02")
    if old:
        await Store(hass, 1, "core.config_entries").async_save(
            {"entries": [entry(k).as_dict() for k in keys]}
        )
    await bootstrap.async_load_base_functionality(hass)
    registry = er.async_get(hass)
    entries = hass.config_entries

    def snapshot(key):
        return {
            e.unique_id: [e.entity_id, e.disabled_by]
            for e in er.async_entries_for_config_entry(registry, key)
        }

    with patch.object(
        BM7DataUpdateCoordinator,
        "_async_update_data",
        side_effect=UpdateFailed("offline upgrade"),
    ):
        await hass.async_start()
        try:
            assert await entries.async_setup(keys[0])
            await hass.async_block_till_done()
            if downgrade:
                # This storage is a disposable copy. Never downgrade a real installation this way.
                saved = Store(hass, 1, "bm7.advanced." + keys[0])
                before = await saved.async_load()
                assert before["persistent_alerts"] is True
                manager = entries.async_get_entry(
                    keys[0]
                ).runtime_data.coordinator.advanced_manager
                await manager.save_local_preferences(
                    device_name="Downgrade", commit=True
                )
                after = await Store(hass, 1, "bm7.advanced." + keys[0]).async_load()
                lost = set(before) - set(after)
                assert {
                    "persistent_alerts",
                    "pending_history",
                    "version_legacy_review",
                    "test_archive",
                } <= lost
                print("Unsafe downgrade reproduced", sorted(lost))
                return
            if old:
                for key in keys:
                    assert len(snapshot(key)) == 40, len(snapshot(key))
                    m = entries.async_get_entry(
                        key
                    ).runtime_data.coordinator.advanced_manager
                    await m.save_local_preferences(
                        device_name="First" if key == keys[0] else "", commit=True
                    )
                # Enable every historical diagnostic on A to catch orphaned entities.
                for uid, (eid, disabled) in snapshot(keys[0]).items():
                    if disabled and uid.startswith("bm7_experimental_"):
                        registry.async_update_entity(eid, disabled_by=None)
                baseline.write_text(json.dumps({k: snapshot(k) for k in keys}))
            else:
                expected = json.loads(baseline.read_text())
                for key in keys:
                    current = snapshot(key)
                    assert len(current) == 43
                    assert len(expected[key]) == 40
                    missing = [
                        uid.rsplit("_", 1)[0]
                        for uid, (eid, disabled) in expected[key].items()
                        if current.get(uid) != [eid, disabled]
                        or (
                            not disabled
                            and (
                                hass.states.get(eid) is None
                                or hass.states.get(eid).attributes.get("restored")
                            )
                        )
                    ]
                    assert not missing, missing
                    m = entries.async_get_entry(
                        key
                    ).runtime_data.coordinator.advanced_manager
                    assert m.local_preferences()["settings"]["device_name"] == (
                        "First" if key == keys[0] else ""
                    )
                    assert not m.history_schedule_status()["running"]
                    assert not m.test_archive
                    assert not m.persistent_alerts
                    if key == keys[0]:
                        m.persistent_alerts = True
                        await m._save()
            print(
                "Beta 13 source" if old else "Upgraded",
                [len(snapshot(k)) for k in keys],
            )
            for key in keys:
                assert await entries.async_unload(key)
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    asyncio.run(rehearse())
