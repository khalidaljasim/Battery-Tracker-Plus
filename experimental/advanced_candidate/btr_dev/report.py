"""Replay a capture and decode only fields supported by the static audit."""
from dataclasses import asdict
from datetime import datetime
from .capture import Capture, REQUESTS
from .history import decode_records, decode_crank_transfer, reconstruct_trips, END
from .protocol import charge_result


def replay(report: dict, *, history_payload: bytes | None = None,
           first_timestamp: datetime | None = None, newest_first: bool = True) -> dict:
    """Raw capture is authoritative; explicit extracted history is optional.

    No automatic assumption that marker occurrences are true record boundaries.
    The capture must have been independently inspected before supplying a payload.
    """
    kind = report['kind']
    if kind not in REQUESTS:
        raise ValueError('Unsupported capture kind')
    capture = Capture(kind, max_bytes=1048576)
    frames = report['frames_hex']
    if sum(len(frame) for frame in frames) > 2097152:
        raise ValueError('Capture exceeds replay limit')
    for frame in frames:
        capture.feed(bytes.fromhex(frame))
    output = {'capture': capture.export(), 'source_outcome': report.get('outcome'),
              'hardware_validated': False, 'decoded': None}
    payload = bytes(capture.payload)
    if kind == 'cranking' and capture.outcome in ('no_data_candidate', 'end_marker_candidate'):
        output['decoded'] = decode_crank_transfer(payload)
    elif kind == 'charging_stage_3' and capture.outcome == 'response_candidate':
        output['decoded'] = charge_result(payload)
    elif kind == 'version' and capture.outcome == 'response_candidate':
        output['decoded'] = {'version_response_raw_hex': payload.hex()}
    elif kind == 'history' and history_payload is not None:
        if history_payload not in payload:
            raise ValueError('Extracted history must occur in captured payload')
        records = decode_records(history_payload, newest_first=newest_first,
                                 first_timestamp=first_timestamp)
        output['decoded'] = {'records': [asdict(record) for record in records],
                             'trips': [asdict(trip) for trip in reconstruct_trips(records)],
                             'anchor_source': 'caller_supplied' if first_timestamp else 'unknown',
                             'timestamps_hardware_validated': False}
    return output
