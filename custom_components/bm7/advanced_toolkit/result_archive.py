"""Bounded local candidate test history, not verified physical test results."""

import hashlib
import json
from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime

MAX_RECORDS = 256
MAX_BYTES = 16 * 1024 * 1024
# Reserve room for one bounded capture, including its replay data and context.
RESERVE_BYTES = 2 * 1024 * 1024
KINDS = ("cranking", "charging_stage_3")
LABELS = {
    "cranking": {1: "voltage_ok", 2: "voltage_low"},
    "charging_stage_3": {1: "voltage_ok", 2: "voltage_high", 3: "voltage_low"},
}


def canonical(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def stamp(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp must be an ISO datetime")  # noqa: TRY004 - public validation contract
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None:
        raise ValueError("Timestamp requires timezone")
    return dt.astimezone(UTC)


def context_snapshot(profile):
    if (
        not isinstance(profile, dict)
        or type(profile.get("nominal_voltage")) is not int
        or profile["nominal_voltage"] not in (6, 12, 24)
        or type(profile.get("battery_type")) is not int
        or profile["battery_type"] not in (1, 2)
    ):
        return None
    return {
        "source": "saved_local_profile_at_capture",
        "settings": deepcopy(profile),
        "physical_profile_verified": False,
    }


def candidate(record, *, profile=None, legacy=False):
    """Use independent replay, not a cached decoded dictionary, for eligibility."""
    from .report import replay

    if not isinstance(record, dict):
        return None
    c = record.get("capture")
    if not isinstance(c, dict) or c.get("kind") not in KINDS:
        return None
    kind = c["kind"]
    expected = "end_marker_candidate" if kind == "cranking" else "response_candidate"
    if (
        c.get("outcome") != expected
        or record.get("session_error")
        or record.get("decode_error")
        or any(
            c.get(k)
            for k in (
                "transport_error",
                "notification_cleanup_error",
                "invalid_frames",
                "rejected_notification_bytes",
            )
        )
    ):
        return None
    try:
        received = stamp(record["received_at"]).isoformat()
        result = replay(c)
        d = result.get("decoded")
        if (
            result.get("reconstructed_outcome") != expected
            or result["capture"].get("invalid_frames")
            or not isinstance(d, dict)
        ):
            return None
        if d.get("no_data") or d.get("status_raw") not in LABELS[kind]:
            return None
        if kind == "cranking" and (
            not d.get("curve_voltage_v")
            or not d.get("duration_ms")
            or not d.get("voltage_v")
        ):
            return None
        payload = result["capture"]["candidate_payload_hex"]
        payload_hash = hashlib.sha256(bytes.fromhex(payload)).hexdigest()
        # Same stored crank event and payload: duplicate. Charging has no device
        # event timestamp, so separate acquisitions must not be collapsed.
        key = (
            [kind, d.get("timestamp_raw"), payload_hash]
            if kind == "cranking" and d.get("timestamp_raw")
            else [kind, received, payload_hash]
        )
        event_id = digest(key)
        return {
            "id": event_id,
            "kind": kind,
            "received_at": received,
            "payload_sha256": payload_hash,
            "device_timestamp_candidate_utc": d.get("event_timestamp_candidate_utc"),
            "device_timestamp_raw": d.get("timestamp_raw"),
            "decoded": deepcopy(d),
            "status_label_candidate": LABELS[kind][d["status_raw"]],
            "profile_context": None if legacy else context_snapshot(profile),
            "source": "retained_legacy_capture"
            if legacy
            else "explicit_or_scheduled_capture",
            "capture": deepcopy(c),
            "hardware_validated": False,
        }
    except (ValueError, KeyError, TypeError, OverflowError):
        return None


def capacity(rows):
    size = len(canonical(rows))
    return {
        "record_count": len(rows),
        "max_records": MAX_RECORDS,
        "serialized_bytes": size,
        "max_bytes": MAX_BYTES,
        "can_capture": len(rows) < MAX_RECORDS and size <= MAX_BYTES - RESERVE_BYTES,
    }


def add(rows, row):
    if row is None:
        return rows, "not_positive_candidate"
    if row["id"] in rows:
        return rows, "duplicate"
    updated = {**rows, row["id"]: row}
    if len(updated) > MAX_RECORDS or len(canonical(updated)) > MAX_BYTES:
        return rows, "archive_capacity"
    return updated, "archived_candidate"


def restore(raw):
    if (
        not isinstance(raw, dict)
        or len(raw) > MAX_RECORDS
        or len(canonical(raw)) > MAX_BYTES
    ):
        raise ValueError("Unsupported test archive")
    for key, row in raw.items():
        if (
            not isinstance(row, dict)
            or key != row.get("id")
            or row.get("kind") not in KINDS
        ):
            raise ValueError("Malformed test archive")
        stamp(row["received_at"])
        if not isinstance(row.get("decoded"), dict) or not isinstance(
            row.get("capture"), dict
        ):
            raise ValueError("Missing test evidence")  # noqa: TRY004 - archive format error
        rebuilt = candidate(
            {"capture": row["capture"], "received_at": row["received_at"]}, legacy=True
        )
        if rebuilt is None or any(
            row.get(k) != rebuilt[k]
            for k in (
                "id",
                "kind",
                "payload_sha256",
                "decoded",
                "status_label_candidate",
                "device_timestamp_raw",
                "device_timestamp_candidate_utc",
            )
        ):
            raise ValueError("Stored evidence does not match replay")
        ctx = row.get("profile_context")
        if ctx is not None and (
            not isinstance(ctx, dict) or ctx != context_snapshot(ctx.get("settings"))
        ):
            raise ValueError("Invalid stored profile context")
        if row.get("hardware_validated") is not False:
            raise ValueError("Unsupported validation status")
    return deepcopy(raw)


def page(
    rows,
    *,
    kind=None,
    start=None,
    end=None,
    limit=25,
    offset=0,
    revision=None,
    record_id=None,
):
    if kind is not None and kind not in KINDS:
        raise ValueError("Unknown test kind")
    if (
        type(limit) is not int
        or not 1 <= limit <= 50
        or type(offset) is not int
        or not 0 <= offset <= MAX_RECORDS
    ):
        raise ValueError("Invalid test archive page")
    lo = stamp(start) if start is not None else None
    hi = stamp(end) if end is not None else None
    if lo is not None and hi is not None and hi <= lo:
        raise ValueError("End must follow start")
    rev = digest([rows, kind, start, end])
    if (offset and revision is None) or (revision is not None and revision != rev):
        raise ValueError("Archive revision changed; restart browsing")

    def matches(row):
        return (
            (kind is None or row["kind"] == kind)
            and (lo is None or stamp(row["received_at"]) >= lo)
            and (hi is None or stamp(row["received_at"]) < hi)
        )

    def event_key(row):
        if row["kind"] == "cranking" and row.get("device_timestamp_raw"):
            return row["kind"], row["device_timestamp_raw"]
        return row["kind"], stamp(row["received_at"])

    frequencies = Counter(event_key(row) for row in rows.values())

    def summary(row):
        out = {
            k: deepcopy(v) for k, v in row.items() if k not in ("capture", "decoded")
        }
        d = row["decoded"]
        out["decoded_summary"] = {
            k: v for k, v in d.items() if not isinstance(v, (list, dict))
        }
        out["conflicting_event_candidate"] = frequencies[event_key(row)] > 1
        return out

    if record_id is not None:
        row = rows.get(record_id)
        if row is None or not matches(row):
            raise ValueError("Unknown archived test for this selection")
        result = {**deepcopy(row), **summary(row), "assessment": None}
        ctx = row.get("profile_context")
        p = (ctx or {}).get("settings") or {}
        if (
            p.get("scene") != 7
            and p.get("nominal_voltage") in (12, 24)
            and p.get("battery_type") in (1, 2)
        ):
            from .presentation import assessment

            result["assessment"] = assessment(
                p["nominal_voltage"],
                p["battery_type"],
                **(
                    {"crank": row["decoded"]}
                    if row["kind"] == "cranking"
                    else {"charging": row["decoded"]}
                ),
            )
        return {"record": result, "hardware_validated": False}
    selected = [r for r in rows.values() if matches(r)]
    selected.sort(key=lambda r: (stamp(r["received_at"]), r["id"]), reverse=True)
    return {
        "records": [summary(r) for r in selected[offset : offset + limit]],
        "total": len(selected),
        "next_offset": offset + limit if offset + limit < len(selected) else None,
        "revision": rev,
        "time_basis": "HA acquisition time; half-open interval",
        "capacity": capacity(rows),
        "hardware_validated": False,
    }
