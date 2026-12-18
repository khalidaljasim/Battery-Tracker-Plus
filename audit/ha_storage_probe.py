"""Isolated package rehearsal with the HA service registry and file-backed Store.

Uses disposable config directories only. No HA startup, scanner, radio, or account.
"""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from types import MappingProxyType, SimpleNamespace
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers.storage import Store

from custom_components import bm7
from custom_components.bm7 import advanced
from custom_components.bm7.advanced_toolkit import metrics, protocol


def entry(key):
    return ConfigEntry(
        domain="bm7",
        version=1,
        minor_version=1,
        entry_id=key,
        title="Synthetic",
        source="user",
        unique_id=key,
        state=ConfigEntryState.LOADED,
        discovery_keys=MappingProxyType({}),
        data={
            "device_address": key,
            "state_algorithm": "by_device",
            "temperature_unit": "°C",
            "temperature_offset": 0,
            "voltage_offset": 0,
            "update_interval": 900,
        },
        options={"retain": True},
    )


async def rehearse(directory):
    hass = HomeAssistant(directory)
    entries = {key: entry(key) for key in ("fixture_a", "fixture_b")}
    hass.config_entries = SimpleNamespace(
        async_get_entry=entries.get,
        async_forward_entry_setups=AsyncMock(),
        async_unload_platforms=AsyncMock(return_value=True),
    )
    hass.auth = SimpleNamespace(
        async_get_user=AsyncMock(return_value=SimpleNamespace(is_admin=True))
    )
    assert await bm7.async_setup(hass, {})

    async def action(key, name, **kwargs):
        return await hass.services.async_call(
            "bm7",
            name,
            {"entry_id": key, **kwargs},
            blocking=True,
            return_response=True,
            context=Context(user_id="fixture"),
        )

    a, b = entries.values()
    firmware = protocol.encrypt_command(bytes.fromhex("d1550102010025")).hex()
    previous = {
        "version": {
            "received_at": "2025-01-01T00:00:00+00:00",
            "capture": {
                "kind": "version",
                "outcome": "response_candidate",
                "frames_hex": [firmware],
            },
        }
    }
    await Store(hass, 1, "bm7.advanced.fixture_a").async_save(previous)
    for item in entries.values():
        assert await bm7.async_setup_entry(hass, item)
        await item.runtime_data.coordinator.async_save_poll_stats()
    m = a.runtime_data.coordinator.advanced_manager
    assert metrics.metric(m, "firmware_version_candidate") == "2.1"
    assert (
        metrics.metric(
            b.runtime_data.coordinator.advanced_manager, "firmware_version_candidate"
        )
        is None
    )
    await action(
        a.entry_id,
        "import_charge",
        encrypted_frame=protocol.encrypt_command(
            bytes.fromhex("d1550403010528053c000a")
        ).hex(),
        received_at="2025-01-01T00:01:00+00:00",
    )
    assert (await action(b.entry_id, "test_history"))["total"] == 0
    assert await bm7.async_unload_entry(hass, a)
    assert a.options["retain"] is True
    key = a.entry_id
    a = entries[key] = entry(key)
    # Check the saved JSON with a fresh HA Store, independent of manager state.
    evidence = await Store(hass, 1, "bm7.advanced.fixture_a").async_load()
    assert (
        evidence["last_candidate"]["version"]["capture"]
        == previous["version"]["capture"]
    )
    assert len(evidence["test_archive"]) == 1
    assert await bm7.async_setup_entry(hass, a)
    assert a.options["retain"] is True
    assert (await action(a.entry_id, "test_history"))["total"] == 1
    assert (
        metrics.metric(
            a.runtime_data.coordinator.advanced_manager, "firmware_version_candidate"
        )
        == "2.1"
    )
    for item in entries.values():
        assert await bm7.async_unload_entry(hass, item)
    await bm7.async_remove_entry(hass, a)
    await hass.async_block_till_done()
    files = {p.name for p in (Path(directory) / ".storage").iterdir()}
    assert (
        "bm7.advanced.fixture_a" not in files
        and "bm7.poll_stats.fixture_a" not in files
    )
    assert "bm7.poll_stats.fixture_b" in files
    hass.import_executor.shutdown(wait=True)


if __name__ == "__main__":
    with (
        TemporaryDirectory() as isolated,
        patch.object(
            advanced, "connect", side_effect=AssertionError("radio forbidden")
        ) as radio,
    ):
        asyncio.run(rehearse(isolated))
        radio.assert_not_called()
    print(
        "HA file store, service calls, legacy upgrade, reload and isolated removal passed"
    )
