"""Projection of candidate results; no guessing units or values."""

METRICS = {
    "firmware_version_candidate": ("version", "version_candidate"),
    "cranking_voltage": ("cranking", "voltage_v"),
    "cranking_duration_raw": ("cranking", "duration_raw"),
    "cranking_duration_ms": ("cranking", "duration_ms"),
    "cranking_curve_min_voltage": ("cranking", "curve_min_v"),
    "cranking_curve_max_voltage": ("cranking", "curve_max_v"),
    "charging_no_load_voltage": ("charging_stage_3", "no_load_v"),
    "charging_load_voltage": ("charging_stage_3", "load_v"),
    "charging_ripple_raw": ("charging_stage_3", "ripple_raw"),
    "charging_ripple_mv": ("charging_stage_3", "ripple_mv"),
    "history_record_count": ("history", "records"),
    "history_trip_count": ("history", "trips"),
}

# These are local storage/acquisition diagnostics, never device totals.
ARCHIVE_METRICS = {
    "history_archive_count": ("history", "archive_count"),
    "journey_archive_count": ("history", "journey_count"),
    "journey_discontinuity_count": ("history", "discontinuity_count"),
    "scheduled_attempt_count": ("history", "attempt_count"),
    "scheduled_attempts_dropped": ("history", "attempts_dropped"),
    "last_scheduled_outcome": ("history", "last_outcome"),
}
METRICS.update(ARCHIVE_METRICS)
EVIDENCE_METRICS = {
    "observed_profile_hex": ("profile", "profile_hex"),
    "observed_nominal_voltage_candidate": ("profile", "nominal_voltage_candidate"),
    "offset_observation_outcome": ("offset", "outcome"),
    "offset_header_value": ("offset", "header_value"),
    "offset_ordinary_count_candidate": ("offset", "ordinary_record_count_candidate"),
}
METRICS.update(EVIDENCE_METRICS)
LOCAL_CONFIG_METRICS = {
    "saved_app_profile_label": ("local_configuration", "profile_label"),
    "saved_app_application_label": ("local_configuration", "application_label"),
    "observed_app_profile_label": ("local_configuration", "observed_label"),
    "saved_profile_comparison": ("local_configuration", "comparison"),
    "saved_app_device_name": ("local_configuration", "device_name"),
}
METRICS.update(LOCAL_CONFIG_METRICS)


def local_configuration_metric(manager, key):
    saved = getattr(manager, "app_profile_settings", None) or {}
    observation = getattr(manager, "profile_observation", None) or {}
    raw = (observation.get("observation") or {}).get("profile")
    if key == "saved_app_profile_label":
        return saved.get("profile_label")
    if key == "saved_app_application_label":
        return saved.get("application_label")
    if key == "saved_app_device_name":
        return (getattr(manager, "app_device_settings", None) or {}).get(
            "device_name"
        ) or None
    if key == "observed_app_profile_label":
        from .presentation import profile_description

        try:
            return profile_description(raw)["profile_label"]
        except (ValueError, KeyError, TypeError):
            return None
    if key == "saved_profile_comparison":
        from .app_profile import profile_status

        if raw is None or not saved:
            return None
        return profile_status(saved, observation)["profile_comparison"]
    return None


def evidence_value(manager, key):
    if key.startswith("observed_"):
        record = getattr(manager, "profile_observation", None) or {}
        return (record.get("description") or {}).get(EVIDENCE_METRICS[key][1])
    record = getattr(manager, "offset_observation", None) or {}
    cap = record.get("capture") or {}
    if key == "offset_observation_outcome":
        return "session_error" if record.get("session_error") else cap.get("outcome")
    evidence = (record.get("report") or {}).get("offset_observation") or {}
    if record.get("session_error") or record.get("decode_error"):
        return None
    return evidence.get(EVIDENCE_METRICS[key][1])


