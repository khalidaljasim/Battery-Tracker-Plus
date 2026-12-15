"""Projection of candidate results; no guessing units or values."""
METRICS={
    'firmware_version_candidate':('version','version_candidate'),
    'cranking_voltage':('cranking','voltage_v'),
    'cranking_duration_raw':('cranking','duration_raw'),
    'cranking_duration_ms':('cranking','duration_ms'),
    'cranking_curve_min_voltage':('cranking','curve_min_v'),
    'cranking_curve_max_voltage':('cranking','curve_max_v'),
    'charging_no_load_voltage':('charging_stage_3','no_load_v'),
    'charging_load_voltage':('charging_stage_3','load_v'),
    'charging_ripple_raw':('charging_stage_3','ripple_raw'),
    'charging_ripple_mv':('charging_stage_3','ripple_mv'),
    'history_record_count':('history','records'),
    'history_trip_count':('history','trips'),
}

def metric(manager,key):
    kind,field=METRICS[key]
    record=manager.read(kind, candidate=True) if key == 'firmware_version_candidate' else manager.read(kind)
    if not record or record.get('session_error') or record.get('capture',{}).get('notification_cleanup_error') or record.get('capture',{}).get('transport_error') or record.get('capture',{}).get('invalid_frames'):
        return None
    capture=record.get('capture')
    if capture is not None and capture.get('outcome') not in ('response_candidate','end_marker_candidate','no_data_candidate'):
        return None
    decoded=(record.get('report') or {}).get('decoded')
    if not isinstance(decoded,dict) or field not in decoded:
        return None
    value=decoded[field]
    if key == 'firmware_version_candidate':
        if not capture or capture.get('outcome') != 'response_candidate':
            return None
        return value if isinstance(value,str) and value else None
    if key == 'history_trip_count' and decoded.get('anchor_source') == 'unknown':
        return None
    if key.endswith('_count'):
        return len(value) if isinstance(value,list) else None
    return value if type(value) in (int,float) else None
