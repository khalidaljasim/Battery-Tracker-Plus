"""Projection of candidate results; no guessing units or values."""
METRICS={
    'cranking_voltage':('cranking','voltage_v'),
    'cranking_duration_raw':('cranking','duration_raw'),
    'charging_no_load_voltage':('charging_stage_3','no_load_v'),
    'charging_load_voltage':('charging_stage_3','load_v'),
    'charging_ripple_raw':('charging_stage_3','ripple_raw'),
    'history_record_count':('history','records'),
    'history_trip_count':('history','trips'),
}

def metric(manager,key):
    kind,field=METRICS[key]
    record=manager.read(kind)
    if not record or record.get('session_error') or record.get('capture',{}).get('notification_cleanup_error'):
        return None
    capture=record.get('capture')
    if capture is not None and capture.get('outcome') not in ('response_candidate','end_marker_candidate','no_data_candidate'):
        return None
    decoded=(record.get('report') or {}).get('decoded')
    if not isinstance(decoded,dict) or field not in decoded:
        return None
    value=decoded[field]
    if key.endswith('_count'):
        return len(value) if isinstance(value,list) else None
    return value if type(value) in (int,float) else None
