"""APK-derived display helpers, not battery-health or electrical safety limits.
Source: Lsn1.r, Lvn1.r, ChargeBean and CrankVoltBean (APK 1.4.4).
The APK non-24V branch includes 6V; we refuse 6V assessments because the
12V-like thresholds are not established as appropriate for that voltage.
"""

import math

from .apk_parity import f32, ripple_progress


def profile_description(profile):
    if (
        type(profile) is not int
        or profile >> 4 not in (1, 2, 3)
        or not 1 <= profile & 15 <= 14
    ):
        raise ValueError("Unknown raw profile")
    low = profile & 15
    stored = low >= 8
    branch = low - 7 if stored else low
    rules = {
        1: ("1", "1", "any"),
        2: ("1", "2", "any"),
        3: ("1", "other", "1"),
        4: ("1", "other", "other"),
        5: ("other", "1", "any"),
        6: ("other", "other", "1"),
        7: ("other", "other", "other"),
    }
    battery, lead, soc = rules[branch]
    from .app_catalog import PROFILES

    profile_id, choice = next(
        (key, value) for key, value in PROFILES.items() if value["low"] == branch
    )
    return {
        "profile": profile,
        "profile_hex": f"{profile:02x}",
        "nominal_voltage_candidate": {1: 6, 2: 12, 3: 24}[profile >> 4],
        "scene_candidate": "stored_energy" if stored else "non_stored_energy",
        "profile_id": profile_id,
        "profile_label": choice["label"],
        "advertised_setting_only": True,
        "specific_non_storage_application_known": False,
        "numeric_battery_type_branch": battery,
        "numeric_lead_type_branch": lead,
        "numeric_soc_type_branch": soc,
        "curve_payload_branch": branch not in (1, 2, 5),
        "chemistry_verified": False,
        "curve_readback_available": False,
        "configuration_verified": False,
        "hardware_validated": False,
    }


def thresholds(nominal_voltage, battery_type):
    if type(nominal_voltage) is not int or nominal_voltage not in (12, 24):
        raise ValueError("Assessment supported only for 12V or 24V presentation")
    if type(battery_type) is not int or not 0 <= battery_type <= 255:
        raise ValueError("Explicit numeric APK battery type required")
    charge = (27, 29.4, 32) if battery_type == 1 else (26, 29.4, 32)
    crank = (19.2, 32) if battery_type == 1 else (16, 32)
    if nominal_voltage == 12:
        charge = (13.5, 14.7, 16) if battery_type == 1 else (13, 14.7, 16)
        crank = (9.6, 16) if battery_type == 1 else (8, 16)
    return charge, crank


def _voltage(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Invalid voltage candidate")
    return value


def _apk_progress(x, limits, *, loaded=False):
    """Trace ChargeBean/CrankVoltBean float operations before Java truncation."""
    value = f32(x)
    bounds = tuple(f32(v) for v in limits)
    a, b = bounds[:2]
    if value <= a:
        q = f32(value / a)
        return int(q * 0.6 * 100 if loaded else f32(f32(q * f32(0.6)) * 100))
    lo, hi, base = (a, b, 60) if len(bounds) == 2 or value <= b else (b, bounds[2], 80)
    q = f32(f32(f32(value - lo) / f32(hi - lo)) * 100)
    return int(q * 0.2 + base if loaded else f32(f32(q * f32(0.2)) + base))


def charge_gauge(x, limits, *, loaded=False):
    x = _voltage(x)
    raw = _apk_progress(x, limits, loaded=loaded)
    return {
        "voltage_v": x,
        "thresholds_v": list(limits),
        "raw_progress_candidate": raw,
        "display_progress_candidate": min(100, max(0, raw)),
    }


def crank_gauge(x, limits):
    x = _voltage(x)
    raw = _apk_progress(x, limits)
    return {
        "voltage_v": x,
        "thresholds_v": list(limits),
        "raw_progress_candidate": raw,
        "display_progress_candidate": min(100, max(0, raw)),
    }


def assessment(nominal_voltage, battery_type, *, crank=None, charging=None):
    charge_limits, crank_limits = thresholds(nominal_voltage, battery_type)
    result = {
        "nominal_voltage": nominal_voltage,
        "numeric_battery_type": battery_type,
        "source": "apk_1.4.4_display_formula_candidate",
        "hardware_validated": False,
        "battery_health_certified": False,
        "cranking": None,
        "charging": None,
        "charge_thresholds_v": list(charge_limits),
        "crank_thresholds_v": list(crank_limits),
    }
    if (
        isinstance(crank, dict)
        and crank.get("no_data") is not True
        and "voltage_v" in crank
    ):
        chart = crank.get("curve_voltage_v")
        if isinstance(crank.get("apk_curve_voltage_candidate_v"), list):
            # The chart removes one more zero from a copy of the stored curve.
            chart = list(crank["apk_curve_voltage_candidate_v"])
            if 0 in chart:
                chart.remove(0)
        result["cranking"] = {
            "voltage": crank_gauge(crank["voltage_v"], crank_limits),
            "duration_ms": crank.get("duration_ms"),
            "curve_voltage_v": chart,
            "status_raw": crank.get("status_raw"),
            "event_timestamp_candidate_utc": crank.get("event_timestamp_candidate_utc"),
        }
    if isinstance(charging, dict) and all(
        k in charging for k in ("no_load_v", "load_v", "ripple_mv")
    ):
        result["charging"] = {
            "no_load": charge_gauge(charging["no_load_v"], charge_limits),
            "load": charge_gauge(charging["load_v"], charge_limits, loaded=True),
            "ripple_mv": charging["ripple_mv"],
            "apk_ripple_gauge": ripple_progress(charging["ripple_mv"]),
            "status_raw": charging.get("status_raw"),
        }
    return result


def event_display(row):
    """Build compact archive gauges without consulting current device settings."""
    data = row["decoded_summary"]
    charging = row["kind"] == "charging_stage_3"
    saved = (row.get("profile_context") or {}).get("settings")
    profile = saved or row.get("review_context") or {}
    volts, kind = profile.get("nominal_voltage"), profile.get("battery_type")
    display = {"profile": None, "gauges": {}, "hardware_validated": False}
    gauges = display["gauges"]
    if charging:
        ripple = ripple_progress(data["ripple_mv"])
        gauges["ripple_mv"] = {
            "percent": ripple["display_progress"],
            "band": "high" if ripple["raw_above_80"] else "normal",
        }
    if (
        type(volts) is not int
        or volts not in (12, 24)
        or type(kind) is not int
        or kind not in (1, 2)
        or profile.get("scene") == 7
    ):
        return display
    display["profile"] = {
        "nominal_voltage": volts,
        "battery_type": kind,
        "source": "capture" if saved else "comparison",
    }
    charge, crank = thresholds(volts, kind)
    limits = charge if charging else crank
    low, high = limits[:2]
    for key in ("no_load_v", "load_v") if charging else ("voltage_v",):
        value = _voltage(data[key])
        progress = _apk_progress(value, limits, loaded=key == "load_v")
        band = "normal"
        if f32(value) < f32(low):
            band = "low"
        elif f32(value) >= f32(high):
            band = "high"
        gauges[key] = {
            "percent": max(0, min(100, progress)),
            "band": band,
            "limits_v": [low, high],
        }
    return display
