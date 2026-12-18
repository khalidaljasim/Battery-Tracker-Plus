"""Local HA adaptation of APK SOC defaults and five-minute timing.
No tracker writes. Events are one per threshold per low episode, with
a persisted five-minute minimum interval across re-entries. Simultaneous
eligible thresholds are coalesced into one event, lowest threshold first;
this is an explicit HA delivery policy, not a verified APK branch.
Zero is a valid SOC. The negative sentinel is unavailable.
"""

import math


def validate_settings(enabled, thresholds, *, existing=None):
    if (
        type(enabled) is not bool
        or not isinstance(thresholds, (list, tuple))
        or len(thresholds) != 2
    ):
        raise ValueError("Expected enabled and two thresholds")
    if (
        any(type(x) is not int or not 0 <= x <= 100 for x in thresholds)
        or thresholds[0] >= thresholds[1]
    ):
        raise ValueError("Thresholds must be ascending integer percentages")
    if thresholds[1] - thresholds[0] < 20 and list(thresholds) != existing:
        raise ValueError("New thresholds must be at least 20 points apart")
    return {"enabled": enabled, "thresholds": list(thresholds)}


def evaluate(settings, sent, soc, now):
    if (
        not settings["enabled"]
        or type(soc) not in (int, float)
        or not math.isfinite(soc)
        or not 0 <= soc <= 100
        or type(now) not in (int, float)
        or not math.isfinite(now)
        or now < 0
    ):
        return [], dict(sent)
    updated = dict(sent)
    events = []
    for index, threshold in enumerate(settings["thresholds"]):
        key = str(index)
        # Positive timestamp records the last event; negative timestamp means
        # rearmed by recovery. Zero uses a separate sentinel-free encoding.
        previous = updated.get(key)
        if soc > threshold:
            if previous is not None and previous >= 0:
                updated[key] = -previous - 1
            continue
        if previous is not None and previous >= 0:
            continue
        if previous is not None and now - (-previous - 1) <= 300:
            continue
        updated[key] = now
        events.append(
            {
                "threshold_index": index + 1,
                "threshold_percent": threshold,
                "soc_percent": soc,
                "observed_epoch": now,
            }
        )
    if len(events) > 1:
        # Both latches are recorded; expose both crossings in a single event.
        # Ascending settings make the lowest threshold the most urgent.
        return [
            {
                **events[0],
                "coalesced_thresholds_percent": [
                    event["threshold_percent"] for event in events
                ],
            }
        ], updated
    return events, updated
