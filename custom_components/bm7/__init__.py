"""
This module sets up the BM7 component for Home Assistant.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
import logging
from awesomeversion import AwesomeVersion

from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.const import __version__ as HA_VERSION

from .const import (
    COMPONENT,
    DOMAIN,
    MIN_REQUIRED_HA_VERSION,
    PLATFORMS
)
from .coordinator import BM7DataUpdateCoordinator
from .advanced import setup_manager
from .actions import register_actions

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.config_entries import ConfigEntry


@dataclass
class BM7Data:
    """Holds global data for BM7."""

    coordinator: BM7DataUpdateCoordinator


type BM7ConfigEntry = ConfigEntry[BM7Data]

_LOGGER = logging.getLogger(__name__)


def is_ha_supported() -> bool:
    """Return True, if current HA version is supported."""
    if AwesomeVersion(HA_VERSION) >= MIN_REQUIRED_HA_VERSION:
        return True
    _LOGGER.error(
        'Unsupported HA version! Please upgrade home assistant at least to "%s"',
        MIN_REQUIRED_HA_VERSION,
    )
    return False


async def async_setup(
        hass: HomeAssistant,
        config: dict
):
    """Set up the BM7 component."""
    register_actions(hass)
    _LOGGER.debug("BM7 component is set up")
    return True


async def async_setup_entry(
        hass: HomeAssistant,
        entry: BM7ConfigEntry
) -> bool:
    """Set up BM7 from a config entry."""
    if not is_ha_supported():
        return False
    coordinator = BM7DataUpdateCoordinator(hass, entry)
    await coordinator.async_load_poll_stats()
    await setup_manager(coordinator)
    entry.runtime_data = BM7Data(coordinator)
    if hass.data.get(DOMAIN) is None:
        hass.data.setdefault(
            DOMAIN,
            {COMPONENT: EntityComponent(_LOGGER, DOMAIN, hass)}
        )
    hass.data[DOMAIN][entry.entry_id] = entry.data
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except BaseException:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        await coordinator.advanced_manager.close()
        raise
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    try:
        await coordinator.advanced_manager.restore_history_schedule()
    except Exception:
        _LOGGER.warning("Could not restore experimental schedule", exc_info=True)
    return True


async def async_unload_entry(
        hass: HomeAssistant,
        entry: BM7ConfigEntry
) -> bool:
    """Unload a config entry."""
    manager = entry.runtime_data.coordinator.advanced_manager
    try:
        await manager.close()
        unload_ok: bool = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    except BaseException:
        manager.reopen(rollback=True)
        raise
    if not unload_ok:
        manager.reopen(rollback=True)
    if unload_ok:
        del hass.data[DOMAIN][entry.entry_id]
        if len(hass.data[DOMAIN]) == 0:
            hass.data.pop(DOMAIN)
    return unload_ok


async def async_remove_entry(hass: HomeAssistant, entry: BM7ConfigEntry) -> None:
    """Remove only this explicitly deleted entry's local BM7 stores.

    Unload/reload deliberately retains them. HA owns entity/recorder lifecycle;
    no recorder purge, physical erase or other tracker is touched here.
    """
    from homeassistant.helpers.storage import Store
    for namespace in ("advanced", "poll_stats"):
        await Store(hass, 1, f"{DOMAIN}.{namespace}.{entry.entry_id}").async_remove()


async def async_reload_entry(
        hass: HomeAssistant,
        entry: BM7ConfigEntry
) -> None:
    """Reload the config entry when it changed."""
    await hass.config_entries.async_reload(entry.entry_id)
