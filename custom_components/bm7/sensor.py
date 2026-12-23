"""Sensor platform for BM7 integration."""


from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional, final
import logging

from homeassistant.core import HomeAssistant
from homeassistant.components.sensor import (
    SensorEntity,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.const import (
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfElectricPotential,
    UnitOfTemperature,
    PERCENTAGE,
)

from .const import (
    DOMAIN,
    KEY_BLUETOOTH_SCANNER,
    KEY_CVR_MAX,
    KEY_CVR_MIN,
    KEY_DVR_MAX,
    KEY_DVR_MIN,
    KEY_STATE_ALGORITHM,
    KEY_SOC_MAX,
    KEY_SOC_MIN,
    KEY_SOD_MAX,
    KEY_SOD_MIN,
    KEY_VOLTAGE_CORRECTED,
    KEY_VOLTAGE_DEVICE,
    KEY_TEMPERATURE_CORRECTED,
    KEY_TEMPERATURE_DEVICE,
    KEY_TEMPERATURE_UNIT,
    KEY_PERCENTAGE,
    KEY_STATE,
    KEY_RSSI,
    KEY_DEVICE_PERCENTAGE,
    KEY_DEVICE_STATE,
    KEY_RAPID_ACCELERATION,
    KEY_RAPID_DECELERATION,
    TRANSLATION_KEY_BLUETOOTH_SCANNER,
    TRANSLATION_KEY_VOLTAGE,
    TRANSLATION_KEY_TEMPERATURE,
    TRANSLATION_KEY_PERCENTAGE,
    TRANSLATION_KEY_STATE,
    TRANSLATION_KEY_RSSI,
    TRANSLATION_KEY_DEVICE_PERCENTAGE,
    TRANSLATION_KEY_DEVICE_STATE,
    TRANSLATION_KEY_RAPID_ACCELERATION,
    TRANSLATION_KEY_RAPID_DECELERATION,
)
from .bm7_connect import BM7RealTimeState
from .battery import Battery, BatteryState
from .advanced_sensor import archive_sensors, registered_beta13_sensors

if TYPE_CHECKING:
    from . import BM7ConfigEntry
    from .coordinator import BM7DataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: BM7ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up BM7 sensors based on a config entry."""
    coordinator = config_entry.runtime_data.coordinator
    await coordinator.async_refresh()

    current = archive_sensors(coordinator)
    entities = [
        BM7VoltageSensor(coordinator),
        BM7TemperatureSensor(coordinator),
        BM7PercentageSensor(coordinator),
        BM7StateSensor(coordinator),
        BM7RssiSensor(coordinator),
        BM7DevicePercentageSensor(coordinator),
        BM7DeviceStateSensor(coordinator),
        BM7RapidAccelerationSensor(coordinator),
        BM7RapidDecelerationSensor(coordinator),
        BM7BluetoothScannerSensor(coordinator),
        BM7LastSuccessfulPollSensor(coordinator),
        BM7PollOutcomeSensor(coordinator),
        *current,
        *registered_beta13_sensors(coordinator, er.async_get(hass), config_entry.entry_id, current),
    ]
    async_add_entities(entities)


class BM7SensorEntity(CoordinatorEntity, SensorEntity):
    """Base class for BM7 sensor entities."""

    def __init__(self, coordinator: BM7DataUpdateCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_extra_state_attributes = {}
        self._device_address = coordinator.device_address

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""
        identity = self.coordinator.tracker_identity
        return DeviceInfo(
            identifiers={(DOMAIN, self._device_address)},
            name=f"BM7 {self._device_address}",
            manufacturer=identity[0] if identity else "BM7",
            model=identity[1] if identity else "Battery Monitor BM7",
        )

    @property
    def unique_id(self) -> str:
        """Return a unique ID for the sensor."""
        return f"{DOMAIN}_{self._attr_translation_key.lower()}_{self._device_address}"


@final
class BM7VoltageSensor(BM7SensorEntity):
    """Voltage sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_VOLTAGE
    _attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT
    _attr_device_class = SensorDeviceClass.VOLTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:flash"
    _attr_suggested_display_precision = 2

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        raw = next((data[k] for k in (
            KEY_VOLTAGE_CORRECTED, KEY_VOLTAGE_DEVICE, "voltage", "Voltage"
        ) if data.get(k) is not None), None)
        if raw is None:
            return None
        try:
            return round(float(raw), 2)
        except (TypeError, ValueError):
            return None


@final
class BM7TemperatureSensor(BM7SensorEntity):
    """Temperature sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:thermometer"

    @property
    def state(self):
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_TEMPERATURE_CORRECTED)

    @property
    def native_value(self):
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_TEMPERATURE_CORRECTED)

    @property
    def native_unit_of_measurement(self):
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_TEMPERATURE_UNIT)

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return {
            key: (self.coordinator.data or {}).get(key)
            for key in [
                KEY_TEMPERATURE_DEVICE,
                KEY_TEMPERATURE_CORRECTED,
                KEY_TEMPERATURE_UNIT,
            ]
        }


@final
class BM7PercentageSensor(BM7SensorEntity):
    """Percentage sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_PERCENTAGE
    # _attr_unit_of_measurement = PERCENTAGE
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> Optional[int]:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_PERCENTAGE)

    @property
    def icon(self) -> str:
        return Battery.percent_to_icon(self.native_value)

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        return {
            key: (self.coordinator.data or {}).get(key)
            for key in [
                KEY_VOLTAGE_CORRECTED,
                KEY_STATE_ALGORITHM,
                KEY_DVR_MIN,
                KEY_DVR_MAX,
                KEY_CVR_MIN,
                KEY_CVR_MAX,
                KEY_SOD_MIN,
                KEY_SOD_MAX,
                KEY_SOC_MIN,
                KEY_SOC_MAX,
            ]
        }


