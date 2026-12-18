"""Offline APK 1.4.4 profile and assessment helpers. No BLE writes.

Numeric branches follow Lbg.l, BleService.c and BatteryInfo.getDefaultList.
Do not interpret raw numeric options as verified chemistry labels.
"""

import math
import struct

_DEFAULTS = {
    6: (6.35, 6.29, 6.26, 6.22, 6.19, 6.16, 6.13, 6.10, 6.07, 6.03, 6.00),
    12: (12.9, 12.8, 12.7, 12.6, 12.5, 12.4, 12.3, 12.2, 12.1, 12.0, 11.9),
    24: (25.4, 25.14, 25.02, 24.88, 24.76, 24.64, 24.5, 24.4, 24.26, 24.12, 24.0),
}


def f32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def default_soc_curve(nominal_voltage):
    if type(nominal_voltage) is not int or nominal_voltage not in _DEFAULTS:
        raise ValueError("Unsupported nominal voltage")
    return _DEFAULTS[nominal_voltage]


def profile_byte(nominal_voltage, battery_type, lead_type, soc_type, scene):
    default_soc_curve(nominal_voltage)
    if (
        any(
            type(x) is not int or not 0 <= x <= 255
            for x in (battery_type, lead_type, soc_type, scene)
        )
        or not 1 <= scene <= 8
    ):
        raise ValueError("Invalid numeric profile parameter")
    if battery_type == 1:
        low = (
            1 if lead_type == 1 else 2 if lead_type == 2 else 3 if soc_type == 1 else 4
        )
    else:
        low = 5 if lead_type == 1 else 6 if soc_type == 1 else 7
    if scene == 7:
        low += 7
    return ({6: 1, 12: 2, 24: 3}[nominal_voltage] << 4) | low


def configuration_payloads(
    nominal_voltage, battery_type, lead_type, soc_type, scene, curve=None
):
    """Generate candidate plaintext only. No sending or applied-state claim."""
    profile = profile_byte(nominal_voltage, battery_type, lead_type, soc_type, scene)
    prefix = bytes.fromhex("d15508") + bytes([profile])
    if profile & 15 in (1, 2, 5, 8, 9, 12):
        if curve is not None:
            raise ValueError("Profile does not transmit a custom curve")
        return (prefix,)
    if curve is None:
        curve = default_soc_curve(nominal_voltage)
    if not isinstance(curve, (tuple, list)) or len(curve) != 11:
        raise ValueError("Exactly eleven curve voltages required")
    values = []
    for v in curve:
        if (
            type(v) not in (int, float)
            or not math.isfinite(v)
            or not 2.56 <= v <= 40.95
        ):
            raise ValueError("Curve voltage outside three-nibble encoding range")
        n = int(f32(f32(v) * 100))
        if not 0x100 <= n <= 0xFFF:
            raise ValueError("Invalid three-nibble voltage")
        values.append(format(n, "x"))
    if any(a <= b for a, b in zip(curve, curve[1:])):
        raise ValueError("Curve must be strictly descending")
    return (
        prefix + b"\x01" + bytes.fromhex("".join(values[:6])),
        prefix + b"\x02" + bytes.fromhex("".join(values[6:]) + "000"),
    )


def ripple_progress(mv):
    """Exact APK gauge candidate, not a physical health classification."""
    if type(mv) is not int or not 0 <= mv <= 65535:
        raise ValueError("Invalid raw ripple")
    x = f32(mv)
    if x <= 30:
        raw = int(f32(f32(f32(x / 30) * f32(0.6)) * 100))
    elif x <= 200:
        raw = int(f32(f32(f32(f32(x - f32(0.17647059)) * 100) * f32(0.2)) + 60))
    else:
        raw = int(f32(f32(f32(x - 200) * f32(0.2)) + 80))
    return {
        "raw_progress": raw,
        "display_progress": min(100, max(0, raw)),
        "raw_above_80": raw > 80,
    }


def configuration_preview(
    nominal_voltage,
    battery_type,
    lead_type,
    soc_type,
    scene,
    curve=None,
    observed_profile=None,
):
    """Read-only preview; an externally supplied byte is not live readback."""
    if observed_profile is not None and (
        type(observed_profile) is not int or not 0 <= observed_profile <= 255
    ):
        raise ValueError("Observed profile must be a byte")
    from .app_catalog import validate_profile, validate_curve

    validate_profile(nominal_voltage, battery_type, lead_type, soc_type, scene)
    if curve is not None:
        curve = validate_curve(nominal_voltage, curve)
    payloads = configuration_payloads(
        nominal_voltage, battery_type, lead_type, soc_type, scene, curve
    )
    expected = profile_byte(nominal_voltage, battery_type, lead_type, soc_type, scene)
    return {
        "expected_profile": expected,
        "payloads_hex": [p.hex() for p in payloads],
        "inter_packet_delay_ms": 500 if len(payloads) == 2 else None,
        "observed_profile": observed_profile,
        "profile_comparison": (
            "not_observed"
            if observed_profile is None
            else "matches"
            if observed_profile == expected
            else "mismatch"
        ),
        "observation_source": "caller_supplied"
        if observed_profile is not None
        else None,
        "curve_verification": "unavailable" if len(payloads) == 2 else "not_applicable",
        "configuration_submitted": False,
        "acknowledgement_received": False,
        "configuration_verified": False,
        "hardware_validated": False,
    }
