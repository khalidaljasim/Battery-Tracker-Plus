"""Validate the scope and evidence boundaries of the Phase 5 ledger."""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent


def verify(rows, coverage):
    by_id = {row["id"]: row for row in rows}
    summary = coverage["phase5_relevance"]
    assert len(rows) == len(by_id) == summary["workflow_rows"]
    groups = coverage["phase3"]["groups"]
    pending = {key: name for name, keys in groups.items() for key in keys}
    assert len(pending) == sum(map(len, groups.values()))
    assert set(pending) == set(coverage["partial_tasks"])
    decisions = Counter()
    reviewed = set()
    for key, row in by_id.items():
        r = row["relevance"]
        decision = r["decision"]
        decisions[decision] += 1
        if key in pending:
            assert row["status"] == "partial" and r["reviewed"] is False
            assert decision == "unresolved" and r["boundary"] == pending[key]
            assert r["missing"] and r["missing"] == row["uncertainties"]
            continue
        if key == "FINAL":
            assert row["status"] == "pending" and r["reviewed"] is False
            assert decision == "pending_gate" and r["missing"]
            continue
        assert row["status"] == "verified" and r["reviewed"] is True, key
        assert decision in (
            {"evidence_only"} if key == "SOURCE" else {"adapt", "defer"}
        )
        assert all(
            row[field]
            for field in (
                "apk_reference",
                "verified_behaviour",
                "evidence",
                "ha_equivalent",
            )
        )
        assert r["io"].strip() and r["value"].strip()
        for link in r.get("related", []):
            assert link != key and by_id[link]["status"] == "verified", (key, link)
        reviewed.add(key)
    assert reviewed == set(coverage["verified_tasks"])
    assert len(reviewed) == summary["reviewed"]
    assert decisions == summary["decisions"]
    assert summary["method_fraction"] is None
    assert not coverage["gate"] and not coverage["local_release"]["ready"]
    return dict(decisions)


if __name__ == "__main__":
    print(
        verify(
            json.loads((ROOT / "AUDIT_TASKS.json").read_text()),
            json.loads((ROOT / "COVERAGE.json").read_text()),
        )
    )
