"""Read-only APK-equivalent views of locally anchored candidate history.

Raw archive rows are never changed. Warning context must be explicitly
attributed to the historical interval, not inferred from current settings.
"""

import re
from calendar import monthrange
from copy import deepcopy
from datetime import UTC, date, datetime
from math import isfinite
from zoneinfo import ZoneInfo

THRESHOLDS = {1: {6: 6.1, 12: 12.3, 24: 24.6}, 2: {6: 6.5, 12: 13.05, 24: 26.1}}
SERIES = {"voltage": "voltage_v", "soc": "soc_percent", "temperature": "temperature_c"}


def historical_context(nominal_voltage=None, battery_type=None, source=None):
    if nominal_voltage is battery_type is source is None:
        return None
    if (
        type(nominal_voltage) is not int
        or nominal_voltage not in (6, 12, 24)
        or type(battery_type) is not int
        or battery_type not in (1, 2)
        or not isinstance(source, str)
        or not source.strip()
        or len(source) > 512
    ):
        raise ValueError(
            "Historical context requires 6/12/24 V, type 1/2 and explicit provenance"
        )
    return {
        "nominal_voltage": nominal_voltage,
        "battery_type": battery_type,
        "source": source.strip(),
        "hardware_validated": False,
    }


def finite(value):
    return type(value) in (int, float) and isfinite(value)


def classify(row):
    voltage = row.get("voltage_v")
    ordinary = row.get("kind") == "measurement" and row.get("flags") in (0, 8)
    eligible = bool(ordinary and finite(voltage) and voltage >= 3.0)
    low = hot = status = None
    if eligible:
        temp = row.get("temperature_c")
        hot = temp > 100 if finite(temp) else None
        context = row.get("historical_profile_context")
        if isinstance(context, dict):
            try:
                c = historical_context(
                    context.get("nominal_voltage"),
                    context.get("battery_type"),
                    context.get("source"),
                )
                if c:
                    cutoff = THRESHOLDS[c["battery_type"]][c["nominal_voltage"]]
                    low = voltage < cutoff
                    status = voltage >= cutoff
            except ValueError:
                pass
    return {
        "apk_ordinary_history_eligible": eligible,
        "low_voltage_candidate": low,
        "apk_battery_vol_status": status,
        "high_temperature_candidate": hot,
    }


def aggregate_flags(values):
    # One positive observation suffices; unknown samples preclude a clear flag.
    return (
        True
        if True in values
        else False
        if values and all(v is False for v in values)
        else None
    )


def view(
    rows, *, month, timezone_name, day=None, series="voltage", limit=500, before=None
):
    if not isinstance(month, str) or not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError("Choose a month in YYYY-MM format")
    first = date.fromisoformat(month + "-01")
    zone = ZoneInfo(timezone_name)
    if series not in SERIES or type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("Invalid chart series or page limit")
    chosen = date.fromisoformat(day) if day is not None else None
    if chosen is not None and (chosen.year, chosen.month) != (first.year, first.month):
        raise ValueError("Selected day is outside the requested month")
    cursor = datetime.fromisoformat(before) if before else None
    if cursor is not None and (chosen is None or cursor.utcoffset() is None):
        raise ValueError("Cursor requires selected day and timezone")
    days = {
        first.replace(day=n).isoformat(): []
        for n in range(1, monthrange(first.year, first.month)[1] + 1)
    }
    for key, row in rows.items():
        stamp = datetime.fromisoformat(key)
        if stamp.utcoffset() is None or not isinstance(row, dict):
            raise ValueError("Invalid candidate archive record")
        local_day = stamp.astimezone(zone).date().isoformat()
        if local_day in days:
            days[local_day].append((stamp, row, classify(row)))
    summaries = []
    for key, entries in days.items():
        accepted = [
            (s, r, c) for s, r, c in entries if c["apk_ordinary_history_eligible"]
        ]
        summaries.append(
            {
                "date": key,
                "candidate_count": len(entries),
                "eligible_count": len(accepted),
                "excluded_count": len(entries) - len(accepted),
                # OR independently. A mixed day can satisfy both predicates.
                "apk_battery_vol_status": aggregate_flags(
                    [c["apk_battery_vol_status"] for _, _, c in accepted]
                ),
                "low_voltage_candidate": aggregate_flags(
                    [c["low_voltage_candidate"] for _, _, c in accepted]
                ),
                "high_temperature_candidate": aggregate_flags(
                    [c["high_temperature_candidate"] for _, _, c in accepted]
                ),
                "coverage_guaranteed": False,
            }
        )
    points = []
    extrema = None
    next_before = None
    if chosen is not None:
        field = SERIES[series]
        entries = sorted(days[chosen.isoformat()], key=lambda x: x[0], reverse=True)
        values = [
            r[field]
            for _, r, c in entries
            if c["apk_ordinary_history_eligible"] and finite(r.get(field))
        ]
        if values:
            extrema = {
                "min": min(values),
                "max": max(values),
                "sample_count": len(values),
            }
        selected = [(s, r, c) for s, r, c in entries if cursor is None or s < cursor]
        for stamp, row, classification in selected[:limit]:
            points.append(
                {
                    "timestamp": stamp.astimezone(UTC).isoformat(),
                    "value": row.get(field)
                    if classification["apk_ordinary_history_eligible"]
                    and finite(row.get(field))
                    else None,
                    "raw_value": row.get(field),
                    "reference_source": row.get("reference_source"),
                    "mixed_capture": row.get("mixed_capture") is True,
                    "historical_profile_context": deepcopy(
                        row.get("historical_profile_context")
                    ),
                    **classification,
                }
            )
        if len(selected) > limit:
            next_before = points[-1]["timestamp"]
    return {
        "month": month,
        "timezone": str(zone),
        "day": day,
        "series": series,
        "days": summaries,
        "points": points,
        "extrema": extrema,
        "next_before": next_before,
        "coverage_guaranteed": False,
        "timestamps_hardware_validated": False,
        "source": "local_candidate_archive",
        "persisted_locally": False,
        "tracker_write_performed": False,
    }
