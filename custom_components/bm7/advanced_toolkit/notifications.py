"""APK 1.4.4 Lyh0.k notification conditions, local HA delivery adaptation.

Abnormal: crank status 2, 6 <= voltage <= 18, strict elapsed interval.
Daily: known status 0/1/2, SOC >= 0, strict elapsed interval.
Intervals 1,3,6,9,12,24 hours; APK default index 3. HA opt-in.
No cloud push or physical health certification. Optional scheduled crank reads
are an HA adaptation, not a new APK command.
"""

import math

INTERVALS = (1, 3, 6, 9, 12, 24)
DEFAULTS = {
    "daily_enabled": False,
    "daily_hours": 9,
    "abnormal_enabled": False,
    "abnormal_hours": 9,
    "scheduled_crank_enabled": False,
}
# APK Lyh0.k and BM7RealTimeState use the same wire status.
STATUS = {0: "normal", 1: "low", 2: "charging"}


def settings(
    daily_enabled=False,
    daily_hours=9,
    abnormal_enabled=False,
    abnormal_hours=9,
    scheduled_crank_enabled=False,
):
    if any(
        type(x) is not bool
        for x in (daily_enabled, abnormal_enabled, scheduled_crank_enabled)
    ):
        raise ValueError("Notification switches must be boolean")
    if any(
        type(x) is not int or x not in INTERVALS for x in (daily_hours, abnormal_hours)
    ):
        raise ValueError("Unsupported notification interval")
    if scheduled_crank_enabled and not abnormal_enabled:
        raise ValueError("Scheduled crank reads require abnormal notifications enabled")
    return dict(
        daily_enabled=daily_enabled,
        daily_hours=daily_hours,
        abnormal_enabled=abnormal_enabled,
        abnormal_hours=abnormal_hours,
        scheduled_crank_enabled=scheduled_crank_enabled,
    )


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def restore_state(raw):
    if not isinstance(raw, dict):
        return {}
    result = {
        k: v
        for k, v in raw.items()
        if k in ("daily_epoch", "abnormal_epoch") and finite(v) and 0 <= v < 1e12
    }
    event = raw.get("crank_timestamp_raw")
    if type(event) is int and 0 < event <= 0xFFFFFFFF:
        result["crank_timestamp_raw"] = event
    return result


def due(state, key, now, hours):
    last = state.get(key)
    return last is None or now - last > hours * 3600


def periodic(cfg, state, soc, status, voltage, now, *, soc_alarm=False):
    state = dict(state)
    if (
        not cfg["daily_enabled"]
        or soc_alarm
        or not finite(now)
        or now < 0
        or not finite(soc)
        or not 0 <= soc <= 100
        or type(status) is not int
        or status not in STATUS
        or not due(state, "daily_epoch", now, cfg["daily_hours"])
    ):
        return [], state
    state["daily_epoch"] = now
    return [
        {
            "kind": "periodic_battery_update",
            "soc_percent": soc,
            "status_raw": status,
            "status_candidate": STATUS[status],
            "voltage_v": voltage if finite(voltage) and voltage > 0 else None,
            "observed_epoch": now,
        }
    ], state


def abnormal(cfg, state, decoded, now):
    state = dict(state)
    if (
        not cfg["abnormal_enabled"]
        or not isinstance(decoded, dict)
        or not finite(now)
        or now < 0
    ):
        return [], state
    status, voltage, stamp = (
        decoded.get(k) for k in ("status_raw", "voltage_v", "timestamp_raw")
    )
    if (
        type(status) is not int
        or status != 2
        or not finite(voltage)
        or not 6 <= voltage <= 18
        or type(stamp) is not int
        or not 0 < stamp <= 0xFFFFFFFF
        or stamp <= state.get("crank_timestamp_raw", 0)
    ):
        return [], state
    # A captured event is processed once even if it was suppressed by interval.
    # Raw device time is only an ordering candidate, not an absolute clock assertion.
    state["crank_timestamp_raw"] = stamp
    if not due(state, "abnormal_epoch", now, cfg["abnormal_hours"]):
        return [], state
    state["abnormal_epoch"] = now
    return [
        {
            "kind": "abnormal_cranking_candidate",
            "status_raw": status,
            "voltage_v": voltage,
            "crank_timestamp_raw": stamp,
            "observed_epoch": now,
            "hardware_validated": False,
        }
    ], state
