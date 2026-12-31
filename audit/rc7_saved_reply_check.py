"""Read an existing bm7.advanced.* JSON store offline. Output only fixed labels."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/bm7"))
from advanced_toolkit.report import replay


def classify(record, kind):
    if not record:
        return "missing"
    try:
        cap = record["capture"]
        if (record.get("session_error") or record.get("decode_error") or
                cap["kind"] != kind or cap.get("transport_error") or
                cap.get("notification_cleanup_error") or cap["invalid_frames"]):
            return "indeterminate"
        result = replay(cap)
        outcome = result["reconstructed_outcome"]
        if cap["outcome"] != outcome or result["capture"]["invalid_frames"]:
            return "indeterminate"
        if kind == "version" and outcome == "response_candidate":
            frame = bytes.fromhex(result["decoded"]["version_response_raw_hex"])
            return "flag_zero" if frame[5] == 0 else "flag_nonzero"
        if kind == "cranking":
            if outcome == "no_data_candidate":
                return "empty_header"
            if outcome == "end_marker_candidate":
                return "end_marker_candidate"
    except (KeyError, ValueError, TypeError, AttributeError, IndexError, OverflowError):
        pass
    return "indeterminate"


def check(store):
    data = store.get("data", store)
    return {field: classify(data.get(section, {}).get(kind), kind)
            for field, section, kind in (
                ("cached_version", "last_candidate", "version"),
                ("latest_version", "latest", "version"),
                ("latest_crank", "latest", "cranking"))}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply one offline store file")
    try:
        print(json.dumps(check(json.loads(Path(sys.argv[1]).read_bytes()))))
    except (OSError, ValueError, TypeError, AttributeError):
        raise SystemExit("Cannot read this store") from None
