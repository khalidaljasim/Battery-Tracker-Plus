"""Beta 13 entry-local preferences. No collection or device configuration."""

from decimal import Decimal, InvalidOperation

from .app_catalog import CURRENCIES

DEFAULTS = {
    "device_name": "",
    "distance_unit": "km",
    "fuel_unit": "L/100KM",
    "currency": "USD",
    "fuel_price": None,
    "fuel_consumption": None,
    "gps_preference": False,
    "mpg_convention": None,
    "chart_days": 1,
    "chart_series": ("voltage", "soc", "temperature"),
}


def decimal_value(value, max_chars):
    if value is None or value == "":
        return None
    if type(value) not in (int, float, str):
        raise ValueError("Expected a nonnegative decimal")
    text = str(value).strip()
    if len(text) > max_chars or not text or any(c not in "0123456789." for c in text):
        raise ValueError(
            f"Expected a nonnegative decimal of at most {max_chars} characters"
        )
    try:
        n = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("Invalid decimal") from exc
    if not n.is_finite() or n < 0:
        raise ValueError("Expected finite nonnegative decimal")
    return format(n, "f")


def device_settings(previous=None, **changes):
    if set(changes) - set(DEFAULTS):
        raise ValueError("Unknown local preference")
    old = {**DEFAULTS, **(previous or {})}
    if set(old) - set(DEFAULTS):
        raise ValueError("Unknown saved preference")
    result = {**old, **changes}
    name = result["device_name"]
    if not isinstance(name, str) or len(name.strip()) > 16:
        raise ValueError("Device name must be at most 16 characters")
    result["device_name"] = name.strip()
    if result["distance_unit"] not in ("km", "mi") or result["fuel_unit"] not in (
        "L/100KM",
        "MPG",
    ):
        raise ValueError("Unsupported distance/fuel unit")
    if result["currency"] not in CURRENCIES:
        raise ValueError("Unsupported APK currency")
    if (
        type(result["gps_preference"]) is not bool
        or type(result["chart_days"]) is not int
        or result["chart_days"] not in (1, 3, 5)
    ):
        raise ValueError("Invalid GPS preference or chart period")
    series = result["chart_series"]
    if (
        not isinstance(series, (list, tuple))
        or not 1 <= len(series) <= 3
        or any(x not in ("voltage", "soc", "temperature") for x in series)
        or len(set(series)) != len(series)
    ):
        raise ValueError("Choose one or more distinct chart series")
    result["chart_series"] = list(series)
    if result["mpg_convention"] not in (None, "US", "Imperial"):
        raise ValueError("Explicit MPG gallon convention required when calculating MPG")
    if result["fuel_unit"] != "MPG":
        result["mpg_convention"] = None
    # No silently reinterpreting saved cost/rate numbers after unit changes.
    if previous is not None:
        if (
            old["currency"] != result["currency"]
            and old["fuel_price"] is not None
            and "fuel_price" not in changes
        ):
            raise ValueError(
                "Currency change requires explicit new fuel price or clearing it"
            )
        if (old["fuel_unit"], old["mpg_convention"]) != (
            result["fuel_unit"],
            result["mpg_convention"],
        ):
            if (
                old["fuel_consumption"] is not None
                and "fuel_consumption" not in changes
            ):
                raise ValueError(
                    "Fuel unit/convention change requires explicit new consumption or clearing it"
                )
            if old["fuel_price"] is not None and "fuel_price" not in changes:
                raise ValueError(
                    "Fuel unit/convention change requires explicit new fuel price or clearing it"
                )
    result["fuel_price"] = decimal_value(result["fuel_price"], 8)
    result["fuel_consumption"] = decimal_value(result["fuel_consumption"], 8)
    return result
