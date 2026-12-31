"""
This module contains the BM7DataUpdateCoordinator class, which manages fetching data from the BM7 device.
"""

from __future__ import annotations

import asyncio
import time
import logging
from datetime import timedelta, datetime, timezone
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .utils import convert_temperature
from .device_metadata import identify_tracker
from .poll_stats import PollStats
from .advanced_toolkit.protocol import motion_fields
from .battery import Battery
from .bm7_connect import BM7Connector, BM7Data, poll_error
from .const import (
    CONF_TEMPERATURE_UNIT,
    DOMAIN,
    CONF_DEVICE_ADDRESS,
    CONF_UPDATE_INTERVAL,
    CONF_VOLTAGE_OFFSET,
    CONF_TEMPERATURE_OFFSET,
    KEY_BLUETOOTH_SCANNER,
    KEY_CVR_MAX,
    KEY_CVR_MIN,
    KEY_DVR_MAX,
    KEY_DVR_MIN,
    KEY_DEVICE_PERCENTAGE,
    KEY_RAPID_ACCELERATION,
    KEY_RAPID_DECELERATION,
    KEY_STATE_ALGORITHM,
    KEY_PERCENTAGE,
    KEY_RSSI,
    KEY_SOC_MAX,
    KEY_SOC_MIN,
    KEY_SOD_MAX,
    KEY_SOD_MIN,
    KEY_STATE,
    KEY_DEVICE_STATE,
    KEY_TEMPERATURE_CORRECTED,
    KEY_TEMPERATURE_DEVICE,
    KEY_TEMPERATURE_UNIT,
    KEY_VOLTAGE_CORRECTED,
    KEY_VOLTAGE_DEVICE,
)

if TYPE_CHECKING:
    from . import BM7ConfigEntry

_LOGGER = logging.getLogger(__name__)


