"""Select the first unblocked unfinished task whose dependencies have been verified."""

import json
from graphlib import TopologicalSorter
from pathlib import Path

tasks = json.loads(Path(__file__).with_name("AUDIT_TASKS.json").read_text())
graph = {t["id"]: t["dependencies"] for t in tasks}
if len(graph) != len(tasks) or set(TopologicalSorter(graph).static_order()) != set(
    graph
):
    raise ValueError("Duplicate or unknown task ID")
done = {t["id"] for t in tasks if t["status"] == "verified"}
print(
    next(
        (
            t
            for t in tasks
            if t["id"] not in done
            and not t.get("blocked_on_evidence")
            and done.issuperset(t["dependencies"])
        ),
        json.loads(Path(__file__).with_name("COVERAGE.json").read_text()).get(
            "next_apk_task", "No ready tasks. Review evidence blockers and audit gate."
        ),
    )
)
