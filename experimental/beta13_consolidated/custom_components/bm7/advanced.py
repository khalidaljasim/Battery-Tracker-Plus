"""Experimental, admin-only advanced diagnostics for the existing BM7 domain."""
import asyncio
from contextlib import asynccontextmanager
import logging
from datetime import datetime
import voluptuous as vol
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components.bluetooth import async_scanner_devices_by_address
from homeassistant.core import SupportsResponse
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from .advanced_toolkit.manager import AdvancedManager
from .advanced_toolkit.capture import REQUESTS
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
SERVICE = 'experimental_capture'
SUMMARY_SERVICE = 'experimental_capture_summary'
READ_SERVICE = 'experimental_read_capture'
ANALYZE_SERVICE = 'experimental_analyze_history'
SCHEMA = vol.Schema({vol.Required('entry_id'):str, vol.Required('kind'):vol.In(tuple(REQUESTS)),
                     vol.Required('enable'):vol.In([True]),
                     vol.Optional('allow_active_test',default=False):bool,
                     vol.Optional('history_records'):vol.All(int,vol.Range(min=1,max=51840)),
                     vol.Optional('timeout',default=45):vol.All(vol.Coerce(float),vol.Range(min=1,max=120))})

@asynccontextmanager
async def connect(coordinator):
    scanners = sorted(async_scanner_devices_by_address(coordinator.hass, coordinator.device_address,
                     connectable=True),key=lambda s:s.advertisement.rssi,reverse=True)
    client = None
    async with asyncio.timeout(45):
        for scanner in scanners:
            try:
                client = await establish_connection(BleakClientWithServiceCache,scanner.ble_device,
                    coordinator.device_address,max_attempts=2)
                break
            except Exception:
                _LOGGER.debug('Experimental scanner connection failed',exc_info=True)
    if client is None:
        raise HomeAssistantError('No scanner connected to tracker')
    try:
        yield client
    finally:
        await asyncio.wait_for(client.disconnect(),10)

async def setup_manager(coordinator):
    manager = AdvancedManager(coordinator.operation_lock,lambda:connect(coordinator),
              Store(coordinator.hass,1,f'{DOMAIN}.advanced.{coordinator.config_entry.entry_id}'),
              settle_seconds=1.0,notification_sink=lambda event:
                  coordinator.hass.bus.async_fire('bm7_battery_notification',
                      {**event,'entry_id':coordinator.config_entry.entry_id}))
    try:
        await manager.load()
    except Exception:
        _LOGGER.warning('Could not restore experimental capture archive',exc_info=True)
    coordinator.advanced_manager = manager

async def require_admin(hass, call):
    user = await hass.auth.async_get_user(call.context.user_id) if call.context.user_id else None
    if user is None or not user.is_admin:
        raise HomeAssistantError('An authenticated administrator must explicitly request capture')

async def get_manager(hass, call):
    await require_admin(hass,call)
    entry = hass.config_entries.async_get_entry(call.data['entry_id'])
    if entry is None or entry.domain != DOMAIN or entry.state != ConfigEntryState.LOADED or not getattr(entry,'runtime_data',None):
        raise HomeAssistantError('Select a loaded BM7 configuration entry')
    manager = getattr(entry.runtime_data.coordinator,'advanced_manager',None)
    if manager is None:
        raise HomeAssistantError('Advanced capture is unavailable')
    return manager