class BM7DataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the BM7 device."""

    def __init__(self, hass: HomeAssistant, config_entry: BM7ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.hass = hass
        self.config_entry = config_entry
        self.device_address = config_entry.data[CONF_DEVICE_ADDRESS]
        self._battery = Battery(config_entry.data)
        self.tracker_identity = None
        self.radio_listener = None
        self.radio = {"ble_state": "idle", "operation": None}
        self.poll_seconds = config_entry.data[CONF_UPDATE_INTERVAL]
        self.operation_lock = asyncio.Lock()
        self.poll_stats = PollStats()
        self._stats_store = Store(hass, 1, f"{DOMAIN}.poll_stats.{config_entry.entry_id}")
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=config_entry,
            update_interval=timedelta(seconds=config_entry.data[CONF_UPDATE_INTERVAL]),
        )

    def radio_update(self, **fields):
        if not hasattr(self, "radio"):
            self.radio = {}
        self.radio.update(fields)
        if listener := getattr(self, "radio_listener", None):
            try:
                listener()
            except Exception:
                # A missing HA entity must never prevent transport cleanup.
                _LOGGER.debug("Could not publish tracker status", exc_info=True)

    @asynccontextmanager
    async def radio_session(self, kind, deadline):
        # Caller owns the per-entry operation lock through cancellation and cleanup.
        now = datetime.now(timezone.utc).isoformat()
        self.radio_update(operation=kind, operation_started=now, ble_state="connecting")
        try:
            async with asyncio.timeout(deadline):
                yield
        finally:
            self._active_client = None
            self.radio_update(operation=None, operation_started=None,
                              ble_state="unknown" if self.radio["ble_state"] in
                              ("connected", "disconnecting") else "idle")

    def link_changed(self, state, client=None):
        self._active_client = client if state == "connected" else None
        self.radio_update(ble_state=state)

    def link_lost(self, client):
        # Ignore delayed disconnects from a previous scanner or session.
        if client is getattr(self, "_active_client", None) and client is not None:
            self.link_changed("disconnected")

    def poll_delay(self):
        base = getattr(self, "poll_seconds", None)
        if base is None:
            return
        failures = self.poll_stats.consecutive_failures
        # Return to the user's interval after recovery or repeated loss.
        delay = min(base, 30 * 2 ** (failures - 1)) if 1 <= failures <= 4 else base
        self.update_interval = timedelta(seconds=delay)
        self.radio_update(poll_interval=base, next_poll_seconds=delay)

    async def async_load_poll_stats(self) -> None:
        try:
            self.poll_stats = PollStats.restore(await self._stats_store.async_load())
        except Exception:
            _LOGGER.warning("Could not restore BM7 polling statistics", exc_info=True)

    async def async_save_poll_stats(self) -> None:
        try:
            await self._stats_store.async_save(self.poll_stats.diagnostics())
        except Exception:
            _LOGGER.warning("Could not save BM7 polling statistics", exc_info=True)

    async def _async_update_data(self) -> dict:
        async with self.operation_lock:
            manager = getattr(self, "advanced_manager", None)
            if manager is not None and manager._closed:
                raise UpdateFailed("Tracker entry is unloading")
            result = await self._async_poll_locked()
            if manager is not None and not manager._closed:
                try:
                    soc = result[KEY_DEVICE_PERCENTAGE]
                    alarms = await manager.observe_soc_locked(soc)
                    for event in alarms:
                        manager.notification_sink(event)
                    suppressed = manager.alarm_settings["enabled"] and any(
                        stamp >= 0 for stamp in manager.alarm_sent.values()
                    )
                    updates = await manager.observe_periodic_locked(
                        soc, result[KEY_DEVICE_STATE], result[KEY_VOLTAGE_DEVICE],
                        soc_alarm=suppressed,
                    )
                    for event in updates:
                        manager.notification_sink(event)
                except Exception:
                    manager.last_alert_delivery = "processing_error"
                    _LOGGER.warning("Local battery alarm processing failed", exc_info=True)
            return result

    async def _async_poll_locked(self) -> dict:
        """Fetch fresh data; never report cached data as a successful poll."""
        started = time.monotonic()
        connector = None
        processing = False
        try:
            connector: BM7Connector = BM7Connector(
                hass=self.hass, address=self.device_address
            )
            connector.link_changed = self.link_changed
            connector.link_lost = self.link_lost
            async with self.radio_session("poll", 65):
                data: BM7Data = await connector.get_data()
            processing = True
            identity = identify_tracker(getattr(data.Advertisement, 'LocalName', None))
            if identity is not None:
                self.tracker_identity = identity
            _LOGGER.debug(
                "BM7 %s got data: RealTime=%s Adv=%s",
                self.device_address,
                getattr(data, "RealTime", None),
                getattr(data, "Advertisement", None),
            )
            voltage_corrected = (
                data.RealTime.Voltage + self.config_entry.data[CONF_VOLTAGE_OFFSET]
            )
            temperature_unit = self.config_entry.data[CONF_TEMPERATURE_UNIT]
            temperature_corrected = (
                convert_temperature(data.RealTime.Temperature, temperature_unit)
                + self.config_entry.data[CONF_TEMPERATURE_OFFSET]
            )
            self._battery.update(data.RealTime, voltage_corrected)
            _LOGGER.debug(
                "BM7 %s voltage=%r temp=%r pct=%r state=%r rssi=%r scanner=%r",
                self.device_address,
                getattr(data.RealTime, "Voltage", None),
                getattr(data.RealTime, "Temperature", None),
                getattr(data.RealTime, "Percent", None),
                getattr(data.RealTime, "State", None),
                getattr(data.Advertisement, "RSSI", None) if data.Advertisement else None,
                getattr(data.Advertisement, "Scanner", None) if data.Advertisement else None,
            )
            motion = motion_fields(data.RealTime.RapidAcceleration, data.RealTime.RapidDeceleration)
            result = {
                "motion_a_raw": motion["motion_a_raw"],
                "motion_b_raw": motion["motion_b_raw"],
                KEY_VOLTAGE_DEVICE: data.RealTime.Voltage,
                KEY_VOLTAGE_CORRECTED: voltage_corrected,
                KEY_TEMPERATURE_DEVICE: data.RealTime.Temperature,
                KEY_TEMPERATURE_UNIT: temperature_unit,
                KEY_TEMPERATURE_CORRECTED: temperature_corrected,
                KEY_PERCENTAGE: self._battery.percent,
                KEY_STATE: self._battery.state.value,
                KEY_RSSI: data.Advertisement.RSSI if data.Advertisement else None,
                KEY_DVR_MIN: self._battery.range.dvr.min,
                KEY_DVR_MAX: self._battery.range.dvr.max,
                KEY_CVR_MIN: self._battery.range.cvr.min,
                KEY_CVR_MAX: self._battery.range.cvr.max,
                KEY_SOD_MIN: self._battery.range.sod.min,
                KEY_SOD_MAX: self._battery.range.sod.max,
                KEY_SOC_MIN: self._battery.range.soc.min,
                KEY_SOC_MAX: self._battery.range.soc.max,
                KEY_STATE_ALGORITHM: self._battery.info.state_algorithm.value,
                KEY_DEVICE_PERCENTAGE: data.RealTime.Percent,
                KEY_DEVICE_STATE: data.RealTime.State,
                KEY_RAPID_ACCELERATION: motion["rapid_acce"],
                KEY_RAPID_DECELERATION: motion["rapid_dece"],
                KEY_BLUETOOTH_SCANNER: data.Advertisement.Scanner if data.Advertisement else None,
            }
            recovered = self.poll_stats.consecutive_failures > 0
            self.poll_stats.record(True, time.monotonic() - started)
            if recovered:
                self.radio_update(recovered_at=self.poll_stats.last_success.isoformat())
            self.radio_update(scanner_fallback=getattr(connector, "errors", [])[-12:])
            return result
        except Exception as exc:
            self.poll_stats.record(False, time.monotonic() - started)
            errors = [] if processing else getattr(connector, "errors", [])
            if not errors:
                stage = (
                    "processing"
                    if processing
                    else getattr(connector, "stage", "discovery")
                )
                errors = [poll_error(stage, exc, getattr(connector, "rank", 0))]
            rank = errors[-1]["scanner"]
            primary = next(item for item in errors if item["scanner"] == rank)
            self.radio_update(
                scanner_fallback=[],
                last_failure_stage=primary["stage"],
                last_failure_reason=primary["error"],
                last_failure_at=self.poll_stats.last_attempt.isoformat(),
                poll_errors=errors[-12:],
            )
            raise UpdateFailed(
                f"BM7 poll failed during {primary['stage']}: {primary['error']}"
            ) from exc
        finally:
            manager = getattr(self, "advanced_manager", None)
            finals = getattr(connector, "charge_finals", None)
            if manager is not None and isinstance(finals, dict) and finals:
                await manager.receive_charge_locked(finals)
            self.poll_delay()
            await self.async_save_poll_stats()

    def get_diagnostic_data(self) -> dict:
        """Return diagnostic data for the BM7 device."""
        return {
            "device_address": self.device_address,
            "battery": self._battery.get_diagnostic_data(),
            "tracker_identity": self.tracker_identity,
            "data": self.data,
            "polling": self.poll_stats.diagnostics(),
            "last_update_success": self.last_update_success,
            "last_exception": type(self.last_exception).__name__ if self.last_exception else None,
            "update_interval": self.update_interval.seconds,
            "microsecond": self._microsecond,
        }
