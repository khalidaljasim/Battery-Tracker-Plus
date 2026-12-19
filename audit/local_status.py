"""Count approved acceptance groups separately from the Android audit."""

import json
import subprocess
from collections import Counter
from pathlib import Path

root = Path(__file__).parent
tasks = json.loads((root / "AUDIT_TASKS.json").read_text())
coverage = json.loads((root / "COVERAGE.json").read_text())
local = coverage["local_release"]
groups = local["groups"]
assert len({t["id"] for t in tasks}) == len(tasks)
assert {t["status"] for t in tasks} <= {"verified", "partial", "pending"}
for status in ("verified", "partial"):
    assert [t["id"] for t in tasks if t["status"] == status] == coverage[
        status + "_tasks"
    ]
for field in ("reconciled", "implemented"):
    assert len(set(local[field])) == len(local[field])
assert set(local["reconciled"]) <= set(groups)
assert set(local["implemented"]) <= set(local["reconciled"])
for name, refs in groups.items():
    assert refs and set(refs) <= {
        t["id"] for t in tasks if name in t.get("local_groups", [])
    }
print("APK", Counter(t["status"] for t in tasks))
for field in ("reconciled", "implemented"):
    print(field, len(set(local[field])), "/", len(groups))
for field in ("open_defects", "acceptance", "hardware", "ready", "next_task"):
    print(field, local[field])
assessed = [t for t in tasks if t.get("relevance", {}).get("reviewed")]
for t in assessed:
    assert all(t.get(k) for k in ("verified_behaviour", "evidence", "ha_equivalent"))
    assert all(t["relevance"].get(k) for k in ("decision", "value", "io"))
print(
    "Relevance decisions",
    len(assessed),
    "/",
    len(tasks),
    "workflow rows, method total unknown",
)

phase = local["phase_5"]
if (root.parent / ".git").exists():
    tree = subprocess.check_output(
        ["git", "rev-parse", "HEAD:custom_components/bm7"], cwd=root.parent, text=True
    ).strip()
    if tree != phase["tested_component_tree"]:
        print("Component changed since the last Phase 5 rehearsal")
        assert not local["ready"]
remaining = set(groups) - set(local["implemented"])
assert set(phase["blocked_groups"]) == remaining
if remaining or local["open_defects"] or phase["candidate"] == "held":
    assert not local["ready"]
print(
    "Phase 5 offline review", phase["offline_review"], "candidate", phase["candidate"]
)