async def register_services(hass):
    if not hass.services.has_service(DOMAIN,SERVICE):
        async def run(call):
            manager = await get_manager(hass,call)
            try:
                record=await manager.run(call.data['kind'],enable=call.data['enable'],
                    allow_active_test=call.data['allow_active_test'],timeout=call.data['timeout'],
                    history_records=call.data.get('history_records'))
                for event in record.get('notification_events',[]):
                    hass.bus.async_fire('bm7_battery_notification',{**event,'entry_id':call.data['entry_id']})
                return record
            except (ValueError,PermissionError,TimeoutError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,SERVICE,run,schema=SCHEMA,supports_response=SupportsResponse.ONLY)
    if not hass.services.has_service(DOMAIN,SUMMARY_SERVICE):
        async def summary(call):
            manager = await get_manager(hass,call)
            return manager.summary()
        hass.services.async_register(DOMAIN,SUMMARY_SERVICE,summary,
            schema=vol.Schema({vol.Required('entry_id'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,READ_SERVICE):
        async def read(call):
            manager = await get_manager(hass,call)
            record = manager.read(call.data['kind'],candidate=call.data['candidate'])
            if record is None:
                raise HomeAssistantError('No capture has been recorded for this command')
            return record
        hass.services.async_register(DOMAIN,READ_SERVICE,read,
            schema=vol.Schema({vol.Required('entry_id'):str,
                               vol.Required('kind'):vol.In(tuple(REQUESTS)),
                               vol.Optional('candidate',default=False):bool}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,ANALYZE_SERVICE):
        async def analyze(call):
            manager=await get_manager(hass,call)
            try:
                raw=call.data['history_hex']
                if len(raw)>2097152:
                    raise ValueError('History payload exceeds limit')
                anchor=datetime.fromisoformat(call.data['first_timestamp']) if 'first_timestamp' in call.data else None
                return await manager.analyze_history(bytes.fromhex(raw),first_timestamp=anchor,
                    newest_first=call.data['newest_first'])
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,ANALYZE_SERVICE,analyze,
            schema=vol.Schema({vol.Required('entry_id'):str,vol.Required('history_hex'):vol.All(str,vol.Length(min=2,max=2097152)),
                               vol.Optional('first_timestamp'):str,vol.Optional('newest_first',default=True):bool}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_reconcile_history'):
        async def reconcile(call):
            manager = await get_manager(hass,call)
            try:
                reference = datetime.fromisoformat(call.data['reference'])
                if reference.utcoffset() is None:
                    raise ValueError('Reference must include a timezone')
                return await manager.reconcile_history(reference,
                    reference_source=call.data['reference_source'],commit=call.data['commit'])
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_reconcile_history',reconcile,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('reference'):str,
                vol.Required('reference_source'):vol.All(str,vol.Length(min=1,max=512)),
                vol.Optional('commit',default=False):bool}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_history_archive'):
        async def archive(call):
            manager = await get_manager(hass,call)
            try:
                before = datetime.fromisoformat(call.data['before']) if 'before' in call.data else None
                return await manager.read_history_archive(limit=call.data['limit'],before=before)
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_history_archive',archive,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Optional('limit',default=100):vol.All(int,vol.Range(min=1,max=500)),
                vol.Optional('before'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_plan_history'):
        async def plan(call):
            manager = await get_manager(hass,call)
            try:
                return await manager.plan_history_sync(datetime.fromisoformat(call.data['now']),
                    cap=call.data['cap'])
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_plan_history',plan,
            schema=vol.Schema({vol.Required('entry_id'):str,vol.Required('now'):str,
                vol.Optional('cap',default=10):vol.All(int,vol.Range(min=1,max=10))}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_history_schedule'):
        async def schedule(call):
            manager = await get_manager(hass,call)
            try:
                action = call.data['action']
                if action == 'start':
                    return await manager.start_history_schedule(enable=call.data['enable'],
                        interval_seconds=call.data['interval_seconds'], persist=call.data['persist'],
                        auto_import=call.data['auto_import'], reference_timezone=call.data.get('reference_timezone'))
                if action == 'stop':
                    return await manager.stop_history_schedule()
                return manager.history_schedule_status()
            except (ValueError,PermissionError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_history_schedule',schedule,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('action'):vol.In(('start','stop','status')),
                vol.Optional('enable',default=False):bool,
                vol.Optional('interval_seconds',default=900):vol.All(int,vol.Range(min=900,max=86400)),
                vol.Optional('persist',default=False):bool, vol.Optional('auto_import',default=False):bool,
                vol.Optional('reference_timezone'):str}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_journey_summary'):
        async def journeys(call):
            manager = await get_manager(hass,call)
            try:
                return await manager.journey_summary()
            except RuntimeError as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_journey_summary',journeys,
            schema=vol.Schema({vol.Required('entry_id'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_history_coverage'):
        async def coverage(call):
            manager = await get_manager(hass,call)
            try:
                through = datetime.fromisoformat(call.data['through']) if 'through' in call.data else None
                return await manager.history_coverage(through=through)
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_history_coverage',coverage,
            schema=vol.Schema({vol.Required('entry_id'):str,vol.Optional('through'):str}),supports_response=SupportsResponse.ONLY)



    if not hass.services.has_service(DOMAIN,'experimental_preview_configuration'):
        from .advanced_toolkit.apk_parity import configuration_preview

        async def preview_configuration(call):
            await get_manager(hass,call)
            try:
                data = dict(call.data)
                data.pop('entry_id')
                return configuration_preview(**data)
            except ValueError as exc:
                raise HomeAssistantError(str(exc)) from exc

        hass.services.async_register(DOMAIN,'experimental_preview_configuration',preview_configuration,
            schema=vol.Schema({
                vol.Required('entry_id'):str,
                vol.Required('nominal_voltage'):vol.In((6,12,24)),
                vol.Required('battery_type'):vol.All(int,vol.Range(min=0,max=255)),
                vol.Required('lead_type'):vol.All(int,vol.Range(min=0,max=255)),
                vol.Required('soc_type'):vol.All(int,vol.Range(min=0,max=255)),
                vol.Required('scene'):vol.All(int,vol.Range(min=1,max=8)),
                vol.Optional('curve'):vol.All([vol.Any(int,float)],vol.Length(min=11,max=11)),
                vol.Optional('observed_profile'):vol.All(int,vol.Range(min=0,max=255)),
            }),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_soc_alarms'):
        async def alarms(call):
            manager = await get_manager(hass,call)
            try:
                if call.data['action']=='status':
                    return manager.alarm_status()
                return await manager.configure_alarms(**{k:v for k,v in call.data.items() if k not in ('entry_id','action')})
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        threshold=vol.All(int,vol.Range(min=0,max=100))
        hass.services.async_register(DOMAIN,'experimental_soc_alarms',alarms,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('action'):vol.In(('status','configure')),
                vol.Optional('enabled'):bool,
                vol.Optional('lower_threshold'):threshold,
                vol.Optional('upper_threshold'):threshold}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_guided_charging'):
        async def guided(call):
            manager = await get_manager(hass,call)
            action=call.data['action']
            try:
                if action=='status':
                    return manager.guided_status()
                if action=='reset':
                    return await manager.reset_guided_charging()
                stage=int(action[-1])
                record=await manager.run(f'charging_stage_{stage}',enable=call.data['enable'],
                    allow_active_test=call.data['allow_active_test'],timeout=call.data['timeout'],guided=True)
                return {'capture':record,'guide':manager.guided_status()}
            except (ValueError,PermissionError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_guided_charging',guided,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('action'):vol.In(('status','reset','stage_1','stage_2','stage_3')),
                vol.Optional('enable',default=False):bool,
                vol.Optional('allow_active_test',default=False):bool,
                vol.Optional('timeout',default=45):vol.All(vol.Coerce(float),vol.Range(min=1,max=120))}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_capture_history_range'):
        async def capture_range(call):
            manager = await get_manager(hass,call)
            try:
                return await manager.run('history',enable=call.data['enable'],
                    history_records=call.data['record_count'],
                    history_start_offset=call.data['start_offset'],timeout=call.data['timeout'])
            except (ValueError,PermissionError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_capture_history_range',capture_range,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('enable'):vol.In([True]),
                vol.Required('start_offset'):vol.All(int,vol.Range(min=1,max=51839)),
                vol.Required('record_count'):vol.All(int,vol.Range(min=1,max=60)),
                vol.Optional('timeout',default=45):vol.All(vol.Coerce(float),vol.Range(min=1,max=120))}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_observe_history_offset'):
        async def observe_offset(call):
            manager=await get_manager(hass,call)
            try:
                return await manager.run('history',enable=call.data['enable'],
                    history_records=call.data['record_count'],
                    history_start_offset=call.data['start_offset'],
                    timeout=call.data['timeout'],raw_offset_probe=True)
            except (ValueError,PermissionError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_observe_history_offset',observe_offset,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('enable'):vol.In([True]),
                vol.Required('start_offset'):vol.All(int,vol.Range(min=1,max=10)),
                vol.Required('record_count'):vol.All(int,vol.Range(min=1,max=10)),
                vol.Optional('timeout',default=45):vol.All(vol.Coerce(float),vol.Range(min=1,max=45))}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_offset_review'):
        async def offset_review(call):
            manager=await get_manager(hass,call)
            try:
                return await manager.review_offset_observation()
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_offset_review',offset_review,
            schema=vol.Schema({vol.Required('entry_id'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_reconcile_offset'):
        async def reconcile_offset(call):
            manager=await get_manager(hass,call)
            try:
                return await manager.reconcile_offset_observation(
                    datetime.fromisoformat(call.data['first_timestamp']),
                    newest_first=call.data['newest_first'],reference_source=call.data['reference_source'],
                    capture_received_at=call.data['capture_received_at'],commit=call.data['commit'])
            except (ValueError,RuntimeError,TypeError,KeyError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_reconcile_offset',reconcile_offset,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('first_timestamp'):str,vol.Required('newest_first'):bool,
                vol.Required('reference_source'):vol.All(str,vol.Length(min=1,max=512)),
                vol.Required('capture_received_at'):str,vol.Optional('commit',default=False):bool}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_rebuild_journeys'):
        async def rebuild_journeys(call):
            manager=await get_manager(hass,call)
            try:
                return await manager.rebuild_journey_candidates(commit=call.data['commit'])
            except (ValueError,RuntimeError,TypeError,KeyError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_rebuild_journeys',rebuild_journeys,
            schema=vol.Schema({vol.Required('entry_id'):str,vol.Optional('commit',default=False):bool}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_profile_status'):
        async def profile_status(call):
            manager=await get_manager(hass,call)
            if call.data['action']=='status':
                return {'last_observation':manager.profile_observation,
                    'last_configuration_attempt':manager.configuration_attempt,
                    'curve_readback_available':False,'configuration_verified':False,
                    'write_precondition_eligible':False,'hardware_validated':False}
            entry=hass.config_entries.async_get_entry(call.data['entry_id'])
            address=entry.runtime_data.coordinator.device_address
            try:
                return await manager.refresh_profile_observation(lambda:observe_profile(hass,address))
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_profile_status',profile_status,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Optional('action',default='status'):vol.In(('status','observe'))}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_assessment_preview'):
        async def assessment_preview(call):
            manager=await get_manager(hass,call)
            try:
                return manager.assessment_preview(call.data['nominal_voltage'],call.data['battery_type'])
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_assessment_preview',assessment_preview,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('nominal_voltage'):vol.In((12,24)),
                vol.Required('battery_type'):vol.All(int,vol.Range(min=0,max=255))}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_app_range_plan'):
        async def app_range_plan(call):
            await get_manager(hass,call)
            from .advanced_toolkit.apk_history import day_range_plan
            from zoneinfo import ZoneInfoNotFoundError
            try:
                return day_range_plan(datetime.fromisoformat(call.data['now']),
                    datetime.fromisoformat(call.data['target']),call.data['days'],
                    app_timezone=call.data['app_timezone'])
            except (ValueError,TypeError,OverflowError,ZoneInfoNotFoundError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_app_range_plan',app_range_plan,
            schema=vol.Schema({vol.Required('entry_id'):str,vol.Required('now'):str,
                vol.Required('target'):str,vol.Required('days'):vol.All(int,vol.Range(min=1,max=72)),
                vol.Required('app_timezone'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_app_offset_preview'):
        async def app_offset_preview(call):
            manager=await get_manager(hass,call)
            from zoneinfo import ZoneInfoNotFoundError
            try:
                return await manager.app_offset_preview(app_timezone=call.data['app_timezone'])
            except (ValueError,RuntimeError,ZoneInfoNotFoundError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_app_offset_preview',app_offset_preview,
            schema=vol.Schema({vol.Required('entry_id'):str,vol.Required('app_timezone'):str}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_app_profile_status'):
        async def app_profile_status(call):
            manager=await get_manager(hass,call)
            return manager.app_profile_status()
        hass.services.async_register(DOMAIN,'experimental_app_profile_status',app_profile_status,
            schema=vol.Schema({vol.Required('entry_id'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_app_profile_settings'):
        async def app_profile_settings(call):
            manager=await get_manager(hass,call)
            data=dict(call.data)
            data.pop('entry_id')
            try:
                return await manager.save_app_profile(**data)
            except (ValueError,RuntimeError,TypeError,OverflowError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_app_profile_settings',app_profile_settings,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('nominal_voltage'):vol.In((6,12,24)),
                vol.Required('battery_type'):vol.All(int,vol.Range(min=0,max=255)),
                vol.Required('lead_type'):vol.All(int,vol.Range(min=0,max=255)),
                vol.Required('soc_type'):vol.All(int,vol.Range(min=0,max=255)),
                vol.Required('scene'):vol.All(int,vol.Range(min=1,max=8)),
                vol.Optional('curve'):vol.All([vol.Any(int,float)],vol.Length(min=11,max=11)),
                vol.Optional('reset_curve',default=False):bool,
                vol.Optional('commit',default=False):bool}),supports_response=SupportsResponse.ONLY)

    # Named APK configuration and app-managed records. These actions are
    # authenticated admin-only through get_manager, and preview by default.
    from .advanced_toolkit.app_catalog import PROFILES, SCENES, CURRENCIES, TRIP_TYPES, TRIP_PURPOSES, catalog

    def choice_int(value):
        if type(value) is int:
            return value
        if isinstance(value,str) and value.isascii() and value.isdigit():
            return int(value)
        raise vol.Invalid('Choose a listed integer')

    def register_app_action(name,handler,fields):
        if not hass.services.has_service(DOMAIN,name):
            hass.services.async_register(DOMAIN,name,handler,
                schema=vol.Schema({vol.Required('entry_id'):str,**fields}),
                supports_response=SupportsResponse.ONLY)

    async def app_catalog(call):
        await get_manager(hass,call)
        try:
            return catalog(call.data.get('nominal_voltage'))
        except ValueError as exc:
            raise HomeAssistantError(str(exc)) from exc
    register_app_action('experimental_app_configuration_catalog',app_catalog,{
        vol.Optional('nominal_voltage'):vol.All(choice_int,vol.In((6,12,24)))})

    async def named_app_profile(call):
        manager=await get_manager(hass,call)
        try:
            return await manager.save_named_profile(**{k:v for k,v in call.data.items() if k!='entry_id'})
        except (ValueError,TypeError,RuntimeError,OverflowError) as exc:
            raise HomeAssistantError(str(exc)) from exc
    register_app_action('experimental_named_app_profile',named_app_profile,{
        vol.Required('nominal_voltage'):vol.All(choice_int,vol.In((6,12,24))),
        vol.Required('profile'):vol.In(tuple(PROFILES)),
        vol.Required('scene'):vol.All(choice_int,vol.In(tuple(SCENES))),
        vol.Optional('curve'):vol.All([vol.Any(int,float)],vol.Length(min=11,max=11)),
        vol.Optional('reset_curve',default=False):bool,vol.Optional('commit',default=False):bool})

    async def edit_soc_point(call):
        manager=await get_manager(hass,call)
        try:
            return await manager.edit_soc_point(**{k:v for k,v in call.data.items() if k!='entry_id'})
        except (ValueError,RuntimeError,TypeError) as exc:
            raise HomeAssistantError(str(exc)) from exc
    register_app_action('experimental_edit_soc_point',edit_soc_point,{
        vol.Required('soc_percent'):vol.All(choice_int,vol.In(tuple(range(0,101,10)))),
        vol.Required('voltage'):vol.Any(int,float),vol.Optional('commit',default=False):bool})

    async def apply_saved_profile(call):
        manager=await get_manager(hass,call)
        entry=hass.config_entries.async_get_entry(call.data['entry_id'])
        address=entry.runtime_data.coordinator.device_address
        try:
            return await manager.apply_saved_profile(lambda:observe_profile(hass,address),
                **{k:v for k,v in call.data.items() if k!='entry_id'})
        except (ValueError,PermissionError,RuntimeError,TypeError) as exc:
            raise HomeAssistantError(str(exc)) from exc
    register_app_action('experimental_apply_saved_profile',apply_saved_profile,{
        vol.Required('enable'):vol.In([True]),
        vol.Required('expected_current_profile'):vol.All(int,vol.Range(min=0,max=255)),
        vol.Required('confirm_profile'):vol.All(int,vol.Range(min=0,max=255)),
        vol.Required('confirmation_sha256'):vol.All(str,vol.Match(r'^[0-9a-f]{64}$'))})

    async def app_preferences(call):
        manager=await get_manager(hass,call)
        return manager.local_preferences()
    register_app_action('experimental_app_preferences_status',app_preferences,{})

    async def save_preferences(call):
        manager=await get_manager(hass,call)
        try:
            return await manager.save_local_preferences(**{k:v for k,v in call.data.items() if k!='entry_id'})
        except (ValueError,RuntimeError,TypeError) as exc:
            raise HomeAssistantError(str(exc)) from exc
    optional_decimal=vol.Any(None,str,int,float)
    register_app_action('experimental_app_preferences',save_preferences,{
        vol.Optional('device_name'):str,vol.Optional('distance_unit'):vol.In(('km','mi')),
        vol.Optional('fuel_unit'):vol.In(('L/100KM','MPG')),vol.Optional('currency'):vol.In(CURRENCIES),
        vol.Optional('fuel_price'):optional_decimal,vol.Optional('fuel_consumption'):optional_decimal,
        vol.Optional('gps_preference'):bool,vol.Optional('mpg_convention'):vol.In((None,'US','Imperial')),
        vol.Optional('chart_days'):vol.All(choice_int,vol.In((1,3,5))),
        vol.Optional('chart_series'):vol.All([vol.In(('voltage','soc','temperature'))],vol.Length(min=1,max=3)),
        vol.Optional('commit',default=False):bool})

    async def app_history_card(call):
        manager=await get_manager(hass,call)
        from homeassistant.helpers import entity_registry as er
        from .advanced_toolkit.dashboard import app_history_cards
        entry=hass.config_entries.async_get_entry(call.data['entry_id'])
        rows=er.async_entries_for_config_entry(er.async_get(hass),entry.entry_id)
        return app_history_cards(rows,entry.entry_id,entry.runtime_data.coordinator.device_address,
            manager.local_preferences()['settings'],entry.title)
    register_app_action('experimental_app_history_card',app_history_card,{})

    async def annotate_journey(call):
        manager=await get_manager(hass,call)
        try:
            return await manager.annotate_journey(**{k:v for k,v in call.data.items() if k!='entry_id'})
        except (ValueError,RuntimeError,TypeError,KeyError) as exc:
            raise HomeAssistantError(str(exc)) from exc
    register_app_action('experimental_journey_metadata',annotate_journey,{
        vol.Required('journey_id'):str,vol.Optional('trip_type'):vol.In(TRIP_TYPES),
        vol.Optional('purpose'):vol.In((None,*TRIP_PURPOSES)),
        vol.Optional('parking_fee'):optional_decimal,vol.Optional('toll_fee'):optional_decimal,
        vol.Optional('remarks'):str,vol.Optional('distance'):vol.Any(None,int,float),
        vol.Optional('distance_unit'):vol.In((None,'km','mi')),vol.Optional('distance_source'):vol.Any(None,str),
        vol.Optional('refresh_cost_basis',default=False):bool,vol.Optional('commit',default=False):bool})

    async def app_export(call):
        manager=await get_manager(hass,call)
        from datetime import date,timedelta,time
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        try:
            data=dict(call.data); data.pop('entry_id')
            tz=ZoneInfo(data.pop('timezone',hass.config.time_zone))
            start=date.fromisoformat(data.pop('start_date'))
            end=date.fromisoformat(data.pop('end_date'))
            if end<start:
                raise ValueError('End date precedes start date')
            result=await manager.app_report(start=datetime.combine(start,time.min,tzinfo=tz),
                end=datetime.combine(end+timedelta(days=1),time.min,tzinfo=tz),**data)
            return {**result,'timezone':str(tz),'entry_id':call.data['entry_id']}
        except (ValueError,RuntimeError,TypeError,OverflowError,ZoneInfoNotFoundError) as exc:
            raise HomeAssistantError(str(exc)) from exc
    register_app_action('experimental_app_export',app_export,{
        vol.Required('kind'):vol.In(('history','journeys')),vol.Required('start_date'):str,vol.Required('end_date'):str,
        vol.Optional('timezone'):str,vol.Optional('limit',default=500):vol.All(int,vol.Range(min=1,max=500)),
        vol.Optional('offset',default=0):vol.All(int,vol.Range(min=0,max=51840)),
        vol.Optional('format',default='json'):vol.In(('json','csv'))})

    async def parking_timer(call):
        manager=await get_manager(hass,call)
        try:
            return await manager.control_parking_timer(**{k:v for k,v in call.data.items() if k!='entry_id'})
        except (ValueError,RuntimeError,TypeError) as exc:
            raise HomeAssistantError(str(exc)) from exc
    register_app_action('experimental_parking_timer',parking_timer,{
        vol.Required('action'):vol.In(('status','start','cancel')),
        vol.Optional('minutes'):vol.All(choice_int,vol.Range(min=10,max=1440)),
        vol.Optional('replace_active',default=False):bool,vol.Optional('commit',default=False):bool})

    if not hass.services.has_service(DOMAIN,'experimental_read_profile'):
        async def read_profile(call):
            manager=await get_manager(hass,call)
            entry=hass.config_entries.async_get_entry(call.data['entry_id'])
            address=entry.runtime_data.coordinator.device_address
            try:
                result=await manager.read_profile(lambda:observe_profile(hass,address))
                return {'observation':result,'hardware_validated':False}
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_read_profile',read_profile,
            schema=vol.Schema({vol.Required('entry_id'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_dashboard_card'):
        async def dashboard_card(call):
            await get_manager(hass,call)
            from homeassistant.helpers import entity_registry as er
            from .advanced_toolkit.dashboard import diagnostic_card
            entry=hass.config_entries.async_get_entry(call.data['entry_id'])
            rows=er.async_entries_for_config_entry(er.async_get(hass),entry.entry_id)
            return diagnostic_card(rows,entry.entry_id,entry.runtime_data.coordinator.device_address,
                entry.title)
        hass.services.async_register(DOMAIN,'experimental_dashboard_card',dashboard_card,
            schema=vol.Schema({vol.Required('entry_id'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_inspect_scanner_profile'):
        async def inspect_scanner_profile(call):
            manager=await get_manager(hass,call)
            entry=hass.config_entries.async_get_entry(call.data['entry_id'])
            address=entry.runtime_data.coordinator.device_address
            from .advanced_toolkit.configuration import scanner_profile_candidates
            async def inspect():
                scanners=async_scanner_devices_by_address(hass,address,connectable=False)
                return scanner_profile_candidates(scanners,address)
            try:
                return await manager.read_profile(inspect)
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_inspect_scanner_profile',inspect_scanner_profile,
            schema=vol.Schema({vol.Required('entry_id'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_write_configuration'):
        async def write_configuration(call):
            manager=await get_manager(hass,call)
            entry=hass.config_entries.async_get_entry(call.data['entry_id'])
            address=entry.runtime_data.coordinator.device_address
            options=dict(call.data)
            options.pop('entry_id')
            try:
                return await manager.configure_tracker(lambda:observe_profile(hass,address),**options)
            except (ValueError,PermissionError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        byte=vol.All(int,vol.Range(min=0,max=255))
        hass.services.async_register(DOMAIN,'experimental_write_configuration',write_configuration,
            schema=vol.Schema({vol.Required('entry_id'):str,vol.Required('enable'):vol.In([True]),
                vol.Required('nominal_voltage'):vol.In((6,12,24)),
                vol.Required('battery_type'):byte,vol.Required('lead_type'):byte,
                vol.Required('soc_type'):byte,vol.Required('scene'):vol.All(int,vol.Range(min=1,max=8)),
                vol.Required('expected_current_profile'):byte,vol.Required('confirm_profile'):byte,
                vol.Optional('curve',default=None):vol.Any(None,vol.All([vol.Any(int,float)],vol.Length(min=11,max=11)))}),
            supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_configuration_status'):
        async def configuration_status(call):
            manager=await get_manager(hass,call)
            return {'last_attempt':manager.configuration_attempt,'hardware_validated':False}
        hass.services.async_register(DOMAIN,'experimental_configuration_status',configuration_status,
            schema=vol.Schema({vol.Required('entry_id'):str}),supports_response=SupportsResponse.ONLY)

    if not hass.services.has_service(DOMAIN,'experimental_battery_notifications'):
        from .advanced_toolkit.notifications import INTERVALS
        async def notifications(call):
            manager=await get_manager(hass,call)
            try:
                if call.data['action']=='status':
                    return manager.notification_status()
                options={k:v for k,v in call.data.items() if k not in ('entry_id','action')}
                return await manager.configure_notifications(**options)
            except (ValueError,RuntimeError) as exc:
                raise HomeAssistantError(str(exc)) from exc
        hass.services.async_register(DOMAIN,'experimental_battery_notifications',notifications,
            schema=vol.Schema({vol.Required('entry_id'):str,
                vol.Required('action'):vol.In(('status','configure')),
                vol.Optional('daily_enabled'):bool,
                vol.Optional('daily_hours'):vol.All(choice_int,vol.In(INTERVALS)),
                vol.Optional('abnormal_enabled'):bool,
                vol.Optional('abnormal_hours'):vol.All(choice_int,vol.In(INTERVALS)),
                vol.Optional('scheduled_crank_enabled'):bool}),
            supports_response=SupportsResponse.ONLY)

async def observe_profile(hass,address):
    from homeassistant.components import bluetooth
    from .advanced_toolkit.configuration import wait_profile
    register=getattr(bluetooth,'async_register_advertisement_callback',None)
    if register is None:
        # Do not substitute merged/cache data for a per-packet observation.
        return None
    return await wait_profile(lambda callback:register(hass,callback,address),address)
