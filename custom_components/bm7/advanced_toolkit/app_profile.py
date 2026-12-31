"""Replica of BatteryInfo's local settings, not tracker configuration readback.

APK BatteryInfo.getList/setBatteryVolt/setLeastSocVoltage and BatteryInfoDao
load/store socVoltages locally. An advertisement can corroborate the
profile byte, never the eleven applied curve values. This module does no I/O.
"""

from .apk_parity import default_soc_curve, profile_byte, configuration_payloads
from .app_catalog import validate_profile, validate_curve, SCENES
import hashlib
import json


def profile_settings(
    previous=None,
    *,
    nominal_voltage,
    battery_type,
    lead_type,
    soc_type,
    scene,
    curve=None,
    reset_curve=False,
):
    if type(reset_curve) is not bool:
        raise ValueError("Invalid reset_curve flag")
    key, choice = validate_profile(
        nominal_voltage, battery_type, lead_type, soc_type, scene
    )
    target = profile_byte(nominal_voltage, battery_type, lead_type, soc_type, scene)
    if reset_curve and curve is not None:
        raise ValueError("Choose reset or explicit curve, not both")
    voltage_changed = (
        isinstance(previous, dict)
        and previous.get("nominal_voltage") != nominal_voltage
    )
    stored = None
    if curve is not None:
        stored = curve
    elif (
        choice["custom"]
        and not reset_curve
        and not voltage_changed
        and isinstance(previous, dict)
        and previous.get("custom_curve_payload_branch", True)
    ):
        stored = previous.get("stored_curve_v")
    if stored in ([], ()):
        stored = None
    if stored is not None:
        stored = validate_curve(nominal_voltage, stored)
    effective = (
        stored if stored is not None else list(default_soc_curve(nominal_voltage))
    )
    custom_branch = target & 15 not in (1, 2, 5, 8, 9, 12)
    # Local settings only preview the payload. Separate setup requires fresh review.
    packets = configuration_payloads(
        nominal_voltage,
        battery_type,
        lead_type,
        soc_type,
        scene,
        effective if custom_branch else None,
    )
    approval = {
        "nominal_voltage": nominal_voltage,
        "battery_type": battery_type,
        "lead_type": lead_type,
        "soc_type": soc_type,
        "scene": scene,
        "packets": [p.hex() for p in packets],
        "custom_curve_v": effective if custom_branch else None,
    }
    digest = hashlib.sha256(
        json.dumps(approval, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    settings = {
        "nominal_voltage": nominal_voltage,
        "battery_type": battery_type,
        "lead_type": lead_type,
        "soc_type": soc_type,
        "scene": scene,
        "profile_id": key,
        "profile_label": choice["label"],
        "application_label": SCENES[scene],
        "stored_curve_v": stored,
        "effective_curve_v": effective,
        "curve_source": "local_user_supplied"
        if stored is not None
        else "apk_default_list",
        "least_stored_soc_voltage_v": stored[-1] if stored is not None else -1.0,
        "curve_reset_on_voltage_change": bool(voltage_changed and curve is None),
        "expected_profile": target,
        "expected_profile_hex": f"{target:02x}",
        "custom_curve_payload_branch": custom_branch,
        "payload_preview_hex": [p.hex() for p in packets],
        "confirmation_sha256": digest,
        "source": "local_app_equivalent_settings",
        "tracker_write_performed": False,
        "configuration_verified": False,
        "curve_readback_available": False,
        "curve_applied_verified": False,
        "hardware_validated": False,
    }
    settings["local_preview_sha256"] = hashlib.sha256(
        json.dumps(settings, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return settings


def profile_status(settings, observation):
    observed = (
        (observation or {}).get("observation")
        if isinstance(observation, dict)
        else None
    )
    raw = observed.get("profile") if isinstance(observed, dict) else None
    expected = settings.get("expected_profile") if isinstance(settings, dict) else None
    return {
        "settings": settings,
        "observed_profile_candidate": raw,
        "profile_comparison": (
            "not_observed"
            if raw is None or expected is None
            else "matches_saved_settings"
            if raw == expected
            else "mismatch_saved_settings"
        ),
        "observation_received_at": (observation or {}).get("received_at")
        if isinstance(observation, dict)
        else None,
        "observation_is_saved_not_fresh": True,
        "write_precondition_eligible": False,
        "curve_readback_available": False,
        "curve_applied_verified": False,
        "configuration_verified": False,
        "tracker_write_performed": False,
    }