@final
class BM7StateSensor(BM7SensorEntity):
    """State sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_STATE

    @property
    def native_value(self) -> str:
        """Return the state of the sensor."""
        if self.coordinator.data is None:
            return BatteryState.Unknown.value
        state_str = self.coordinator.data.get(KEY_STATE)
        if state_str in BatteryState._value2member_map_:
            return state_str
        return BatteryState.Unknown.value

    @property
    def icon(self) -> str:
        """Return the icon of the sensor based on the BatteryState."""
        state = self.native_value
        if state == BatteryState.Unknown.value:
            return "mdi:battery-unknown"
        elif state == BatteryState.UnderVoltage.value:
            return "mdi:alert-octagon"
        elif state == BatteryState.Charging.value:
            return "mdi:battery-charging"
        elif state == BatteryState.Idle.value:
            return "mdi:battery-check"
        elif state == BatteryState.Discharging.value:
            return "mdi:battery-arrow-down"
        elif state == BatteryState.OverVoltage.value:
            return "mdi:flash-triangle"
        else:
            return "mdi:battery-unknown"


@final
class BM7RssiSensor(BM7SensorEntity):
    """Signal Strength RSSI sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_RSSI
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:wifi"
    _attr_entity_registry_enabled_default = False

    @property
    def native_value(self) -> Optional[int]:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_RSSI)


@final
class BM7DevicePercentageSensor(BM7SensorEntity):
    """Device Percentage sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_DEVICE_PERCENTAGE
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    @property
    def native_value(self) -> Optional[int]:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_DEVICE_PERCENTAGE)

    @property
    def icon(self) -> str:
        return Battery.percent_to_icon(self.native_value)


@final
class BM7DeviceStateSensor(BM7SensorEntity):
    """Device State sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_DEVICE_STATE
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    @property
    def native_value(self) -> Optional[int]:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_DEVICE_STATE)

    @property
    def state(self) -> str:
        if self.native_value is not None:
            try:
                device_state: BM7RealTimeState = BM7RealTimeState(self.native_value)
                if device_state == BM7RealTimeState.BatteryOk:
                    return BatteryState.Ok.value
                elif device_state == BM7RealTimeState.LowVoltage:
                    return BatteryState.LowVoltage.value
                elif device_state == BM7RealTimeState.Charging:
                    return BatteryState.Charging.value
                elif isinstance(self.native_value, int):
                    return str(self.native_value)
            except ValueError:
                return str(self.native_value)
        return BatteryState.Unknown.value

    @property
    def icon(self) -> str:
        if self.native_value is not None:
            try:
                device_state: BM7RealTimeState = BM7RealTimeState(self.native_value)
                if device_state == BM7RealTimeState.BatteryOk:
                    return "mdi:battery-check"
                elif device_state == BM7RealTimeState.LowVoltage:
                    return "mdi:alert-octagon"
                elif device_state == BM7RealTimeState.Charging:
                    return "mdi:battery-charging"
            except ValueError:
                pass
        return "mdi:battery-unknown"


