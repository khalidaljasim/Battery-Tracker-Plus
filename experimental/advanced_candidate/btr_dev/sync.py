"""Offline history framing and conservative synchronization planning.

APK 1.4.4 Lbg;.i offsets 0012-0097: latest stored time, minute alignment,
120000 ms division, +10 overlap, 51840 ceiling. Lbg;.j is a ten-point test.
This planner does not reproduce the app's no-history branch or send commands.
"""
from datetime import datetime, timezone
from .protocol import MAX_HISTORY_RECORDS, history_request, history_measurement, decrypt_notification
from .history import HISTORY_HEADER, END

def plan_history(now: datetime, latest: datetime | None, *, cap: int = 10) -> dict:
    if type(cap) is not int or not 1 <= cap <= MAX_HISTORY_RECORDS:
        raise ValueError('Invalid planning cap')
    if now.utcoffset() is None or (latest is not None and latest.utcoffset() is None):
        raise ValueError('Timezone-aware timestamps required')
    if latest is not None and latest > now:
        raise ValueError('Latest history is in the future')
    minute = now.replace(second=0, microsecond=0)
    aligned = minute.replace(minute=minute.minute - minute.minute % 2)
    desired = MAX_HISTORY_RECORDS if latest is None else min(MAX_HISTORY_RECORDS,
        max(0, int((aligned - latest).total_seconds() / 120)) + 10)
    count = min(cap, desired)
    return {'aligned_reference_utc': aligned.astimezone(timezone.utc).isoformat(),
            'desired_count_candidate': desired, 'requested_count': count,
            'request_hex': history_request(count).hex(), 'limited_by_cap': count < desired,
            'timestamp_anchor_verified': False, 'automatic_execution': False}

def ordinary_history_span(report: dict) -> bytes | None:
    """Recognize demonstrated ordinary-record framing, not event/gap variants."""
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
