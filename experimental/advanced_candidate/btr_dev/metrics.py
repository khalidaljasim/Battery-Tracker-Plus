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

# These are local storage/acquisition diagnostics, never device totals.
ARCHIVE_METRICS={
    'history_archive_count':('history','archive_count'),
    'journey_archive_count':('history','journey_count'),
    'journey_discontinuity_count':('history','discontinuity_count'),
    'scheduled_attempt_count':('history','attempt_count'),
    'scheduled_attempts_dropped':('history','attempts_dropped'),
    'last_scheduled_outcome':('history','last_outcome'),
}
METRICS.update(ARCHIVE_METRICS)


def metric_attributes(manager,key):
    """Explicit provenance for local diagnostics; no BLE or archive writes."""
    if key not in ARCHIVE_METRICS:
        raise ValueError('Not a local archive metric')
    scheduled=key in ('scheduled_attempt_count','scheduled_attempts_dropped','last_scheduled_outcome')
    result={'source':'local_acquisition_ledger' if scheduled else 'local_candidate_archive',
            'coverage_guaranteed':False,'hardware_validated':False,
            'timestamps_hardware_validated':False}
    if scheduled:
        rows=manager.scheduled_attempts
        result.update({'save_error':manager._history_ledger_save_error,
            'retained_attempts':len(rows),'dropped_attempts':manager.scheduled_attempts_dropped,
            'last_window_end_utc':rows[-1].get('window_end_utc') if rows else None,
            'windows_are_record_coverage':False})
    elif key.startswith('journey_'):
        result['anchored_points']=len(manager.journey_points)
        result['unresolved_discontinuities']=len(manager.journey_barriers)
    return result


def metric(manager,key):
    if key=='history_archive_count':
        return len(manager.history_candidate)
    if key=='journey_archive_count':
        return len(manager.journey_candidate) if manager.journey_points or manager.journey_candidate else None
    if key=='journey_discontinuity_count':
        return len(manager.journey_barriers) if manager.journey_points or manager.journey_barriers else None
    if key=='scheduled_attempt_count':
        return len(manager.scheduled_attempts)
    if key=='scheduled_attempts_dropped':
        return manager.scheduled_attempts_dropped
    if key=='last_scheduled_outcome':
        return manager.scheduled_attempts[-1].get('outcome') if manager.scheduled_attempts else None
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
