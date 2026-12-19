"""Exercise real config entries and sensor forwarding with unavailable radios."""

import asyncio
from unittest.mock import patch

from ha_storage_probe import entry
from homeassistant import bootstrap, loader
from homeassistant.config_entries import ConfigEntries, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.bm7.coordinator import BM7DataUpdateCoordinator


async def check(directory, previous=None):
    hass = HomeAssistant(directory)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    hass.config.components.update({"bluetooth_adapters", "device_tracker"})
    hass.config_entries = ConfigEntries(hass, {})
    old = entry("02:00:00:00:00:01")
    second = entry("02:00:00:00:00:02")
    if previous is None:
        await Store(hass, 1, "core.config_entries").async_save(
            {"entries": [old.as_dict(), second.as_dict()]}
        )
    await bootstrap.async_load_base_functionality(hass)
    entries = hass.config_entries
    item = entries.async_get_entry(old.entry_id)
    other = entries.async_get_entry(second.entry_id)
    registry = er.async_get(hass)

    legacy = "bm7_voltage_02:00:00:00:00:01"
    renamed = "sensor.saved_battery_voltage"
    if previous is None:
        voltage = registry.async_get_or_create(
            "sensor", "bm7", legacy, config_entry=item
        )
        registry.async_update_entity(voltage.entity_id, new_entity_id=renamed)
        registry.async_get_or_create(
            "sensor",
            "bm7",
            "bm7_temperature_02:00:00:00:00:01",
            config_entry=item,
            disabled_by=er.RegistryEntryDisabler.USER,
        )

    def identities(target=item):
        return {
            e.unique_id: e.entity_id
            for e in er.async_entries_for_config_entry(registry, target.entry_id)
        }

    with patch.object(
        BM7DataUpdateCoordinator,
        "_async_update_data",
        side_effect=UpdateFailed("simulated offline"),
    ) as poll:
        await hass.async_start()
        try:
            assert await entries.async_setup(item.entry_id)
            await hass.async_block_till_done()
            before = identities()
            peer = identities(other)
            if previous is not None:
                assert (before, peer) == previous
            assert other.data == second.data and other.options == second.options
            disabled_id = before["bm7_temperature_02:00:00:00:00:01"]
            assert len(before) == len(peer) == 24
            assert before.keys().isdisjoint(peer)
            assert set(before.values()).isdisjoint(peer.values())
            assert other.state == ConfigEntryState.LOADED
            assert await entries.async_reload(item.entry_id)
            await hass.async_block_till_done()
            assert item.state == ConfigEntryState.LOADED
            assert (
                identities() == before
                and item.options == old.options
                and item.data == old.data
            )
            assert before[legacy] == renamed
            assert hass.states.get(renamed).state == "unavailable"
            assert (
                registry.async_get(disabled_id).disabled_by
                == er.RegistryEntryDisabler.USER
            )
            assert hass.states.get(disabled_id) is None
            assert poll.await_count == 3
            assert await entries.async_unload(item.entry_id)
            assert other.state == ConfigEntryState.LOADED and identities(other) == peer
            assert await entries.async_unload(other.entry_id)
            print("HA loader preserved 2 x 24 sensor IDs and isolated unload")
            return before, peer
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        saved = asyncio.run(check(directory))
        asyncio.run(check(directory, saved))
