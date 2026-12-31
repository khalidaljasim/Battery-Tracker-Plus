"""Redacted evidence from existing in-memory records. No storage or radio access."""

from datetime import UTC, datetime

from .report import replay


def timestamp():
    return datetime.now(UTC).isoformat()


def retained(record, kind):
    """Reconstruct saved notifications without trusting cached decoded fields."""
    if not record:
        return {"state": "missing"}
    out = {"state": "indeterminate"}
    try:
        cap = record["capture"]
        if (cap["kind"] != kind or record.get("session_error") or record.get("decode_error")
                or cap.get("transport_error") or cap.get("notification_cleanup_error")
                or cap["invalid_frames"]):
            return out
        if record.get("received_at"):
            stamp = datetime.fromisoformat(record["received_at"])
            if stamp.tzinfo is not None:
                out["received_at"] = stamp.astimezone(UTC).isoformat()
        frames = cap["frames_hex"]
        if not isinstance(frames, list) or not frames or len(frames) > 65536:
            return out
        out["frames"] = len(frames)
        result = replay(cap)
        outcome = result["reconstructed_outcome"]
        if outcome != cap["outcome"] or result["capture"]["invalid_frames"]:
            return out
        if kind == "version" and outcome == "response_candidate":
            raw = bytes.fromhex(result["decoded"]["version_response_raw_hex"])
            if len(raw) == 16:
                out.update(state="version_reply", byte_5="zero" if raw[5] == 0 else "nonzero")
        elif kind == "cranking" and outcome == "no_data_candidate":
            out["state"] = "empty_header_ff"
        elif kind == "cranking" and outcome == "end_marker_candidate":
            out["state"] = "end_marker_candidate"
    except (AttributeError, KeyError, IndexError, TypeError, ValueError, OverflowError):
        pass
    return out


def saved_replies(candidate, version, crank):
    # Retained replies may belong to three different sessions.
    return {
        "same_session": "unknown",
        "cached_version": retained(candidate, "version"),
        "latest_version": retained(version, "version"),
        "latest_crank": retained(crank, "cranking"),
    }


def history_step(record, requested):
    cap = record["capture"]
    return {
        "finished_at": timestamp(),
        "requested": requested,
        "advertised": cap.get("advertised_count_candidate"),
        "outcome": cap.get("outcome"),
        "transport_error": bool(cap.get("transport_error")),
        "decode_error": bool(record.get("decode_error")),
        "cleanup_error": bool(cap.get("notification_cleanup_error")),
        "session_error": bool(record.get("session_error")),
        "invalid_frames": cap.get("invalid_frames"),
    }
