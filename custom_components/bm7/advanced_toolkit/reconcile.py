"""Offline, explicit-anchor historical reconciliation.

Candidate timestamps are not verified tracker timestamps. Keep them outside
HA recorder and separate from confirmed measurements. No BLE or file I/O.
The APK replaces history records via HistoryDao; this conservative candidate
refuses conflicts instead of silently overwriting an unverified anchor.
"""

from dataclasses import asdict
from datetime import timezone
from .sync import ordinary_timestamp_candidate
from .history_view import historical_context


def merge_ordinary(
    existing: dict,
    capture: dict,
    reference,
    *,
    reference_source: str,
    nominal_voltage=None,
    battery_type=None,
    profile_source=None,
) -> dict:
    if not isinstance(reference_source, str) or not reference_source.strip():
        raise ValueError("Reference provenance required")
    context = historical_context(nominal_voltage, battery_type, profile_source)
    records = ordinary_timestamp_candidate(capture, reference)
    merged = dict(existing)
    inserted = duplicates = 0
    conflicts = []
    for r in records:
        key = r.timestamp.astimezone(timezone.utc).isoformat()
        row = asdict(r)
        row["timestamp"] = key
        row["reference_source"] = reference_source
        row["timestamps_hardware_validated"] = False
        if context is not None:
            row["historical_profile_context"] = dict(context)
        previous = merged.get(key)
        if previous is None:
            merged[key] = row
            inserted += 1
        elif previous.get("raw_hex") == r.raw_hex and (
            context is None or previous.get("historical_profile_context") == context
        ):
            duplicates += 1
        else:
            conflicts.append(
                {
                    "timestamp": key,
                    "existing_raw_hex": previous.get("raw_hex"),
                    "incoming_raw_hex": r.raw_hex,
                    "profile_context_conflict": context is not None
                    and previous.get("historical_profile_context") != context,
                }
            )
    if conflicts:
        return {
            "records": dict(existing),
            "inserted": 0,
            "duplicates": duplicates,
            "conflicts": conflicts,
            "committed": False,
        }
    return {
        "records": merged,
        "inserted": inserted,
        "duplicates": duplicates,
        "conflicts": [],
        "committed": True,
    }
