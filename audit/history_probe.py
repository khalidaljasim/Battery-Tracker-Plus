"""Offline comparison with APK_HISTORY_VOLTAGE_ELIGIBILITY_CLOSURE.md."""

import sys
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType

root = Path(sys.argv[1]) / "custom_components/bm7/advanced_toolkit"
package = ModuleType("candidate")
package.__path__ = [str(root)]
sys.modules["candidate"] = package
from candidate import history, protocol, reconcile


def probe(values):
    raw = b"".join(bytes.fromhex(f"{v:03x}32140") for v in values)
    frames = [
        history.HISTORY_HEADER + len(values).to_bytes(2, "big"),
        raw + history.END,
    ]
    capture = {
        "requested_records": len(values),
        "outcome": "end_marker_candidate",
        "frames_hex": [protocol.encrypt_command(f).hex() for f in frames],
    }
    result = reconcile.merge_ordinary(
        {},
        capture,
        datetime(2025, 1, 1, tzinfo=UTC),
        reference_source="synthetic",
    )
    actual = [int(r["raw_hex"][:3], 16) for r in result["records"].values()]
    expected = [v for v in values if v > 300]
    print(values, "stored", actual, "reported APK", expected)
    return actual == expected


if __name__ == "__main__":
    sys.exit(
        int(not all([probe(x) for x in [[0], [299], [300], [301], [301, 300, 302]]]))  # noqa: C419
    )
