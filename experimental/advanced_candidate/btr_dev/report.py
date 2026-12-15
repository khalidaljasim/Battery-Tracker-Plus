"""Replay a capture and decode only fields supported by the static audit."""
from dataclasses import asdict
from datetime import datetime
from .capture import Capture, REQUESTS
from .history import decode_records, decode_crank_transfer, reconstruct_trips, END
from .protocol import charge_result, version_response
from .sync import ordinary_history_span, apk_request_reference


def replay(report: dict, *, history_payload: bytes | None = None,
           first_timestamp: datetime | None = None, newest_first: bool = True) -> dict:
    """Raw capture is authoritative; explicit extracted history is optional.

    No automatic assumption that marker occurrences are true record boundaries.
    The capture must have been independently inspected before supplying a payload.
    """
    kind = report['kind']
    if kind not in REQUESTS:
        raise ValueError('Unsupported capture kind')
    capture = Capture(kind, max_bytes=1048576, requested_records=report.get('requested_records'))
    frames = report['frames_hex']
    if sum(len(frame) for frame in frames) > 2097152:
        raise ValueError('Capture exceeds replay limit')
    offsets = report.get('frame_times_ms')
    if offsets is not None and (not isinstance(offsets, list) or len(offsets) != len(frames)
            or any(type(t) is not int or t < 0 for t in offsets)
            or any(a > b for a, b in zip(offsets, offsets[1:]))):
        raise ValueError('Invalid capture notification timing')
    for index, frame in enumerate(frames):
        capture.feed(bytes.fromhex(frame), offsets[index] if offsets is not None else 0)
    output = {'capture': capture.export(), 'source_outcome': report.get('outcome'),
              'hardware_validated': False, 'decoded': None}
    if offsets is None:
        output['capture']['frame_times_ms'] = None
    # Source acquisition outcome cannot be reconstructed from saved frames alone.
    output['reconstructed_outcome'] = capture.outcome
    for field in ('requested_records','advertised_count_candidate','rejected_notification_bytes',
                  'rejected_notification_prefix_hex','rejected_notification_offset_ms',
                  'transport_error','notification_cleanup_error','command_started_at',
                  'acquisition_ms','notification_cleanup_ms','request_hex','history_start_offset'):
        if field in report:
            output['capture'][field] = report[field]
    if report.get('outcome') is not None:
        output['capture']['outcome'] = report['outcome']
    if (output['capture']['outcome'] not in ('response_candidate','end_marker_candidate','no_data_candidate')
            or report.get('transport_error') or report.get('notification_cleanup_error')
            or report.get('invalid_frames')):
        return output
    payload = bytes(capture.payload)
    framing = 'caller_supplied'
    if kind == 'history' and history_payload is None:
        history_payload = ordinary_history_span(report)
        framing = 'ordinary_count_and_marker_candidate'
    if kind == 'cranking' and capture.outcome in ('no_data_candidate', 'end_marker_candidate'):
        output['decoded'] = decode_crank_transfer(payload)
    elif kind == 'charging_stage_3' and capture.outcome == 'response_candidate':
        output['decoded'] = charge_result(payload)
    elif kind == 'version' and capture.outcome == 'response_candidate':
        output['decoded'] = version_response(payload)
    elif kind == 'history' and history_payload is not None:
        if (capture.outcome != 'end_marker_candidate' or not payload.startswith(history_payload)
                or payload[len(history_payload):len(history_payload)+3] != END
                or any(payload[len(history_payload)+3:])):
            raise ValueError('Extracted history must match the complete captured body and terminal padding')
        records = decode_records(history_payload, newest_first=newest_first,
                                 first_timestamp=first_timestamp,
                                 gap_observed_at=datetime.fromisoformat(report['command_started_at']) if first_timestamp is not None and report.get('command_started_at') else None)
        output['decoded'] = {'records': [asdict(record) for record in records],
                             'trips': [asdict(trip) for trip in reconstruct_trips(records)],
                             'anchor_source': 'caller_supplied' if first_timestamp else 'unknown',
                             'framing_source': framing,
                             'measurement_order_verified': False,
                             'timestamps_hardware_validated': False}
        if (framing == 'ordinary_count_and_marker_candidate' and report.get('command_started_at')
                and not report.get('history_start_offset',0)):
            try:
                reference = apk_request_reference(datetime.fromisoformat(report['command_started_at']))
                output['decoded']['request_reference_candidate_utc'] = reference.isoformat()
                output['decoded']['request_reference_is_tracker_verified'] = False
            except (ValueError, TypeError, OverflowError):
                pass
    return output
