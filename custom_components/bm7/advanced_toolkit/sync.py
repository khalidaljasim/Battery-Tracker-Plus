"""Offline history framing and conservative synchronization planning.

APK 1.4.4 Lbg;.i offsets 0012-0097: latest stored time, minute alignment,
120000 ms division, +10 overlap, 51840 ceiling. Lbg;.j is a ten-point test.
The no-history branch requests 51840 before our independent safety cap.
No commands are sent.
"""

from datetime import UTC, datetime, timedelta

from .history import END, HISTORY_HEADER
from .protocol import (
    MAX_HISTORY_RECORDS,
    decrypt_notification,
    history_measurement,
    history_request,
    telemetry,
)


def plan_history(now: datetime, latest: datetime | None, *, cap: int = 10) -> dict:
    if type(cap) is not int or not 1 <= cap <= MAX_HISTORY_RECORDS:
        raise ValueError("Invalid planning cap")
    if now.utcoffset() is None or (latest is not None and latest.utcoffset() is None):
        raise ValueError("Timezone-aware timestamps required")
    if latest is not None and latest > now:
        raise ValueError("Latest history is in the future")
    aligned = apk_request_reference(now)
    desired = (
        MAX_HISTORY_RECORDS
        if latest is None
        else min(
            MAX_HISTORY_RECORDS,
            max(0, int((aligned - latest).total_seconds() / 120)) + 10,
        )
    )
    count = min(cap, desired)
    return {
        "aligned_reference_utc": aligned.astimezone(UTC).isoformat(),
        "desired_count_candidate": desired,
        "requested_count": count,
        "request_hex": history_request(count).hex(),
        "limited_by_cap": count < desired,
        "timestamp_anchor_verified": False,
        "automatic_execution": False,
    }


def _counted_span(report: dict) -> bytes | None:
    """Validate the transfer boundary separately from individual word roles."""
    if report.get("raw_offset_probe") or report.get("history_start_offset", 0) != 0:
        return None
    count = report.get("requested_records")
    if type(count) is not int or not 1 <= count <= MAX_HISTORY_RECORDS:
        return None
    if (
        report.get("outcome") != "end_marker_candidate"
        or report.get("invalid_frames")
        or report.get("transport_error")
        or report.get("notification_cleanup_error")
    ):
        return None
    frames = [decrypt_notification(bytes.fromhex(f)) for f in report["frames_hex"]]
    header = next(
        (i for i, f in enumerate(frames) if f.startswith(HISTORY_HEADER)), None
    )
    if header is None or len(frames[header]) != 16:
        return None
    advertised = int.from_bytes(frames[header][3:5], "big")
    if not 1 <= advertised <= count:
        return None
    body = bytearray()
    for index, frame in enumerate(frames[header + 1 :], start=header + 1):
        # A control notification can also look like a valid high-voltage
        # sample followed by a marker. Keep the evidence out of the calendar.
        if frame.startswith(bytes.fromhex("d155")):
            return None
        body.extend(frame)
        size = advertised * 4
        if len(body) < size + 3:
            continue
        if bytes(body[size : size + 3]) != END or any(body[size + 3 :]):
            return None
        # Some retained transfers end with a separate live notification.
        # Validate its shape only. Never publish it or consume it as history.
        if index != len(frames) - 1:
            if index != len(frames) - 2:
                return None
            try:
                telemetry(frames[-1])
            except ValueError:
                return None
        return bytes(body[:size])
    return None


def ordinary_history_span(report: dict) -> bytes | None:
    """Recognize only ordinary records for the existing replay and import paths."""
    raw = _counted_span(report)
    if raw is None:
        return None
    for i in range(0, len(raw), 4):
        record = raw[i : i + 4]
        if not any(record):
            return None
        data = history_measurement(record)
        if data["flags_raw"] & 7 or data["soc_percent"] > 100:
            return None
    return raw


