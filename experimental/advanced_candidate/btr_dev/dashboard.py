"""Read-only Lovelace diagnostic card generator, using real registry entries."""
import re
from .metrics import METRICS

# Only fields with implemented physical units or explicitly candidate counts.
FIELDS={
    'firmware_version_candidate':'Firmware (candidate)',
    'cranking_voltage':'Cranking voltage',
    'cranking_duration_ms':'Cranking duration',
    'cranking_curve_min_voltage':'Cranking curve minimum',
    'cranking_curve_max_voltage':'Cranking curve maximum',
    'charging_no_load_voltage':'Charging no-load voltage',
    'charging_load_voltage':'Charging load voltage',
    'charging_ripple_mv':'Charging ripple',
    'history_record_count':'Latest history record count',
    'history_trip_count':'Latest history trip count',
}

def diagnostic_card(entries,entry_id,address,title):
    """Use exact unique IDs created by AdvancedCandidateSensor, never guessed IDs.

    Disabled entities are reported separately. Never enable or edit entities,
    create actions, write dashboard storage, or touch other dashboard sections.
    """
    rows=[]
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
    card={'type':'entities','title':f'{title} — battery diagnostics (experimental)',
          'show_header_toggle':False,'entities':rows} if rows else None
    return {'card':card,'disabled_entities':disabled,'missing_metrics':missing,
            'ambiguous_metrics':ambiguous,'dashboard_modified':False,
            'entities_enabled':False,'hardware_validated':False}
