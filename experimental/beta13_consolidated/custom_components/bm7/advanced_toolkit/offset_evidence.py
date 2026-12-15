"""Bounded offset evidence review and explicit candidate-only gap reconciliation.

No BLE I/O, no automatic import, no automatic clock or offset assumption.
A manually corroborated anchor and matching existing archive are required for
candidate recovery. A header-only capture, over-span body or ambiguous frame
is never eligible. The raw observation stays separate from normal captures.
"""
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from .history import decode_records
from .report import replay
from .sync import ordinary_history_span
from .protocol import MAX_HISTORY_RECORDS


def ordinary_offset_body(record):
    if not isinstance(record, dict) or record.get('session_error'):
        return None, {'reason': 'no_clean_offset_observation'}
    capture = record.get('capture') or {}
    if capture.get('raw_offset_probe') is not True:
        return None, {'reason': 'not_raw_offset_observation'}
    try:
        report = replay(capture)
    except (ValueError, TypeError, KeyError, OverflowError):
        return None, {'reason': 'invalid_offset_evidence'}
    evidence = report.get('offset_observation') or {}
    n = evidence.get('ordinary_record_count_candidate')
    if type(n) is not int or n < 1:
        return None, {**evidence, 'reason': 'complete_ordinary_body_not_established'}
    body = bytes.fromhex(report['capture']['candidate_payload_hex'])[:n*4]
    return body, {**evidence, 'reason': 'ordinary_body_candidate'}


def compare_recent(record, recent):
    """Enumerate possible relative placements, including reversed order.

    Identical samples may yield ambiguous alignments. A unique raw match is
    not proof of actual timestamp, offset, or endpoint semantics.
    """
    body, evidence = ordinary_offset_body(record)
    result = {'evidence': evidence, 'matches': [], 'unique_raw_alignment': False,
              'offset_semantics_verified': False, 'timestamps_hardware_validated': False}
    if body is None:
        return {**result, 'reason': evidence['reason']}
    if not recent or recent.get('session_error'):
        return {**result, 'reason': 'no_clean_recent_capture'}
    cap = recent.get('capture') or {}
    if cap.get('history_start_offset',0) or cap.get('raw_offset_probe'):
        return {**result, 'reason': 'recent_capture_must_be_zero_offset'}
    # Limit comparisons independently of ordinary capture acquisition limits.
    if type(cap.get('requested_records')) is not int or not 1 <= cap['requested_records'] <= 60:
        return {**result, 'reason': 'recent_capture_outside_comparison_bound'}
    try:
        reference = ordinary_history_span(cap)
    except (ValueError, TypeError, KeyError):
        reference = None
    if not reference:
        return {**result, 'reason': 'recent_ordinary_body_unavailable'}
    a = [reference[i:i+4] for i in range(0,len(reference),4)]
    b = [body[i:i+4] for i in range(0,len(body),4)]
    for reversed_order, seq in ((False,b),(True,list(reversed(b)))):
        for shift in range(-len(seq)+2,len(a)-1):
            pairs=[(a[j+shift],v) for j,v in enumerate(seq) if 0<=j+shift<len(a)]
            if len(pairs)<2 or any(x!=y for x,y in pairs):
                continue
            distinct=len({x for x,_ in pairs})
            result['matches'].append({'relative_start_index':shift,'offset_body_reversed':reversed_order,
                'overlap_count':len(pairs),'distinct_overlap_records':distinct,
                'informative_overlap':distinct>=2})
    informative=[m for m in result['matches'] if m['informative_overlap']]
    result['unique_raw_alignment']=len(result['matches'])==1 and len(informative)==1
    return {**result,'reason':'raw_alignment_candidate' if result['unique_raw_alignment'] else
            'ambiguous_or_uninformative_alignment' if result['matches'] else 'no_matching_overlap'}


def preview_recovery(existing, record, first_timestamp, *, newest_first, reference_source):
    """Preview ordinary offset samples using a separately corroborated anchor.

    At least two distinct matching existing archive rows and no conflicts are
    required. No marker, timestamp or device total is synthesized. The caller
    still owns the provenance and ordering assertion; this is NOT certification.
    """
    if type(newest_first) is not bool:
        raise ValueError('Explicit order required')
    if not isinstance(reference_source,str) or not reference_source.strip() or len(reference_source)>512:
        raise ValueError('Independent reference provenance required')
    if not isinstance(first_timestamp,datetime) or first_timestamp.utcoffset() is None:
        raise ValueError('Timezone-aware first physical record required')
    result={'records':dict(existing),'accepted':False,'inserted':0,'duplicates':0,
        'distinct_overlap_records':0,'conflicts':[],'automatic_import':False,
        'timestamps_hardware_validated':False,'offset_semantics_verified':False}
    body,evidence=ordinary_offset_body(record)
    result['evidence']=evidence
    if body is None:
        return {**result,'reason':evidence['reason']}
    if len(body)//4 > evidence['requested_record_count']:
        return {**result,'reason':'observed_body_exceeds_requested_span'}
    try:
        command=datetime.fromisoformat(record['capture']['command_started_at'])
        if command.utcoffset() is None:
            raise ValueError('Unknown command timestamp')
    except (ValueError,TypeError,KeyError):
        return {**result,'reason':'command_time_unavailable'}
    rows=decode_records(body,newest_first=newest_first,first_timestamp=first_timestamp)
    merged=dict(existing)
    overlaps=set()
    inserted=0
    for row in rows:
        if row.kind!='measurement' or row.timestamp is None or row.timestamp>command:
            return {**result,'reason':'invalid_or_future_measurement_anchor'}
        stamp=row.timestamp.astimezone(timezone.utc).isoformat()
        old=merged.get(stamp)
        if old is not None:
            if old.get('raw_hex')!=row.raw_hex:
                result['conflicts'].append({'timestamp':stamp,'existing_raw_hex':old.get('raw_hex'),'incoming_raw_hex':row.raw_hex})
            else:
                result['duplicates']+=1
                overlaps.add(row.raw_hex)
            continue
        item=asdict(row)
        item.update({'timestamp':stamp,'reference_source':reference_source.strip(),
            'timestamps_hardware_validated':False,'source':'manual_offset_candidate',
            'offset_capture_received_at':record.get('received_at')})
        merged[stamp]=item
        inserted+=1
    result['distinct_overlap_records']=len(overlaps)
    if result['conflicts']:
        return {**result,'reason':'candidate_conflict'}
    if len(overlaps)<2:
        return {**result,'reason':'insufficient_distinct_anchored_overlap'}
    if len(merged)>MAX_HISTORY_RECORDS:
        return {**result,'reason':'archive_capacity'}
    return {**result,'records':merged,'inserted':inserted,'accepted':True,'reason':'manual_candidate_only'}
