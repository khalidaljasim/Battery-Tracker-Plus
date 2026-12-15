"""Offline history framing and conservative synchronization planning.

APK 1.4.4 Lbg;.i offsets 0012-0097: latest stored time, minute alignment,
120000 ms division, +10 overlap, 51840 ceiling. Lbg;.j is a ten-point test.
The no-history branch requests 51840 before our independent safety cap.
No commands are sent.
"""
from datetime import datetime, timezone, timedelta
from .protocol import MAX_HISTORY_RECORDS, history_request, history_measurement, decrypt_notification
from .history import HISTORY_HEADER, END

def plan_history(now: datetime, latest: datetime | None, *, cap: int = 10) -> dict:
    if type(cap) is not int or not 1 <= cap <= MAX_HISTORY_RECORDS:
        raise ValueError('Invalid planning cap')
    if now.utcoffset() is None or (latest is not None and latest.utcoffset() is None):
        raise ValueError('Timezone-aware timestamps required')
    if latest is not None and latest > now:
        raise ValueError('Latest history is in the future')
    aligned = apk_request_reference(now)
    desired = MAX_HISTORY_RECORDS if latest is None else min(MAX_HISTORY_RECORDS,
        max(0, int((aligned - latest).total_seconds() / 120)) + 10)
    count = min(cap, desired)
    return {'aligned_reference_utc': aligned.astimezone(timezone.utc).isoformat(),
            'desired_count_candidate': desired, 'requested_count': count,
            'request_hex': history_request(count).hex(), 'limited_by_cap': count < desired,
            'timestamp_anchor_verified': False, 'automatic_execution': False}

def ordinary_history_span(report: dict) -> bytes | None:
    """Recognize demonstrated ordinary-record framing, not event/gap variants."""
    if report.get('raw_offset_probe'):
        return None
    count = report.get('requested_records')
    if type(count) is not int or not 1 <= count <= MAX_HISTORY_RECORDS:
        return None
    if (report.get('outcome') != 'end_marker_candidate' or report.get('invalid_frames')
            or report.get('transport_error') or report.get('notification_cleanup_error')):
        return None
    frames = [decrypt_notification(bytes.fromhex(f)) for f in report['frames_hex']]
    header = next((i for i,f in enumerate(frames) if f.startswith(HISTORY_HEADER)), None)
    if header is None or len(frames[header]) != 16:
        return None
    advertised = int.from_bytes(frames[header][3:5], 'big')
    if not 1 <= advertised <= count:
        return None
    body = bytearray()
    for frame in frames[header+1:]:
        body.extend(frame)
        size = advertised * 4
        if len(body) < size + 3:
            continue
        if bytes(body[size:size+3]) != END or any(body[size+3:]):
            return None
        raw = bytes(body[:size])
        for i in range(0, len(raw), 4):
            record = raw[i:i+4]
            if not any(record):
                return None
            data = history_measurement(record)
            if data['flags_raw'] & 7 or data['soc_percent'] > 100:
                return None
        return raw
    return None


def apk_request_reference(now: datetime) -> datetime:
    """Lbg;.i 0038-0062: truncate epoch milliseconds to minute,
    then subtract one minute when the local formatted minute is even.
    This is a request-time reference, not proof of tracker clock alignment.
    """
    if now.utcoffset() is None:
        raise ValueError('Timezone-aware reference required')
    epoch_minute = int(now.timestamp() // 60) * 60
    truncated = datetime.fromtimestamp(epoch_minute, now.tzinfo)
    return datetime.fromtimestamp(epoch_minute - 60 * (1 - truncated.minute % 2), timezone.utc)

def ordinary_timestamp_candidate(report: dict, request_reference: datetime) -> tuple:
    """Lbg;.d 011f-0124 subtracts index * 120000 from Lbg;.g.
    Lo7.run 02c1-02c3 passes that stored reference to the parser.
    Only apply to ordinary count-checked frames, never gap/event records.
    Caller must establish that reference belongs to this request.
    """
    from .history import decode_records
    if request_reference.utcoffset() is None:
        raise ValueError('Timezone-aware reference required')
    raw = ordinary_history_span(report)
    if raw is None:
        raise ValueError('Ordinary history framing not established')
    anchor = request_reference.astimezone(timezone.utc)
    return decode_records(raw, newest_first=True, first_timestamp=anchor)


def preview_backfill(now, timestamps, *, cap=10):
    """Read-only candidate ranges, newest first, from a nominal request grid.

    Lbg.i gives the two-minute cadence; Lbg.h supplies the range encoder.
    Neither establishes offset retrieval on hardware. The schedule ledger
    is deliberately not a source of missing measurement timestamps.
    Ranges refer only to this aligned reference, not a later execution.
    """
    from .protocol import history_range_request
    if type(cap) is not int or not 1 <= cap <= 10:
        raise ValueError('Backfill preview cap must be 1 to 10')
    reference=apk_request_reference(now)
    result={'reference_utc':reference.isoformat(),'ranges':[],
            'missing_slots_candidate':None,'outside_nominal_retention_slots':None,
            'unplanned_within_retention_slots':None,'truncated':False,
            'timestamp_anchor_verified':False,'timestamps_hardware_validated':False,
            'offset_hardware_validated':False,'automatic_execution':False,
            'automatic_import':False,'reference_must_be_recalculated_before_execution':True}
    if not timestamps:
        return {**result,'reason':'no_archive_anchor'}
    offsets=set()
    for stamp in timestamps:
        if not isinstance(stamp,datetime) or stamp.utcoffset() is None:
            raise ValueError('Timezone-aware archive timestamps required')
        seconds=(reference-stamp.astimezone(timezone.utc)).total_seconds()
        if seconds<0 or seconds%120:
            return {**result,'reason':'off_grid_archive'}
        offsets.add(int(seconds//120))
    oldest=max(offsets)
    missing=oldest+1-len(offsets)
    horizon=min(oldest+1,MAX_HISTORY_RECORDS)
    in_range=horizon-sum(offset<horizon for offset in offsets)
    ranges=[]
    planned=0
    cursor=0
    while cursor<horizon and len(ranges)<100:
        if cursor in offsets:
            cursor+=1
            continue
        start=cursor
        while cursor<horizon and cursor not in offsets and cursor-start<cap:
            cursor+=1
        ranges.append({'start_offset':start,'end_offset':cursor,
            'record_count':cursor-start,
            'newest_slot_utc':(reference-timedelta(minutes=2*start)).isoformat(),
            'oldest_slot_utc':(reference-timedelta(minutes=2*(cursor-1))).isoformat(),
            'request_hex':history_range_request(start,cursor).hex(),
            'requires_nonzero_offset_validation':start>0})
        planned+=cursor-start
    return {**result,'reason':'candidate_only' if missing else 'no_missing_nominal_slots',
            'ranges':ranges,'missing_slots_candidate':missing,
            'outside_nominal_retention_slots':missing-in_range,
            'unplanned_within_retention_slots':in_range-planned,
            'truncated':planned<in_range}