@final
class BM7BluetoothScannerSensor(BM7SensorEntity):
    """Bluetooth Scanner sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_BLUETOOTH_SCANNER
    _attr_icon = "mdi:bluetooth"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    @property
    def native_value(self) -> Optional[str]:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_BLUETOOTH_SCANNER)


@final
class BM7RapidAccelerationSensor(BM7SensorEntity):
    """Rapid Acceleration sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_RAPID_ACCELERATION
    # _attr_unit_of_measurement = "mV/s"
    # _attr_device_class = SensorDeviceClass.ACCELERATION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    @property
    def native_value(self) -> Optional[int]:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_RAPID_ACCELERATION)


@final
class BM7RapidDecelerationSensor(BM7SensorEntity):
    """Rapid Deceleration sensor."""

    _attr_has_entity_name = True
    _attr_translation_key = TRANSLATION_KEY_RAPID_DECELERATION
    # _attr_unit_of_measurement = "mV/s"
    # _attr_device_class = SensorDeviceClass.ACCELERATION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    @property
    def native_value(self) -> Optional[int]:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(KEY_RAPID_DECELERATION)


class BM7PollDiagnosticSensor(BM7SensorEntity):
    """Local diagnostic state remains readable when the tracker is out of range."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        return True

    @property
    def unique_id(self) -> str:
        return f"{DOMAIN}_{self._diagnostic_key}_{self._device_address}"


class BM7LastSuccessfulPollSensor(BM7PollDiagnosticSensor):
    """UTC time of last successful fresh poll including restored statistics."""

    _diagnostic_key = "last_successful_poll"
    _attr_name = "Last successful poll"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:clock-check-outline"

    @property
    def native_value(self):
        return self.coordinator.poll_stats.last_success


class BM7PollOutcomeSensor(BM7PollDiagnosticSensor):
    """Outcome of last completed coordinator poll, not an active BLE connection."""

    _diagnostic_key = "poll_outcome"
    _attr_name = "Poll outcome"
    _attr_icon = "mdi:bluetooth"

    @property
    def native_value(self):
        return self.coordinator.poll_stats.last_outcome

    @property
    def extra_state_attributes(self):
        return {**self.coordinator.poll_stats.diagnostics(),
                "restored_poll": self.coordinator.poll_stats.restored,
                **getattr(self.coordinator, "radio", {})}

    async def async_added_to_hass(self):
        from homeassistant.components import bluetooth
        from homeassistant.core import callback
        from datetime import datetime, timezone
        from time import monotonic

        await super().async_added_to_hass()
        owner = self.coordinator
        owner.radio_listener = self.async_write_ha_state
        self.async_on_remove(lambda: setattr(owner, "radio_listener", None))
        if "bluetooth" not in self.hass.config.components:
            return

        last = None

        @callback
        def seen(info, change):
            nonlocal last
            # Ignore old advertisements replayed by the HA scanner cache.
            if not isinstance(info.time, (int, float)):
                return
            age = monotonic() - info.time
            if not 0 <= age < 60 or (last is not None and info.time - last < 30):
                return
            last = info.time
            owner.radio_update(
                advertisement_at=datetime.fromtimestamp(
                    datetime.now(timezone.utc).timestamp() - age, timezone.utc
                ).isoformat(),
                advertisement_rssi=info.rssi,
            )

        self.async_on_remove(bluetooth.async_register_callback(
            self.hass, seen, {"address": self._device_address},
            bluetooth.BluetoothScanningMode.PASSIVE,
        ))
