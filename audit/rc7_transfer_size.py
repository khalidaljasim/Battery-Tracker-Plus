"""Synthetic maximum-size replay, never a live request or a scheduling change."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7"))
from advanced_toolkit.capture import Capture
from advanced_toolkit.protocol import encrypt_command
from advanced_toolkit.sync import ordinary_history_span


def check(count):
    capture = Capture("history", requested_records=count)
    capture.feed(encrypt_command(bytes.fromhex("d15505") + count.to_bytes(2, "big")))
    sample = bytes.fromhex("50032140")
    packet = encrypt_command(sample * 4)
    for i in range(count // 4):
        capture.feed(packet, i + 1)
    capture.feed(encrypt_command(bytes.fromhex("fffefe")), count // 4 + 1)
    snapshot = capture.export()
    assert capture.outcome == "end_marker_candidate"
    assert ordinary_history_span(snapshot) == sample * count
    print(count, "records,", len(capture.frames), "notifications,",
          sum(map(len, capture.frames)), "bytes,",
          len(json.dumps(snapshot, separators=(",", ":"))), "serialized bytes")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    for count in (60, 51840):
        check(count)
