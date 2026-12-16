"""Check settings, including APK slider spacing and first-event SOC boundaries."""

import runpy
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "custom_components/bm7/advanced_toolkit"
alarms = runpy.run_path(str(root / "alarms.py"))
notify = runpy.run_path(str(root / "notifications.py"))
settings = notify["settings"]
errors = []
for field in ("abnormal_hours", "daily_hours"):
    for hours in range(26):
        try:
            result = settings(**{field: hours})
        except ValueError:
            assert hours not in (1, 3, 6, 9, 12, 24)
        else:
            assert hours in (1, 3, 6, 9, 12, 24) and result[field] == hours
    assert settings()[field] == 9
print("Both interval selectors passed 52 values and two defaults")
for pair in (
    (0, 20),
    (60, 80),
    (80, 100),
    (60, 79),
    (0, 1),
    (80, 80),
    (81, 80),
    (-1, 80),
    (20, 101),
):
    try:
        alarms["validate_settings"](True, pair)
        ok = True
    except ValueError:
        ok = False
    if ok != (0 <= pair[0] and pair[1] <= 100 and pair[1] - pair[0] >= 20):
        errors.append(("20-point spacing", pair))
cfg = alarms["validate_settings"](True, (60, 80))
for soc in (-1, 0, 1, 59, 60, 61, 79, 80, 81, 100):
    events, _ = alarms["evaluate"](cfg, {}, soc, 400)
    actual = [e["threshold_percent"] for e in events]
    expected = [] if soc < 0 or soc > 80 else [60 if soc <= 60 else 80]
    if actual != expected:
        errors.append(("initial SOC", soc, expected, actual))
print("Differences across nine threshold pairs and ten first alerts", errors)
sys.exit(bool(errors))
