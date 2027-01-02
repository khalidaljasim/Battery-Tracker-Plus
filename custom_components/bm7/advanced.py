"""Bluetooth sessions, per-entry storage and optional vendor client binding."""

import asyncio
from contextlib import asynccontextmanager
import logging
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import persistent_notification
from homeassistant.components.bluetooth import async_scanner_devices_by_address
from homeassistant.exceptions import HomeAssistantError, ConfigEntryNotReady
from homeassistant.helpers.storage import Store
from .advanced_toolkit.authorization import VendorAuthorization
from .advanced_toolkit.manager import AdvancedManager
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


def register_vendor_client(entry, *, session, endpoint, type_code, authorize_device,
                           reconnect_profile_sha256=None):
    """Bind an authenticated client to one loaded entry. Call removal on unload.

    Supply reconnect_profile_sha256 only with explicit permission for repeated
    address disclosure, clock and profile submission on this entry's syncs.
    Omitting it preserves one-time manual setup only.

    Only trusted integration code can supply this client. No URL, token or
    Bluetooth command is accepted through a dashboard, service or stored option.
    """
    coordinator = entry.runtime_data.coordinator
    provider = VendorAuthorization(
        coordinator.device_address, session, endpoint, type_code, authorize_device
    )
    return coordinator.advanced_manager.startup.bind_vendor(
        provider, reconnect_profile_sha256=reconnect_profile_sha256
    )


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
                    disconnected_callback=coordinator.link_lost,
                )
                break
            except Exception:
                _LOGGER.debug("Experimental scanner connection failed", exc_info=True)
    if client is None:
        raise HomeAssistantError("No scanner connected to tracker")
    try:
        coordinator.link_changed("connected", client)
        yield client
    finally:
        coordinator.link_changed("disconnecting")
        await asyncio.wait_for(client.disconnect(), 10)
        coordinator.link_changed("idle")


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
        notification_sink=lambda event: deliver(coordinator, event),
    )
    try:
        await manager.load(initial_sync=coordinator.config_entry.data.get("initial_sync") is True)
    except Exception as exc:
        # Never overwrite a previously saved archive when loading fails.
        raise ConfigEntryNotReady("Unable to load local tracker storage") from exc
    manager.radio_session = coordinator.radio_session
    manager.report_radio = coordinator.radio_update
    coordinator.advanced_manager = manager
    coordinator.radio_update(crank_profile=manager.crank_profile())
    record = manager.latest.get("cranking")
    if isinstance(record, dict) and isinstance(record.get("capture"), dict):
        from .advanced_toolkit.manager import crank_fields
        coordinator.radio_update(**crank_fields(record))


def deliver(coordinator, event):
    """Emit existing HA events after durable state, with optional local display."""
    manager = coordinator.advanced_manager
    if manager._closed:
        return
    entry = coordinator.config_entry
    alarm = "threshold_percent" in event
    kind = "soc" if alarm else event["kind"]
    try:
        coordinator.hass.bus.async_fire(
            "bm7_soc_alarm" if alarm else "bm7_battery_notification",
            {**event, "entry_id": entry.entry_id},
        )
        manager.last_alert_delivery = "event"
        if not manager.persistent_alerts:
            return
        if alarm:
            message = f"Battery charge is {event['soc_percent']}% (threshold {event['threshold_percent']}%)."
        elif kind == "periodic_battery_update":
            message = f"Battery charge is {event['soc_percent']}%. Status is {event['status_candidate']}."
        else:
            message = f"Recorded low cranking voltage of {event['voltage_v']:.2f} V."
        persistent_notification.async_create(
            coordinator.hass,
            message,
            title=entry.title,
            notification_id=f"bm7_{entry.entry_id}_{kind}",
        )
        manager.last_alert_delivery = "event_and_notification"
    except Exception:
        manager.last_alert_delivery = "delivery_error"
        _LOGGER.warning("Battery notification delivery failed", exc_info=True)
