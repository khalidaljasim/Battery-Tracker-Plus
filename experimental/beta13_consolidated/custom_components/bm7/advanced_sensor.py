"""Disabled-by-default experimental candidate diagnostic sensors."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.const import UnitOfElectricPotential
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from .advanced_toolkit.metrics import ARCHIVE_METRICS, EVIDENCE_METRICS, LOCAL_CONFIG_METRICS, METRICS, metric, metric_attributes
from .const import DOMAIN

class AdvancedCandidateSensor(SensorEntity):
    _attr_has_entity_name=True
    _attr_entity_category=EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default=False
    _attr_should_poll=False
    def __init__(self,coordinator,key):
        self.manager=coordinator.advanced_manager
        self.key=key
        self._attr_name='Experimental '+key.replace('_',' ')
        self._attr_unique_id=f'{DOMAIN}_experimental_{key}_{coordinator.device_address}'
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,coordinator.device_address)})
        if key.endswith('_voltage') or key=='observed_nominal_voltage_candidate':
            self._attr_device_class=SensorDeviceClass.VOLTAGE
            self._attr_native_unit_of_measurement=UnitOfElectricPotential.VOLT
        elif key == 'cranking_duration_ms':
            self._attr_device_class=SensorDeviceClass.DURATION
            self._attr_native_unit_of_measurement='ms'
        elif key == 'charging_ripple_mv':
            self._attr_device_class=SensorDeviceClass.VOLTAGE
            self._attr_native_unit_of_measurement='mV'
    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.manager.subscribe(self.async_write_ha_state))
    @property
    def native_value(self):
        return metric(self.manager,self.key)
    @property
    def available(self):
        return self.native_value is not None
    @property
    def extra_state_attributes(self):
        if self.key in ARCHIVE_METRICS or self.key in EVIDENCE_METRICS or self.key in LOCAL_CONFIG_METRICS:
            return metric_attributes(self.manager,self.key)
        kind,_=METRICS[self.key]
        latest=self.manager.read(kind) or {}
        record=(self.manager.read(kind,candidate=True) or {}) if self.key == 'firmware_version_candidate' else latest
        return {'hardware_validated':False,'capture_received_at':record.get('received_at'),
                'capture_outcome':record.get('capture',{}).get('outcome'),
                'latest_capture_received_at':latest.get('received_at'),
                'latest_capture_outcome':latest.get('capture',{}).get('outcome'),
                'latest_session_error':latest.get('session_error'),
                'latest_transport_error':latest.get('capture',{}).get('transport_error'),
                'latest_notification_cleanup_error':latest.get('capture',{}).get('notification_cleanup_error')}

def candidate_sensors(coordinator):
    return [AdvancedCandidateSensor(coordinator,key) for key in METRICS]
