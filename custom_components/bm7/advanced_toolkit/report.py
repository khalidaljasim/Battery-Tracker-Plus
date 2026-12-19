"""Replay a capture and decode only fields supported by the static audit."""

from dataclasses import asdict
from datetime import datetime

from .capture import (
    REQUESTS,
    Capture,
    capture_request,
    saved_frames,
    validate_raw_offset_probe,
)
from .history import END, decode_crank_transfer, decode_records, reconstruct_trips
from .protocol import charge_result, history_measurement, version_response
from .sync import apk_request_reference, ordinary_history_span


def replay(
    report: dict,
    *,
    history_payload: bytes | None = None,
    first_timestamp: datetime | None = None,
    newest_first: bool = True,
) -> dict:
    """Raw capture is authoritative; explicit extracted history is optional.

    No automatic assumption that marker occurrences are true record boundaries.
    The capture must have been independently inspected before supplying a payload.
    """
    kind = report["kind"]
    if kind not in REQUESTS:
        raise ValueError("Unsupported capture kind")
    raw_probe = report.get("raw_offset_probe", False)
    if type(raw_probe) is not bool:
        raise ValueError("Invalid raw offset observation flag")
    count = report.get("requested_records")
    start = report.get("history_start_offset", 0)
    budget = 1048576
    if raw_probe:
        validate_raw_offset_probe(kind, count, start, 45)
        if (
            report.get("request_hex")
            != capture_request(kind, count, history_start_offset=start).hex()
        ):
            raise ValueError("Raw offset request metadata mismatch")
        ceiling = 16 + ((12 * count + 15) // 16) * 16 + 176
        budget = report.get("max_retained_bytes")
        if type(budget) is not int or not 16 <= budget <= ceiling:
            raise ValueError("Invalid raw offset byte budget")
    capture = Capture(
        kind,
        max_bytes=budget,
        requested_records=count,
        raw_offset_probe=raw_probe,
        history_start_offset=start or 0,
    )
    frames, offsets = saved_frames(report)
    for index, frame in enumerate(frames):
        capture.feed(bytes.fromhex(frame), offsets[index] if offsets is not None else 0)
    output = {
        "capture": capture.export(),
        "source_outcome": report.get("outcome"),
        "hardware_validated": False,
        "decoded": None,
    }
    if offsets is None:
        output["capture"]["frame_times_ms"] = None
    # Source acquisition outcome cannot be reconstructed from saved frames alone.
    output["reconstructed_outcome"] = capture.outcome
    for field in (
        "requested_records",
        "advertised_count_candidate",
        "rejected_notification_bytes",
        "rejected_notification_prefix_hex",
        "rejected_notification_offset_ms",
        "transport_error",
        "notification_cleanup_error",
        "command_started_at",
        "acquisition_ms",
        "notification_cleanup_ms",
        "request_hex",
        "history_start_offset",
    ):
        if field in report:
            output["capture"][field] = report[field]
    if report.get("outcome") is not None:
        output["capture"]["outcome"] = report["outcome"]
    if raw_probe or (kind == "history" and start):
        # Diagnostic evidence only. Neither hypothesis establishes offset order,
        # timestamp anchoring or importable measurements.
        header = capture.advertised_count
        observed = None
        body = bytes(capture.payload)
        if (
            report.get("outcome") == "end_marker_candidate"
            and capture.outcome == "end_marker_candidate"
            and not report.get("transport_error")
            and not report.get("notification_cleanup_error")
            and not report.get("invalid_frames")
            and not capture.invalid_frames
            and header is not None
        ):
            candidates = []
            for n in range(1, start + count + 1):
                size = n * 4
                if body[size : size + 3] != END or any(body[size + 3 :]):
                    continue
                records = [body[i : i + 4] for i in range(0, size, 4)]
                if all(
                    any(r)
                    and not (history_measurement(r)["flags_raw"] & 7)
                    and history_measurement(r)["soc_percent"] <= 100
                    for r in records
                ):
                    candidates.append(n)
            if len(candidates) == 1:
                observed = candidates[0]
        output["offset_observation"] = {
            "requested_start_offset": start,
            "requested_record_count": count,
            "requested_end_offset": start + count,
            "header_value": header,
            "ordinary_record_count_candidate": observed,
            "matches_requested_span": None if observed is None else observed == count,
            "matches_header_value": None if observed is None else observed == header,
            "offset_semantics_verified": False,
            "timestamps_hardware_validated": False,
            "archive_import_allowed": False,
        }
        if not raw_probe and observed is not None and observed == header:
            # Legacy offset clients expect a decoded mapping. Expose only the
            # checked framing metadata. These words have no clock attribution.
            output["decoded"] = {
                "offset_observation": dict(output["offset_observation"]),
                "anchor_source": "unknown",
                "timestamps_hardware_validated": False,
            }
        return output
    if (
        output["capture"]["outcome"]
        not in ("response_candidate", "end_marker_candidate", "no_data_candidate")
        or report.get("transport_error")
        or report.get("notification_cleanup_error")
        or report.get("invalid_frames")
    ):
        return output
    payload = bytes(capture.payload)
    framing = "caller_supplied"
    if kind == "history" and history_payload is None:
        history_payload = ordinary_history_span(report)
        framing = "ordinary_count_and_marker_candidate"
    if kind == "cranking" and capture.outcome in (
        "no_data_candidate",
        "end_marker_candidate",
    ):
        output["decoded"] = decode_crank_transfer(payload)
    elif kind == "charging_stage_3" and capture.outcome == "response_candidate":
        output["decoded"] = charge_result(payload)
    elif kind == "version" and capture.outcome == "response_candidate":
        output["decoded"] = version_response(payload)
    elif kind == "history" and history_payload is not None:
        if (
            capture.outcome != "end_marker_candidate"
            or not payload.startswith(history_payload)
            or payload[len(history_payload) : len(history_payload) + 3] != END
            or any(payload[len(history_payload) + 3 :])
        ):
            raise ValueError(
                "Extracted history must match the complete captured body and terminal padding"
            )
        records = decode_records(
            history_payload,
            newest_first=newest_first,
            first_timestamp=first_timestamp,
            gap_observed_at=datetime.fromisoformat(report["command_started_at"])
            if first_timestamp is not None and report.get("command_started_at")
            else None,
        )
        output["decoded"] = {
            "records": [asdict(record) for record in records],
            "trips": [asdict(trip) for trip in reconstruct_trips(records)],
            "anchor_source": "caller_supplied" if first_timestamp else "unknown",
            "framing_source": framing,
            "measurement_order_verified": False,
            "timestamps_hardware_validated": False,
        }
        if (
            framing == "ordinary_count_and_marker_candidate"
            and report.get("command_started_at")
            and not report.get("history_start_offset", 0)
        ):
            try:
                reference = apk_request_reference(
                    datetime.fromisoformat(report["command_started_at"])
                )
                output["decoded"]["request_reference_candidate_utc"] = (
                    reference.isoformat()
                )
                output["decoded"]["request_reference_is_tracker_verified"] = False
            except (ValueError, TypeError, OverflowError):
                pass
    return output
