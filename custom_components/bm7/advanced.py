"""Local read-only manager. No vendor or active test actions."""

import asyncio
from contextlib import asynccontextmanager
import logging
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components.bluetooth import async_scanner_devices_by_address
from homeassistant.exceptions import HomeAssistantError, ConfigEntryNotReady
from homeassistant.helpers.storage import Store
from .advanced_toolkit.manager import AdvancedManager
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


@asynccontextmanager
async def connect(coordinator):
    scanners = sorted(
        async_scanner_devices_by_address(
            coordinator.hass, coordinator.device_address, connectable=True
        ),
        key=lambda s: s.advertisement.rssi,
        reverse=True,
    )
    client = None
    async with asyncio.timeout(45):
        for scanner in scanners:
            try:
                client = await establish_connection(
                    BleakClientWithServiceCache,
                    scanner.ble_device,
                    coordinator.device_address,
                    max_attempts=2,
                )
                break
            except Exception:
                _LOGGER.debug("Experimental scanner connection failed", exc_info=True)
    if client is None:
        raise HomeAssistantError("No scanner connected to tracker")
    try:
        yield client
    finally:
        await asyncio.wait_for(client.disconnect(), 10)


async def setup_manager(coordinator):
    manager = AdvancedManager(
        coordinator.operation_lock,
        lambda: connect(coordinator),
        Store(
            coordinator.hass,
            1,
            f"{DOMAIN}.advanced.{coordinator.config_entry.entry_id}",
        ),
        settle_seconds=1.0,
        notification_sink=lambda event: coordinator.hass.bus.async_fire(
            "bm7_battery_notification",
            {**event, "entry_id": coordinator.config_entry.entry_id},
        ),
    )
    try:
        await manager.load()
    except Exception as exc:
        # Never overwrite a previously saved archive when loading fails.
        raise ConfigEntryNotReady("Unable to load local tracker storage") from exc
    coordinator.advanced_manager = manager
