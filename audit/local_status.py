"""Count approved acceptance groups separately from the Android audit."""

import json
import subprocess
from collections import Counter
from pathlib import Path

from static_progress import display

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
display(tasks, coverage)
print("Legacy workflow ledger", Counter(t["status"] for t in tasks))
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
candidate = coverage["rc7_events"]
# Keep the original rehearsal intact and account for each subsequent closure.
closures = candidate["implemented_since_phase5"]
assert set(closures) <= set(local["implemented"])
assert set(closures.values()) <= set(candidate["resolved_offline"])
assert set(phase["blocked_groups"]) == remaining | set(closures)
assert (root / candidate["evidence"]).is_file()
print("Remaining local implementation groups", sorted(remaining))
if remaining or local["open_defects"] or phase["candidate"] == "held":
    assert not local["ready"]
print(
    "Phase 5 offline review", phase["offline_review"], "candidate", phase["candidate"]
)

comparison = coverage["phase6_reconciliation"]
report = (root / comparison["evidence"]).read_text()
links = Counter()
for task in tasks:
    decision = task["relevance"]
    target = decision.get("rc3_comparison")
    if decision["decision"] != "adapt":
        assert target is None
        continue
    document, section = target.split("#")
    assert document == comparison["evidence"]
    assert f"## {section.capitalize()}" in report.splitlines()
    links[section] += 1
assert links == comparison["primary_rows_by_group"]
assert set(links) == set(groups)
assert sum(links.values()) == comparison["adaptations"]
print(
    "Phase 6 RC3 comparisons",
    sum(links.values()),
    "of",
    coverage["phase5_relevance"]["decisions"]["adapt"],
    "adaptations across",
    len(links),
    "local areas (frozen baseline)",
)

checks = coverage["phase7"]["checks"]
assert len(checks) == 10
assert list(checks.values()).count("passed") == candidate["physical_passed"]
assert not set(local["open_defects"]).intersection(candidate["resolved_offline"])
print("RC7 sync", candidate["version"], candidate["commit"][:7], "offline candidate")
if (root.parent / ".git").exists():
    for directory, key in (
        ("custom_components/bm7", "component_tree"),
        ("www/bm7-console", "web_tree"),
    ):
        current = subprocess.check_output(
            ["git", "rev-parse", "HEAD:" + directory], cwd=root.parent, text=True
        ).strip()
        if current != candidate[key]:
            print(directory, "changed since RC7 sync rehearsal")
            assert not local["ready"]

writers = coverage["field_writers"]
baseline = coverage["event_dispatch"]
assert writers["added_fields"] == baseline["remaining_field_sources"]
assert writers["added_sites"] == baseline["remaining_field_sites"]
assert writers["fields"] == baseline["checked_field_sources"] + writers["added_fields"]
print("Reflection writer lookup only:", writers["fields"], "fields covering", writers["sites"], "sites")

named = coverage["named_methods"]
reviewed = named["direct"] + named["workflow_bodies"]
with (root / "NAMED_METHODS.tsv").open() as stream:
    next(stream)
    kinds = Counter(line.strip().split("\t")[2].split(":")[0] for line in stream)
assert kinds["ref"] == named["citation_only"] and kinds["open"] == named["open"]
assert sum(kinds.values()) == named["total"] == reviewed + kinds["ref"] + kinds["open"]
print("Named bodies reviewed", reviewed, "/", named["total"],
      "citation only", kinds["ref"], "open", kinds["open"])
