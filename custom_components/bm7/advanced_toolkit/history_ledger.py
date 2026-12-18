"""Acquisition evidence, separate from candidate two-minute record coverage.

APK Lbg.i and Lbg.d establish the nominal cadence, not that a scheduled
window contains device records. Windows describe scheduler opportunities.
"""

from datetime import datetime, timedelta, timezone

LIMIT = 256


def utc(value):
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Timezone-aware timestamp required")
    return value.astimezone(timezone.utc)


def attempt(start, end, outcome, requested_count=None):
    start, end = utc(start), utc(end)
    if not isinstance(outcome, str) or not outcome or len(outcome) > 80:
        raise ValueError("Invalid acquisition outcome")
    if requested_count is not None and (
        type(requested_count) is not int or not 1 <= requested_count <= 51840
    ):
        raise ValueError("Invalid request count")
    return {
        "window_start_utc": start.isoformat(),
        "window_end_utc": end.isoformat(),
        "window_clock_valid": end >= start,
        "outcome": outcome,
        "requested_count": requested_count,
        "coverage_verified": False,
    }


def append_attempt(rows, dropped, row):
    result = [*rows, row]
    excess = max(0, len(result) - LIMIT)
    return result[excess:], dropped + excess


def restore(raw, dropped):
    dropped = dropped if type(dropped) is int and dropped >= 0 else 0
    if not isinstance(raw, list):
        return [], dropped
    valid = []
    for row in raw:
        try:
            if not isinstance(row, dict):
                continue
            valid.append(
                attempt(
                    datetime.fromisoformat(row["window_start_utc"]),
                    datetime.fromisoformat(row["window_end_utc"]),
                    row["outcome"],
                    row.get("requested_count"),
                )
            )
        except (ValueError, TypeError, KeyError, OverflowError):
            continue
    excess = max(0, len(valid) - LIMIT)
    return valid[excess:], dropped + excess + len(raw) - len(valid)


def trailing_uncovered(stamps, through):
    if through is None:
        return None
    end = utc(through)
    if not stamps:
        return {
            "reason": "no_archive_anchor",
            "through_utc": end.isoformat(),
            "missing_slots_candidate": None,
            "timestamps_hardware_validated": False,
        }
    last = max(utc(stamp) for stamp in stamps)
    if end < last:
        raise ValueError("Coverage end precedes latest archive point")
    slots = int((end - last).total_seconds() // 120)
    return {
        "first_missing": (last + timedelta(minutes=2)).isoformat() if slots else None,
        "last_missing": (last + timedelta(minutes=2 * slots)).isoformat()
        if slots
        else None,
        "missing_slots_candidate": slots,
        "through_utc": end.isoformat(),
        "timestamps_hardware_validated": False,
    }
