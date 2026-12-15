"""APK-derived display helpers, not battery-health or electrical safety limits.
Source: Lsn1.r, Lvn1.r, ChargeBean and CrankVoltBean (APK 1.4.4).
The APK non-24V branch includes 6V; we refuse 6V assessments because the
12V-like thresholds are not established as appropriate for that voltage.
"""
import math
from .apk_parity import f32, ripple_progress


def profile_description(profile):
    if type(profile) is not int or profile>>4 not in (1,2,3) or not 1<=profile&15<=14:
        raise ValueError('Unknown raw profile')
    low=profile&15
    stored=low>=8
    branch=low-7 if stored else low
    rules={1:('1','1','any'),2:('1','2','any'),3:('1','other','1'),4:('1','other','other'),
           5:('other','1','any'),6:('other','other','1'),7:('other','other','other')}
    battery,lead,soc=rules[branch]
    from .app_catalog import PROFILES
    profile_id,choice=next((key,value) for key,value in PROFILES.items() if value['low']==branch)
    return {'profile':profile,'profile_hex':f'{profile:02x}',
        'nominal_voltage_candidate':{1:6,2:12,3:24}[profile>>4],
        'scene_candidate':'stored_energy' if stored else 'non_stored_energy',
        'profile_id':profile_id,'profile_label':choice['label'],
        'advertised_setting_only':True,'specific_non_storage_application_known':False,
        'numeric_battery_type_branch':battery,'numeric_lead_type_branch':lead,
        'numeric_soc_type_branch':soc,'curve_payload_branch':branch not in (1,2,5),
        'chemistry_verified':False,'curve_readback_available':False,
        'configuration_verified':False,'hardware_validated':False}


def thresholds(nominal_voltage,battery_type):
    if type(nominal_voltage) is not int or nominal_voltage not in (12,24):
        raise ValueError('Assessment supported only for 12V or 24V presentation')
    if type(battery_type) is not int or not 0<=battery_type<=255:
        raise ValueError('Explicit numeric APK battery type required')
    charge=(27,29.4,32) if battery_type==1 else (26,29.4,32)
    crank=(19.2,32) if battery_type==1 else (16,32)
    if nominal_voltage==12:
        charge=(13.5,14.7,16) if battery_type==1 else (13,14.7,16)
        crank=(9.6,16) if battery_type==1 else (8,16)
    return charge,crank


def _voltage(value):
    if type(value) not in (int,float) or not math.isfinite(value) or value<0:
        raise ValueError('Invalid voltage candidate')
    return value


def charge_gauge(x, limits):
    x=_voltage(x)
    a,b,c=limits
    raw=int(60*x/a if x<=a else 60+20*(x-a)/(b-a) if x<=b else 80+20*(x-b)/(c-b))
    return {'voltage_v':x,'thresholds_v':list(limits),'raw_progress_candidate':raw,
            'display_progress_candidate':min(100,max(0,raw))}


def crank_gauge(x, limits):
    x=_voltage(x)
    a,b=limits
    raw=int(60*x/a if x<=a else 60+20*(x-a)/(b-a))
    return {'voltage_v':x,'thresholds_v':list(limits),'raw_progress_candidate':raw,
            'display_progress_candidate':min(100,max(0,raw))}


def assessment(nominal_voltage,battery_type,*,crank=None,charging=None):
    charge_limits,crank_limits=thresholds(nominal_voltage,battery_type)
    result={'nominal_voltage':nominal_voltage,'numeric_battery_type':battery_type,
            'source':'apk_1.4.4_display_formula_candidate','hardware_validated':False,
            'battery_health_certified':False,'cranking':None,'charging':None,
            'charge_thresholds_v':list(charge_limits),'crank_thresholds_v':list(crank_limits)}
    if isinstance(crank,dict) and crank.get('no_data') is not True and 'voltage_v' in crank:
        result['cranking']={'voltage':crank_gauge(crank['voltage_v'],crank_limits),
            'duration_ms':crank.get('duration_ms'),'curve_voltage_v':crank.get('curve_voltage_v'),
            'status_raw':crank.get('status_raw'),'event_timestamp_candidate_utc':crank.get('event_timestamp_candidate_utc')}
    if isinstance(charging,dict) and all(k in charging for k in ('no_load_v','load_v','ripple_mv')):
        result['charging']={'no_load':charge_gauge(charging['no_load_v'],charge_limits),
            'load':charge_gauge(charging['load_v'],charge_limits),
            'ripple_mv':charging['ripple_mv'],'apk_ripple_gauge':ripple_progress(charging['ripple_mv']),
            'status_raw':charging.get('status_raw')}
    return result
