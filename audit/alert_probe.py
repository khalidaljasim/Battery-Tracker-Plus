"""Compare staged abnormal voltage handling against Lyh0.k 231b5c."""

import runpy
import sys
from pathlib import Path

n = runpy.run_path(
    str(Path(sys.argv[1]) / "custom_components/bm7/advanced_toolkit/notifications.py")
)
cfg = n["settings"](abnormal_enabled=True)
mismatches = []
for v in (5.99, 6, 6.01, 17.99, 18, 18.01):
    for status in (0, 1, 2):
        for elapsed in (32400, 32401):
            event = {"status_raw": status, "voltage_v": v, "timestamp_raw": 12}
            got, _ = n["abnormal"](cfg, {"abnormal_epoch": 1}, event, elapsed + 1)
            if bool(got) != (status == 2 and 6 <= v <= 18 and elapsed > 32400):
                mismatches.append((v, status, elapsed))
print("36 comparisons, mismatched (volts,status,elapsed)", mismatches)
sys.exit(int(bool(mismatches)))
