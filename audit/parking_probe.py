"""Offline comparison of the staged timer with the confirmed expiry path."""

import runpy
import sys
from pathlib import Path

parking = runpy.run_path(
    str(Path(sys.argv[1]) / "custom_components/bm7/advanced_toolkit/parking.py")
)
now = 1700000000
assert parking["PRESETS"] == (30, 45, 60, 120, 180, 240, 360, 480)
for minutes in (9, 1440):
    try:
        parking["create_timer"](minutes, now)
    except ValueError:
        continue
    raise AssertionError(minutes)
different = []
for minutes in (10, *parking["PRESETS"], 1439):
    timer = parking["create_timer"](minutes, now)
    expiry = now + 60 * minutes
    assert parking["restore_timer"](timer) == timer
    assert timer["ends_epoch"] == expiry
    assert parking["status"](timer, expiry - 1)["state"] == "active"
    assert parking["status"](timer, expiry)["state"] == "expired"
    if timer["reminder_epoch"] != expiry:
        different.append((minutes, timer["reminder_epoch"] - expiry))
print(
    "Duration, restore, and expiry state passed for ten timers and both invalid bounds were rejected."
)
if different:
    sys.exit(
        f"Staged reminder differs from Android expiry (minutes, delta seconds): {different}"
    )