def metric_attributes(manager, key):
    """Explicit provenance for local diagnostics; no BLE or archive writes."""
    if key in LOCAL_CONFIG_METRICS:
        return {
            "source": "saved_local_app_configuration_or_passive_profile",
            "tracker_configuration_verified": False,
            "curve_readback_available": False,
            "hardware_validated": False,
            "chemistry_verified": False,
            "live_readback": False,
        }
    if key in EVIDENCE_METRICS:
        profile = key.startswith("observed_")
        record = (
            getattr(manager, "profile_observation", None)
            if profile
            else getattr(manager, "offset_observation", None)
        ) or {}
        return {
            "source": "last_fresh_raw_advertisement"
            if profile
            else "isolated_raw_offset_observation",
            "received_at": record.get("received_at"),
            "hardware_validated": False,
            "chemistry_verified": False,
            "curve_readback_available": False,
            "offset_semantics_verified": False,
            "timestamps_hardware_validated": False,
            "live_readback": False,
            "automatic_import": False,
        }
    if key not in ARCHIVE_METRICS:
        raise ValueError("Not a local archive metric")
    scheduled = key in (
        "scheduled_attempt_count",
        "scheduled_attempts_dropped",
        "last_scheduled_outcome",
    )
    result = {
        "source": "local_acquisition_ledger"
        if scheduled
        else "local_candidate_archive",
        "coverage_guaranteed": False,
        "hardware_validated": False,
        "timestamps_hardware_validated": False,
    }
    if scheduled:
        rows = manager.scheduled_attempts
        result.update(
            {
                "save_error": manager._history_ledger_save_error,
                "retained_attempts": len(rows),
                "dropped_attempts": manager.scheduled_attempts_dropped,
                "last_window_end_utc": rows[-1].get("window_end_utc") if rows else None,
                "windows_are_record_coverage": False,
            }
        )
    elif key.startswith("journey_"):
        result["anchored_points"] = len(manager.journey_points)
        result["unresolved_discontinuities"] = len(manager.journey_barriers)
    return result


def metric(manager, key):
    if key in LOCAL_CONFIG_METRICS:
        return local_configuration_metric(manager, key)
    if key in EVIDENCE_METRICS:
        return evidence_value(manager, key)
    if key == "history_archive_count":
        return len(manager.history_candidate)
    if key == "journey_archive_count":
        return (
            len(manager.journey_candidate)
            if manager.journey_points or manager.journey_candidate
            else None
        )
    if key == "journey_discontinuity_count":
        return (
            len(manager.journey_barriers)
            if manager.journey_points or manager.journey_barriers
            else None
        )
    if key == "scheduled_attempt_count":
        return len(manager.scheduled_attempts)
    if key == "scheduled_attempts_dropped":
        return manager.scheduled_attempts_dropped
    if key == "last_scheduled_outcome":
        return (
            manager.scheduled_attempts[-1].get("outcome")
            if manager.scheduled_attempts
            else None
        )
    kind, field = METRICS[key]
    record = (
        manager.read(kind, candidate=True)
        if key == "firmware_version_candidate"
        else manager.read(kind)
    )
    if (
        not record
        or record.get("session_error")
        or record.get("capture", {}).get("notification_cleanup_error")
        or record.get("capture", {}).get("transport_error")
        or record.get("capture", {}).get("invalid_frames")
    ):
        return None
    capture = record.get("capture")
    if capture is not None and capture.get("outcome") not in (
        "response_candidate",
        "end_marker_candidate",
        "no_data_candidate",
    ):
        return None
    decoded = (record.get("report") or {}).get("decoded")
    if not isinstance(decoded, dict) or field not in decoded:
        return None
    value = decoded[field]
    if key == "firmware_version_candidate":
        if not capture or capture.get("outcome") != "response_candidate":
            return None
        return value if isinstance(value, str) and value else None
    if key == "history_trip_count" and decoded.get("anchor_source") == "unknown":
        return None
    if key.endswith("_count"):
        return len(value) if isinstance(value, list) else None
    return value if type(value) in (int, float) else None
