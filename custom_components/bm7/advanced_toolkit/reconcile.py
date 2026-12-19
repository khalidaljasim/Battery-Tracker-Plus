"""Offline, explicit-anchor historical reconciliation.

Candidate timestamps are not verified tracker timestamps. Keep them outside
HA recorder and separate from confirmed measurements. No BLE or file I/O.
The APK replaces history records via HistoryDao; this conservative candidate
refuses conflicts instead of silently overwriting an unverified anchor.
"""

from dataclasses import asdict, replace
from datetime import UTC, timedelta

from .history_view import historical_context
from .sync import mixed_sample_slots, ordinary_timestamp_candidate


def attributed(row):
    """Require provenance independent of a legacy schedule estimate."""
    source = row.get("reference_source") if isinstance(row, dict) else None
    return (
        isinstance(source, str)
        and bool(source.strip())
        and not source.strip().casefold().startswith("scheduled_apk_")
    )


def attributed_view(archive, **options):
    from .history_view import view

    rows = {key: row for key, row in archive.items() if attributed(row)}
    result = view(rows, **options)
    result["unattributed_records_held"] = len(archive) - len(rows)
    return result


def merge_ordinary(
    existing: dict,
    capture: dict,
    reference,
    *,
    reference_source: str,
    nominal_voltage=None,
    battery_type=None,
    profile_source=None,
    samples_only=False,
) -> dict:
    if not attributed({"reference_source": reference_source}):
        raise ValueError("Reference provenance required")
    context = historical_context(nominal_voltage, battery_type, profile_source)
    summary = {}
    if samples_only:
        if reference.utcoffset() is None:
            raise ValueError("Timezone-aware reference required")
        samples, events = mixed_sample_slots(capture)
        # Anchor the newest eligible ordinary sample, even if events precede it.
        first, newest = samples[0]
        anchor = reference.astimezone(UTC)
        records = (
            replace(row, timestamp=anchor - timedelta(minutes=2 * (slot - first)))
            for slot, row in samples
        )
        summary = {
            "event_records_held": events,
            "newer_event_slots": first,
            "anchor_word_index": newest.index,
        }
    else:
        records = ordinary_timestamp_candidate(capture, reference)
    merged = dict(existing)
    inserted = duplicates = 0
    conflicts = []
    for r in records:
        key = r.timestamp.astimezone(UTC).isoformat()
        row = asdict(r)
        if samples_only:
            row["mixed_capture"] = True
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
            if not attributed(previous):
                # An identical raw measurement at the same independently supplied
                # instant can now be shown. Preserve its prior provenance for review.
                merged[key] = {
                    **previous,
                    **row,
                    "prior_reference_source": previous.get("reference_source"),
                }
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
            **summary,
            "records": dict(existing),
            "inserted": 0,
            "duplicates": duplicates,
            "conflicts": conflicts,
            "committed": False,
        }
    return {
        **summary,
        "records": merged,
        "inserted": inserted,
        "duplicates": duplicates,
        "conflicts": [],
        "committed": True,
    }
