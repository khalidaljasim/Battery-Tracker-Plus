"""Named APK 1.4.4 configuration catalog (AddNo2/3Activity, BatteryInfo).
All selectors are local until a separately authorized guarded tracker write.
"""

from decimal import Decimal, InvalidOperation
import math

PROFILES = {
    "lead_acid": {
        "label": "Regular lead-acid battery",
        "numeric": (1, 1, 1),
        "low": 1,
        "custom": False,
    },
    "agm": {"label": "AGM Battery", "numeric": (1, 2, 1), "low": 2, "custom": False},
    "lead_custom_intelligent": {
        "label": "Lead-Acid / Custom Battery / Intelligent power algorithm",
        "numeric": (1, 3, 1),
        "low": 3,
        "custom": True,
    },
    "lead_custom_voltage": {
        "label": "Lead-Acid / Custom Battery / Voltage corresponding to power",
        "numeric": (1, 3, 2),
        "low": 4,
        "custom": True,
    },
    "lifepo4": {
        "label": "Lithium (LIFEPO4) Battery",
        "numeric": (2, 1, 1),
        "low": 5,
        "custom": False,
    },
    "lithium_custom_intelligent": {
        "label": "Lithium / Custom Battery / Intelligent power algorithm",
        "numeric": (2, 2, 1),
        "low": 6,
        "custom": True,
    },
    "lithium_custom_voltage": {
        "label": "Lithium / Custom Battery / Voltage corresponding to power",
        "numeric": (2, 2, 2),
        "low": 7,
        "custom": True,
    },
}
SCENES = {
    1: "MotorCycle",
    2: "Car",
    3: "Van",
    4: "Truck",
    5: "Boat",
    6: "Emergency Light",
    7: "Energy storage",
    8: "Others",
}
SCENES_BY_VOLTAGE = {6: (1, 6, 7, 8), 12: (2, 1, 3, 7, 8), 24: (3, 4, 5, 7, 8)}
CURVE_LIMITS = {6: (4, 8), 12: (10, 15), 24: (20, 30)}
CURVE_DEFAULTS = {
    6: (6.35, 6.29, 6.26, 6.22, 6.19, 6.16, 6.13, 6.1, 6.07, 6.03, 6.0),
    12: (12.9, 12.8, 12.7, 12.6, 12.5, 12.4, 12.3, 12.2, 12.1, 12.0, 11.9),
    24: (25.4, 25.14, 25.02, 24.88, 24.76, 24.64, 24.5, 24.4, 24.26, 24.12, 24.0),
}
CURRENCIES = (
    "USD",
    "CNY",
    "CAD",
    "AUD",
    "GBP",
    "EUR",
    "JPY",
    "VND",
    "RUB",
    "HKD",
    "PLN",
    "KRW",
    "MYR",
    "NZD",
)
LANGUAGES = (
    "sys",
    "en",
    "es",
    "fr",
    "de",
    "ru",
    "it",
    "ar",
    "pl",
    "fi",
    "pt",
    "nb",
    "cs",
    "ko",
    "ja",
    "vi",
    "zh-cn",
    "zh-hk",
    "zh-tw",
)
TRIP_TYPES = ("Unsorted", "Personal", "Business")
TRIP_PURPOSES = ("Office", "Meeting", "Airport/Travel", "Visit customers", "Other")


def validate_profile(nominal_voltage, battery_type, lead_type, soc_type, scene):
    if type(nominal_voltage) is not int or nominal_voltage not in SCENES_BY_VOLTAGE:
        raise ValueError("Choose 6, 12 or 24 V")
    if type(scene) is not int or scene not in SCENES_BY_VOLTAGE[nominal_voltage]:
        raise ValueError("Application type is not offered for this nominal voltage")
    values = (battery_type, lead_type, soc_type)
    if any(type(v) is not int for v in values):
        raise ValueError("Invalid numeric profile")
    for key, profile in PROFILES.items():
        if profile["numeric"] == values:
            return key, profile
    raise ValueError("Choose one of the seven APK battery profiles")


def named_profile(nominal_voltage, profile, scene):
    if profile not in PROFILES:
        raise ValueError("Unknown named battery profile")
    numeric = PROFILES[profile]["numeric"]
    validate_profile(nominal_voltage, *numeric, scene)
    return dict(
        nominal_voltage=nominal_voltage,
        battery_type=numeric[0],
        lead_type=numeric[1],
        soc_type=numeric[2],
        scene=scene,
    )


def validate_curve(nominal_voltage, curve, *, legacy_float32=False):
    if type(nominal_voltage) is not int or nominal_voltage not in CURVE_LIMITS:
        raise ValueError("Unsupported voltage")
    if not isinstance(curve, (list, tuple)) or len(curve) != 11:
        raise ValueError("Expected 11 points from 100% to 0%")
    lo, hi = CURVE_LIMITS[nominal_voltage]
    result = []
    for value in curve:
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError("Curve requires finite numeric voltages")
        try:
            raw = Decimal(str(value))
            rounded = raw.quantize(Decimal("0.01"))
        except InvalidOperation as exc:
            raise ValueError("Invalid curve voltage") from exc
        # Older beta persisted IEEE float32 approximations. Only normalize
        # their tiny representation error during restore, not user inputs.
        if raw != rounded and not (
            legacy_float32 and abs(raw - rounded) <= Decimal("0.000002")
        ):
            raise ValueError("Curve increments must be exactly 0.01 V")
        if not lo <= rounded <= hi:
            raise ValueError(f"Curve points must be within {lo}–{hi} V")
        result.append(float(rounded))
    if any(a <= b for a, b in zip(result, result[1:])):
        raise ValueError("Curve must be strictly descending")
    return result


def catalog(nominal_voltage=None):
    if nominal_voltage is not None and (
        type(nominal_voltage) is not int or nominal_voltage not in SCENES_BY_VOLTAGE
    ):
        raise ValueError("Choose 6, 12 or 24 V")
    volts = (
        (nominal_voltage,) if nominal_voltage is not None else tuple(SCENES_BY_VOLTAGE)
    )
    return {
        "profiles": [
            {"id": key, **value, "numeric": list(value["numeric"])}
            for key, value in PROFILES.items()
        ],
        "applications": {
            str(v): [{"id": s, "label": SCENES[s]} for s in SCENES_BY_VOLTAGE[v]]
            for v in volts
        },
        "curve": {
            str(v): {
                "limits_v": list(CURVE_LIMITS[v]),
                "default_v": list(CURVE_DEFAULTS[v]),
                "soc_percent": list(range(100, -1, -10)),
                "step_v": 0.01,
            }
            for v in volts
        },
        "currencies": list(CURRENCIES),
        "languages": list(LANGUAGES),
        "trip_types": list(TRIP_TYPES),
        "trip_purposes": list(TRIP_PURPOSES),
        "notification_intervals_hours": [1, 3, 6, 9, 12, 24],
        "apk_notification_defaults": {
            "daily": True,
            "abnormal": True,
            "power_alarm": True,
            "hours": 9,
            "thresholds": [60, 80],
        },
        "ha_automatic_enable": False,
        "device_write_performed": False,
        "curve_readback_available": False,
    }
