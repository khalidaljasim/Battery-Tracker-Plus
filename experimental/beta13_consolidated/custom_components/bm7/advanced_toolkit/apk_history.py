"""APK 1.4.4 range and receive-path model, read-only and never auto-imported.

Lbg.h: minute-floor/even-minute correction, day*720, two three-byte fields.
Lo7.run 0552–055e, 0273–02c3: header quantity is a progress denominator;
END completes the receive path independently of that quantity.
App-reference timestamps remain candidates; no claim of tracker-clock parity.
"""
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from .sync import apk_request_reference
from .protocol import history_range_request, MAX_HISTORY_RECORDS
from .history import END, EMPTY, decode_records, reconstruct_trips
from .report import replay


def day_range_plan(now, target, days, *, app_timezone):
    """Replicate Lbg.h's day-range calculation; return a plan, never send.

    The APK falls back to a whole day span for an empty future range;
    HA rejects that anomalous branch. The app's day-span is not our
    diagnostic capture limit. No unbounded request is executed here.
    """
    if type(days) is not int or not 1 <= days <= MAX_HISTORY_RECORDS//720:
        raise ValueError('Days must be 1–72')
    if not isinstance(now,datetime) or not isinstance(target,datetime) or now.utcoffset() is None or target.utcoffset() is None:
        raise ValueError('Timezone-aware now and target required')
    zone=ZoneInfo(app_timezone)
    current=apk_request_reference(now.astimezone(zone))
    chosen=apk_request_reference(target.astimezone(zone))
    delta=int((current-chosen).total_seconds()/120)
    span=days*720
    start=max(0,delta)
    end=delta+span
    reference=chosen if delta>=0 else current
    result={'aligned_now_utc':current.isoformat(),'aligned_target_utc':chosen.isoformat(),
        'app_timezone':app_timezone,'delta_slots':delta,'days':days,'requested_span_slots':span,
        'parser_reference_candidate_utc':reference.isoformat(),
        'start_offset':start,'end_offset_exclusive_candidate':end,
        'wire_request_hex':None,'automatic_execution':False,'automatic_import':False,
        'timestamps_hardware_validated':False,'offset_semantics_verified':False,
        'requires_explicit_bounded_diagnostic':True}
    if end<=start:
        return {**result,'reason':'empty_range_apk_fallback_not_executed'}
    if end>0xffffff or end-start>MAX_HISTORY_RECORDS:
        return {**result,'reason':'range_outside_wire_or_local_limits'}
    return {**result,'record_span_candidate':end-start,
        'wire_request_hex':history_range_request(start,end).hex(),
        'reason':'apk_range_candidate_only',
        'within_nominal_retention':end<=MAX_HISTORY_RECORDS,
        'within_raw_probe_bounds':1<=start<=10 and end-start<=10}


def offset_app_preview(record, *, app_timezone):
    """Reconstruct the app's receive/reference behavior without writing rows.

    Complete marker-delimited body is required; permit either observed
    count hypothesis in preview, including a body larger than requested
    span but no larger than the bounded endpoint. Mixed event/gap words
    use the existing APK-derived record decoder. No archive promotion.
    """
    zone=ZoneInfo(app_timezone)
    result={'source':'apk_1.4.4_range_and_receive_candidate',
        'app_timezone':app_timezone,'hardware_validated':False,
        'offset_semantics_verified':False,'timestamps_hardware_validated':False,
        'archive_import_allowed':False,'automatic_execution':False,
        'records':[],'trips':[]}
    if not isinstance(record,dict) or record.get('session_error'):
        return {**result,'reason':'no_clean_offset_observation'}
    cap=record.get('capture') or {}
    if cap.get('raw_offset_probe') is not True:
        return {**result,'reason':'raw_offset_observation_required'}
    try:
        r=replay(cap)
        evidence=r.get('offset_observation') or {}
        header=evidence['header_value']
        start=evidence['requested_start_offset']
        count=evidence['requested_record_count']
        body=bytes.fromhex(r['capture']['candidate_payload_hex'])
        command=datetime.fromisoformat(cap['command_started_at'])
        if command.utcoffset() is None:
            raise ValueError('Unknown command timezone')
    except (ValueError,TypeError,KeyError,OverflowError):
        return {**result,'reason':'invalid_saved_evidence'}
    reference=apk_request_reference(command.astimezone(zone))-timedelta(minutes=2*start)
    result.update({'evidence':evidence,'header_quantity_candidate':header,
        'app_progress_candidate':min(99,len(body)*100//(4*header)) if header else None,
        'parser_reference_candidate_utc':reference.isoformat(),
        'reference_source':'app_aligned_command_time_minus_start_offset',
        'app_uses_header_for_progress_not_completion_count':True})
    if (cap.get('outcome')!='end_marker_candidate' or r.get('reconstructed_outcome')!='end_marker_candidate'
            or cap.get('transport_error') or cap.get('notification_cleanup_error') or cap.get('invalid_frames')
            or r['capture'].get('invalid_frames') or not header):
        return {**result,'reason':'complete_clean_transfer_not_established'}
    # The APK searches the first END substring. Require an aligned marker
    # and zero padding before interpreting any saved body in HA.
    marker=body.find(END)
    if marker<=0 or marker%4 or any(body[marker+3:]) or EMPTY in body[:marker]:
        return {**result,'reason':'ambiguous_marker_or_empty_span'}
    try:
        rows=decode_records(body[:marker],newest_first=True,
            first_timestamp=reference.astimezone(zone),gap_observed_at=command)
    except (ValueError,TypeError,OverflowError):
        return {**result,'reason':'unsupported_or_inconsistent_record_body'}
    if not rows or len(rows)>start+count or any(x.timestamp is None or x.kind in ('zero_marker','control_marker','unknown_flag') for x in rows):
        return {**result,'reason':'unresolved_or_over_endpoint_body'}
    def serialize(row):
        return {k:v.isoformat() if isinstance(v,datetime) else v for k,v in asdict(row).items()}
    return {**result,'reason':'app_parser_preview_only',
        'observed_logical_record_count_candidate':len(rows),
        'matches_requested_span':len(rows)==count,'matches_header_quantity':len(rows)==header,
        'records':[serialize(x) for x in rows],
        'trips':[serialize(x) for x in reconstruct_trips(rows)]}