def mixed_sample_slots(report):
    """Return (slot, ordinary row) pairs and a held event count for manual review.

    A candidate must match the count as four-byte words exactly. Never try
    alternate counts, resynchronize after an unknown word or cross a gap.
    """
    from .capture import saved_frames
    from .history import CRANK_CURVE_START, EMPTY, decode_records

    if report.get("kind") != "history" or report.get("rejected_notification_bytes"):
        raise ValueError("Incomplete history")
    # Legacy pending items omit decode_error. Recheck the replay limits and
    # timing, then decrypt once. The terminal marker must be unique.
    frames = report.get("frames_hex")
    if (
        not isinstance(frames, list)
        or len(frames) > 16384
        or not all(isinstance(f, str) for f in frames)
    ):
        raise ValueError("Invalid history frames")
    saved_frames(report)
    raw = _counted_span(report)
    if (
        not raw
        or END in raw
        or EMPTY in raw
        or CRANK_CURVE_START in raw
        or any(raw.startswith(b"\xd1\x55", i) for i in range(0, len(raw), 4))
    ):
        raise ValueError("Ambiguous history framing")
    if report.get("advertised_count_candidate", len(raw) // 4) != len(raw) // 4 or (
        "request_hex" in report
        and report["request_hex"] != history_request(report["requested_records"]).hex()
    ):
        raise ValueError("History metadata mismatch")
    samples = []
    slot = events = 0
    for row in decode_records(raw, newest_first=True):
        if row.kind not in (
            "measurement",
            "engine_start",
            "engine_stop",
        ):
            raise ValueError("Unsupported history marker")
        # 1c4378:0168 skips a stop extension. 0206–021b advances the
        # clock only for >=3 V measurements, including the event samples.
        event = row.kind != "measurement"
        events += int(event)
        if row.voltage_v >= 3:
            if not event:
                samples.append((slot, row))
            slot += 1
    if not events or not samples:
        raise ValueError("No recoverable mixed samples")
    return samples, events


