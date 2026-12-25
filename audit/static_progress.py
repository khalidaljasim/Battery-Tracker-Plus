"""Version 1 static audit score. Read committed ledgers only, never the APK."""

import csv
import hashlib
import json
import re
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).parent
DIRECT = {"read", "write", "static-read", "object-init", "redraw", "empty", "clear"}
TRACED = {"model", "dao", "time", "address", "gauge", "layout", "application", "curve"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


def score(tasks, coverage, methods):
    rubric = coverage["static_score_v1"]
    rows = {t["id"]: t for t in tasks}
    require(len(rows) == len(tasks) == 176, "Review denominator change before scoring")
    final = rows.pop("FINAL")
    source = rows.pop("SOURCE")
    checks = {
        x["id"]
        for value in final.values()
        if isinstance(value, list)
        for x in value
        if isinstance(x, dict)
        and x.get("status") == "verified_static"
        and x.get("evidence")
        and x.get("verified_behaviour")
    }

    def signed(key):
        entry = rubric["signoffs"][key]
        if entry is None:
            return False
        require(
            all(entry.get(k) for k in ("evidence", "decision", "limitations"))
            and (ROOT / entry["evidence"]).is_file(),
            key,
        )
        return True

    baseline = (
        source["status"] == "verified"
        and "P4-INDEX" in checks
        and coverage["saved_scan_errors"] == 0
    )
    segments = [("Source and scope", int(baseline) + signed("outside_scope"), 2, 10)]
    groups = {i for group in coverage["phase3"]["groups"].values() for i in group}
    require(len(groups) == 20 and groups <= rows.keys(), "Service register mismatch")
    trace = {"P10-SERVICE", "P9-PROXY"} <= checks
    points = 0
    for key, t in rows.items():
        require(
            all(
                t.get(k)
                for k in (
                    "verified_behaviour",
                    "evidence",
                    "acceptance",
                    "ha_equivalent",
                )
            ),
            key,
        )
        contract = key in groups and trace and bool(t.get("static_contract"))
        if t["status"] == "verified" and t["relevance"].get("reviewed"):
            points += 2
        elif contract:
            points += 1
            disposition = t.get("static_disposition")
            if disposition:
                require(
                    all(
                        disposition.get(k)
                        for k in (
                            "path_review",
                            "ha_decision",
                            "limitations",
                            "evidence",
                        )
                    )
                    and (ROOT / disposition["evidence"]).is_file(),
                    key,
                )
                points += 1
    segments.append(("Workflow evidence", points, 2 * len(rows), 30))
    seen = set()
    reviewed = 0
    for m in methods:
        key = m["ID"]
        require(key not in seen and re.fullmatch(r"M-classes2?\.dex-\d+", key), key)
        seen.add(key)
        label = m["evidence"]
        if label in DIRECT | TRACED:
            reviewed += 1
        else:
            require(label == "open" or label.startswith("ref:"), label)
    require(
        len(seen) == 1394 and digest(seen) == rubric["named_ids_sha256"],
        "Named method scope changed",
    )
    segments.append(("Named bodies", reviewed, len(seen), 20))
    other = coverage["verified_index_counts"]["linked"] - len(seen)
    require(other == 4982, "Linked method scope changed")
    linked = rubric["other_linked"]
    for key, decision in linked.items():
        require(
            key not in seen
            and re.fullmatch(r"M-classes2?\.dex-\d+", key)
            and decision.get("disposition") in {"reviewed", "justified_exclusion"}
            and decision.get("reason")
            and (ROOT / decision["evidence"]).is_file(),
            key,
        )
    require(len(linked) <= other, "Linked register overflow")
    if len(linked) == other:
        require(
            digest(linked) == rubric["other_ids_sha256"],
            "Other linked IDs do not match saved index",
        )
    segments.append(("Other linked bodies", len(linked), other, 20))
    boundaries = [
        ("resources", {"P4-UI", "P9-UI"}),
        ("dynamic", {"P4-DYNAMIC", "P9-REFLECT", "P9-FIELD-WRITERS"}),
        ("native", {"P4-NATIVE"}),
    ]
    done = sum(int(ids <= checks) + signed(key) for key, ids in boundaries)
    segments.append(("Resources, dynamic and native", done, 6, 15))
    ready = all(n == d for _, n, d, _ in segments)
    closed = signed("final")
    require(not closed or ready, "Premature final signoff")
    segments.append(("Final reconciliation", int(closed), 1, 5))
    total = sum(Fraction(n * w, d) for _, n, d, w in segments)
    return total, segments


def display(tasks, coverage):
    with (ROOT / "NAMED_METHODS.tsv").open() as f:
        total, segments = score(
            tasks, coverage, list(csv.DictReader(f, delimiter="\t"))
        )
    print(
        "Static APK checklist v1",
        f"{float(total):.3f}%",
        "complete" if total == 100 else "open",
    )
    for label, n, d, w in segments:
        ratio = "unmeasured" if label == "Other linked bodies" and not n else f"{n}/{d}"
        print(f"  {label} {ratio} ({float(Fraction(n * w, d)):.3f}/{w} points)")


if __name__ == "__main__":
    display(
        *(
            json.loads((ROOT / name).read_text())
            for name in ("AUDIT_TASKS.json", "COVERAGE.json")
        )
    )
