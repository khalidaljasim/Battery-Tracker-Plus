"""Read-only Lovelace diagnostic card generator, using real registry entries."""
import re
from .metrics import METRICS

# Only fields with implemented physical units or explicitly candidate counts.
FIELDS={
    'firmware_version_candidate':'Firmware (candidate)',
    'saved_app_profile_label':'Saved battery profile (local)',
    'saved_app_application_label':'Saved application type (local)',
    'observed_app_profile_label':'Last observed battery profile (candidate)',
    'saved_profile_comparison':'Saved/advertised profile comparison',
    'saved_app_device_name':'Local app display name',
    'observed_profile_hex':'Last observed profile (raw)',
    'observed_nominal_voltage_candidate':'Observed nominal voltage (candidate)',
    'offset_observation_outcome':'Last raw offset outcome',
    'offset_header_value':'Raw offset header value',
    'offset_ordinary_count_candidate':'Offset ordinary record count (candidate)',
    'cranking_voltage':'Cranking voltage',
    'cranking_duration_ms':'Cranking duration',
    'cranking_curve_min_voltage':'Cranking curve minimum',
    'cranking_curve_max_voltage':'Cranking curve maximum',
    'charging_no_load_voltage':'Charging no-load voltage',
    'charging_load_voltage':'Charging load voltage',
    'charging_ripple_mv':'Charging ripple',
    'history_record_count':'Latest history record count',
    'history_trip_count':'Latest anchored capture trip count',
    'history_archive_count':'Local candidate history records',
    'journey_archive_count':'Local candidate journeys',
    'journey_discontinuity_count':'Unresolved journey discontinuities',
    'scheduled_attempt_count':'Retained acquisition attempts',
    'scheduled_attempts_dropped':'Dropped acquisition evidence',
    'last_scheduled_outcome':'Last acquisition outcome',
}

SECTIONS={
    'Device (candidate)':('firmware_version_candidate','observed_profile_hex','observed_nominal_voltage_candidate'),
    'App configuration (local / candidate)':('saved_app_profile_label','saved_app_application_label','observed_app_profile_label','saved_profile_comparison','saved_app_device_name'),
    'Cranking (candidate)':('cranking_voltage','cranking_duration_ms','cranking_curve_min_voltage','cranking_curve_max_voltage'),
    'Charging (candidate)':('charging_no_load_voltage','charging_load_voltage','charging_ripple_mv'),
    'History and acquisition evidence':tuple(k for k in FIELDS if k.startswith(('history_','journey_','scheduled_','last_scheduled_','offset_'))),
}

def diagnostic_card(entries,entry_id,address,title):
    """Use exact unique IDs created by AdvancedCandidateSensor, never guessed IDs.

    Disabled entities are reported separately. Never enable or edit entities,
    create actions, write dashboard storage, or touch other dashboard sections.
    """
    rows=[]
    resolved={}
    missing=[]
    disabled=[]
    ambiguous=[]
    for key,label in FIELDS.items():
        if key not in METRICS:
            raise ValueError('Metric is not implemented: '+key)
        unique=f'bm7_experimental_{key}_{address}'
        found=[e for e in entries if getattr(e,'unique_id',None)==unique
            and getattr(e,'config_entry_id',None)==entry_id
            and getattr(e,'platform',None)=='bm7']
        if len(found)>1:
            ambiguous.append(key)
            continue
        if not found:
            missing.append(key)
            continue
        e=found[0]
        entity=getattr(e,'entity_id',None)
        if not isinstance(entity,str) or not re.fullmatch(r'sensor\.[a-z0-9_]+',entity):
            missing.append(key)
            continue
        row={'entity':entity,'name':label}
        if getattr(e,'disabled_by',None) is not None:
            disabled.append({'metric':key,**row})
            continue
        rows.append(row)
        resolved[key]=row
    card={'type':'entities','title':f'{title} — battery diagnostics (experimental)',
          'show_header_toggle':False,'entities':rows} if rows else None
    section_cards=[{'type':'entities','title':name,'show_header_toggle':False,
                    'entities':[resolved[k] for k in keys if k in resolved]}
                   for name,keys in SECTIONS.items() if any(k in resolved for k in keys)]
    return {'card':card,'section_cards':section_cards,'disabled_entities':disabled,'missing_metrics':missing,
            'ambiguous_metrics':ambiguous,'dashboard_modified':False,
            'entities_enabled':False,'hardware_validated':False}


# APK chart options (1/3/5 days and voltage/SOC/temperature) mapped to
# native HA recorder graphs. This is not a tracker-history archive export.
def app_history_cards(entries,entry_id,address,settings,title):
    from .app_records import device_settings
    prefs=device_settings(None,**settings)
    choices={'voltage':('voltage','Voltage (HA corrected)'),
             'soc':('percentage','Battery level (HA calculation setting)'),
             'temperature':('temperature','Temperature (HA corrected)')}
    cards=[]; missing=[]; disabled=[]; ambiguous=[]
    for key in prefs['chart_series']:
        suffix,label=choices[key]
        unique=f'bm7_{suffix}_{address}'
        found=[e for e in entries if getattr(e,'unique_id',None)==unique
               and getattr(e,'config_entry_id',None)==entry_id and getattr(e,'platform',None)=='bm7']
        if len(found)>1:
            ambiguous.append(key); continue
        if not found:
            missing.append(key); continue
        e=found[0]; entity=getattr(e,'entity_id',None)
        if not isinstance(entity,str) or not re.fullmatch(r'sensor\.[a-z0-9_]+',entity):
            missing.append(key); continue
        if getattr(e,'disabled_by',None) is not None:
            disabled.append({'series':key,'entity':entity}); continue
        cards.append({'type':'history-graph','title':f'{title} — {label}',
                      'hours_to_show':prefs['chart_days']*24,'entities':[{'entity':entity,'name':label}]})
    return {'cards':cards,'chart_days':prefs['chart_days'],'chart_series':prefs['chart_series'],
            'missing_series':missing,'disabled_entities':disabled,'ambiguous_series':ambiguous,
            'source':'HA_recorder_entity_history','tracker_archive_included':False,
            'recorder_coverage_verified':False,'dashboard_modified':False,'entities_enabled':False}
