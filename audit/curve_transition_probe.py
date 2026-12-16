"""Exercise offline candidate transitions without loading Home Assistant."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "custom_components/bm7"))
from advanced_toolkit.app_profile import profile_settings

failures = []
for kind, custom, standard in [(1, 3, 1), (1, 3, 2), (2, 2, 1)]:
    args = {"nominal_voltage": 12, "battery_type": kind, "soc_type": 1, "scene": 1}
    saved = profile_settings(None, lead_type=custom, **args)
    curve = list(saved["effective_curve_v"])
    curve[0] = 13.25
    before = profile_settings(saved, lead_type=custom, curve=curve, **args)
    regular = profile_settings(before, lead_type=standard, **args)
    again = profile_settings(regular, lead_type=custom, **args)
    if regular["stored_curve_v"] is not None or again["effective_curve_v"] == curve:
        failures.append((kind, custom, standard))
    reset = profile_settings(before, lead_type=custom, reset_curve=True, **args)
    assert (
        reset["stored_curve_v"] is None
        and reset["effective_curve_v"] == saved["effective_curve_v"]
    )
    changed = profile_settings(
        before, lead_type=custom, **{**args, "nominal_voltage": 6}
    )
    assert changed["stored_curve_v"] is None
print("Explicit reset and voltage change passed for all three paths")
if failures:
    sys.exit(
        f"Prior custom curve survives regular/AGM selection (type, from, to): {failures}"
    )