def apk_request_reference(now: datetime) -> datetime:
    """Lbg;.i 0038-0062: truncate epoch milliseconds to minute,
    then subtract one minute when the local formatted minute is even.
    This is a request-time reference, not proof of tracker clock alignment.
    """
    if now.utcoffset() is None:
        raise ValueError("Timezone-aware reference required")
    epoch_minute = int(now.timestamp() // 60) * 60
    truncated = datetime.fromtimestamp(epoch_minute, now.tzinfo)
    return datetime.fromtimestamp(epoch_minute - 60 * (1 - truncated.minute % 2), UTC)


def ordinary_timestamp_candidate(report: dict, request_reference: datetime) -> tuple:
    """Lbg;.d 011f-0124 subtracts index * 120000 from Lbg;.g.
    Lo7.run 02c1-02c3 passes that stored reference to the parser.
    Only apply to ordinary count-checked frames, never gap/event records.
    Caller must establish that reference belongs to this request.
    """
    from .history import decode_records

    if request_reference.utcoffset() is None:
        raise ValueError("Timezone-aware reference required")
    raw = ordinary_history_span(report)
    if raw is None:
        raise ValueError("Ordinary history framing not established")
    anchor = request_reference.astimezone(UTC)
    from dataclasses import replace

    # Lbg.d 0206 skips sub-3 V rows before the counter increment at 021b.
    # Preserve physical indices and the unfiltered raw capture.
    accepted = []
    for row in decode_records(raw, newest_first=True):
        if row.kind != "measurement" or row.voltage_v is None:
            raise ValueError("Unexpected non-measurement in ordinary history")
        if row.voltage_v >= 3.0:
            accepted.append(
                replace(row, timestamp=anchor - timedelta(minutes=2 * len(accepted)))
            )
    return tuple(accepted)


def preview_backfill(now, timestamps, *, cap=10):
    """Read-only candidate ranges, newest first, from a nominal request grid.

    Lbg.i gives the two-minute cadence; Lbg.h supplies the range encoder.
    Neither establishes offset retrieval on hardware. The schedule ledger
    is deliberately not a source of missing measurement timestamps.
    Ranges refer only to this aligned reference, not a later execution.
    """
    from .protocol import history_range_request

    if type(cap) is not int or not 1 <= cap <= 10:
        raise ValueError("Backfill preview cap must be 1 to 10")
    reference = apk_request_reference(now)
    result = {
        "reference_utc": reference.isoformat(),
        "ranges": [],
        "missing_slots_candidate": None,
        "outside_nominal_retention_slots": None,
        "unplanned_within_retention_slots": None,
        "truncated": False,
        "timestamp_anchor_verified": False,
        "timestamps_hardware_validated": False,
        "offset_hardware_validated": False,
        "automatic_execution": False,
        "automatic_import": False,
        "reference_must_be_recalculated_before_execution": True,
    }
    if not timestamps:
        return {**result, "reason": "no_archive_anchor"}
    offsets = set()
    for stamp in timestamps:
        if not isinstance(stamp, datetime) or stamp.utcoffset() is None:
            raise ValueError("Timezone-aware archive timestamps required")
        seconds = (reference - stamp.astimezone(UTC)).total_seconds()
        if seconds < 0 or seconds % 120:
            return {**result, "reason": "off_grid_archive"}
        offsets.add(int(seconds // 120))
    oldest = max(offsets)
    missing = oldest + 1 - len(offsets)
    horizon = min(oldest + 1, MAX_HISTORY_RECORDS)
    in_range = horizon - sum(offset < horizon for offset in offsets)
    ranges = []
    planned = 0
    cursor = 0
    while cursor < horizon and len(ranges) < 100:
        if cursor in offsets:
            cursor += 1
            continue
        start = cursor
        while cursor < horizon and cursor not in offsets and cursor - start < cap:
            cursor += 1
        ranges.append(
            {
                "start_offset": start,
                "end_offset": cursor,
                "record_count": cursor - start,
                "newest_slot_utc": (
                    reference - timedelta(minutes=2 * start)
                ).isoformat(),
                "oldest_slot_utc": (
                    reference - timedelta(minutes=2 * (cursor - 1))
                ).isoformat(),
                "request_hex": history_range_request(start, cursor).hex(),
                "requires_nonzero_offset_validation": start > 0,
            }
        )
        planned += cursor - start
    return {
        **result,
        "reason": "candidate_only" if missing else "no_missing_nominal_slots",
        "ranges": ranges,
        "missing_slots_candidate": missing,
        "outside_nominal_retention_slots": missing - in_range,
        "unplanned_within_retention_slots": in_range - planned,
        "truncated": planned < in_range,
    }


def recent_recovery_plan(now, timestamps, *, cap=10):
    """Plan bounded zero-offset recovery of reachable interior gaps.

    Use only existing candidate timestamps; do not assert tracker clock or
    physical ordering. No new nonzero requests. The ordinary overlap planner
    remains the floor. Expand only when a known older candidate within the
    same cap bounds a missing interior slot. No unlimited catch-up bursts.
    """
    if type(cap) is not int or not 1 <= cap <= 60:
        raise ValueError("Recent recovery cap must be 1 to 60")
    timestamps = tuple(timestamps)
    if any(not isinstance(t, datetime) or t.utcoffset() is None for t in timestamps):
        raise ValueError("Timezone-aware archive timestamps required")
    reference = apk_request_reference(now)
    baseline = plan_history(now, max(timestamps, default=None), cap=cap)
    count = baseline["requested_count"]
    result = {
        **baseline,
        "reachable_missing_slots_candidate": None,
        "recent_recovery_extended": False,
        "nonzero_offset_required": False,
        "candidate_clock_verified": False,
        "automatic_execution": False,
    }
    if not timestamps:
        return {**result, "recovery_reason": "no_archive_anchor"}
    offsets = set()
    for stamp in timestamps:
        seconds = (reference - stamp.astimezone(UTC)).total_seconds()
        if seconds < 0 or seconds % 120:
            return {**result, "recovery_reason": "off_grid_archive"}
        offsets.add(int(seconds // 120))
    within = sorted(n for n in offsets if n < cap)
    if not within:
        return {
            **result,
            "recovery_reason": "no_overlap_within_cap",
            "nonzero_offset_required": True,
        }
    oldest = within[-1]
    missing = oldest + 1 - len(within)
    if missing:
        count = max(count, oldest + 1)
    return {
        **result,
        "requested_count": count,
        "request_hex": history_request(count).hex(),
        "reachable_missing_slots_candidate": missing,
        "recent_recovery_extended": count > baseline["requested_count"],
        "nonzero_offset_required": max(offsets) >= cap
        and any(
            b - a > 1 and b >= cap for a, b in zip(sorted(offsets), sorted(offsets)[1:])
        ),
        "recovery_reason": "bounded_recent_candidate"
        if missing
        else "no_reachable_missing_slots",
    }


def after_preflight(count, now, latest=None, *, busy=False, chart=False,
                    suppress=False, trip=False, cap=MAX_HISTORY_RECORDS):
    """Android mode 1, after a clean ten-point preflight (EVENT_ROUTES.md).

    Caller owns the entry lock. A chart request sets suppression only via
    the second transfer. An empty preflight consults the previous flags.
    HA has no concurrent Android chart or trip requests in rolling mode.
    """
    if type(count) is not int or not 0 <= count <= 10:
        raise ValueError("Invalid preflight count")
    if count and busy:
        return None, "busy"
    plan = None
    if count:
        plan = plan_history(now, latest, cap=cap)
        suppress = chart
    return plan, "skip" if suppress else "trip" if trip else "crank"
