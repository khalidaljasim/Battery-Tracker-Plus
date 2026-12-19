"""Entry-local diagnostic projections of stored observations."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfElectricPotential, UnitOfTime
from homeassistant.helpers.entity import DeviceInfo, EntityCategory

from .advanced_toolkit.metrics import metric
from .advanced_toolkit.result_archive import stamp
from .const import DOMAIN

EVENTS = {
    "cranking_voltage": ("cranking", "voltage_v"),
    "cranking_duration_raw": ("cranking", "duration_raw"),
    "cranking_status": ("cranking", "status_label_candidate"),
    "charging_no_load_voltage": ("charging_stage_3", "no_load_v"),
    "charging_load_voltage": ("charging_stage_3", "load_v"),
    "charging_ripple_raw": ("charging_stage_3", "ripple_raw"),
    "charging_status": ("charging_stage_3", "status_label_candidate"),
}


class ArchiveSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False

    def __init__(self, coordinator, key):
        self.manager = coordinator.advanced_manager
        self.key = key
        self._attr_name = key.replace("_", " ").capitalize()
        # Keep staged diagnostic IDs for existing users.
        self._attr_unique_id = (
            f"{DOMAIN}_experimental_{key}_{coordinator.device_address}"
        )
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.device_address)}
        )
        # Retain prior unique IDs. The APK renders these words without scaling.
        if key == "cranking_duration_raw":
            self._attr_name = "Cranking duration"
            self._attr_device_class = SensorDeviceClass.DURATION
            self._attr_native_unit_of_measurement = UnitOfTime.MILLISECONDS
        elif key == "charging_ripple_raw":
            self._attr_name = "Charging ripple"
            self._attr_device_class = SensorDeviceClass.VOLTAGE
            self._attr_native_unit_of_measurement = UnitOfElectricPotential.MILLIVOLT
        elif key.endswith("_voltage"):
            self._attr_device_class = SensorDeviceClass.VOLTAGE
            self._attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.manager.subscribe(self.async_write_ha_state))

    def _event(self):
        kind, _ = EVENTS[self.key]
        rows = [
            row for row in self.manager.test_archive.values() if row["kind"] == kind
        ]
        if not rows:
            return None, None, False
        # CrankDao.getLast orders by event time. ChargeDao uses the phone's
        # receipt clock. Do not let an undated or future crank displace a
        # plausible dated result, or pick a winner between conflicting frames.
        basis = "received_at"
        if kind == "cranking":
            dated = [
                row
                for row in rows
                if row["device_timestamp_candidate_utc"] is not None
                and stamp(row["device_timestamp_candidate_utc"])
                <= stamp(row["received_at"])
            ]
            if dated:
                basis = "device_time_candidate"
                newest = max(row["device_timestamp_raw"] for row in dated)
                rows = [row for row in dated if row["device_timestamp_raw"] == newest]
                if len(rows) > 1:
                    return None, basis, True
        if basis == "received_at":
            latest = max(stamp(row["received_at"]) for row in rows)
            rows = [row for row in rows if stamp(row["received_at"]) == latest]
            if len(rows) > 1:
                return None, basis, True
        return rows[0], basis, False

    @property
    def native_value(self):
        if self.key in EVENTS:
            row, _, _ = self._event()
            if row is None:
                return None
            field = EVENTS[self.key][1]
            return (
                row[field]
                if field == "status_label_candidate"
                else row["decoded"][field]
            )
        if self.key == "pending_history_count":
            return len(self.manager.pending_history)
        return metric(self.manager, self.key)

    @property
    def extra_state_attributes(self):
        if self.key in EVENTS:
            row, basis, conflict = self._event()
            row = row or {}
            return {
                "selection_basis": basis,
                "conflicting_event_candidate": conflict,
                **{
                    k: row.get(k)
                    for k in (
                        "received_at",
                        "source",
                        "device_timestamp_candidate_utc",
                        "hardware_validated",
                    )
                },
            }
        if self.key == "firmware_version_candidate":
            stored = self.manager.read("version", candidate=True) or {}
            return {
                "received_at": stored.get("received_at"),
                "hardware_validated": False,
            }
        if self.key == "pending_history_count":
            return dict(self.manager.history_progress)
        return {}


def archive_sensors(coordinator):
    return [
        ArchiveSensor(coordinator, key)
        for key in (
            "firmware_version_candidate",
            "history_archive_count",
            "pending_history_count",
            "saved_app_profile_label",
            "saved_app_application_label",
            *EVENTS,
        )
    ]
