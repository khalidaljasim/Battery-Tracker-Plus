"""Check event ordering independently of the reconstructed Device model."""

import json
import sys
from collections import Counter
from pathlib import Path

from vendor_dispatch_probe import Code


def check(root):
    d = Code(root, "classes.dex")
    # Verify both the empty return to live and the positive parser route.
    dispatch = 0x19A258
    assert d.string(d.ins(dispatch, 0x493)[1]) == "FF"
    assert d.ins(dispatch, 0x499) == (0xF38, 0x28)
    assert d.field(d.ins(dispatch, 0x4B7)[1])[2] == "CMD_REAL_DATA"
    d.call(dispatch, 0x4BC, "rx", "f")
    d.call(dispatch, 0x229, "bg", "c")
    d.call(0x1C4080, 0xB9, "com/dc/bm7_tracker/db/dao/CrankDao", "replace")
    d.call(0x1C4080, 0xC8, "yh0", "k")
    d.call(0x1C4080, 0xD6, "i40", "e")
    assert d.field(d.ins(0x1C5F70, 0x1D3)[1])[2] == "CMD_START_DATA"
    for i, name in zip(
        (0x293664, 0x293968, 0x293C38), ("FIRST", "SECOND", "THREE"), strict=True
    ):
        assert d.field(d.ins(i, 15)[1])[2] == "CMD_CHARGE_TEST_" + name
        d.call(i, 18, "rx", "g")
    directory = Path(__file__).parent
    ledger = json.loads((directory / "AUDIT_TASKS.json").read_text())
    coverage = json.loads((directory / "COVERAGE.json").read_text())
    groups = Counter()
    mapping = (directory / "RC7_GATE.md").read_text()
    for row in ledger:
        rel = row.get("relevance", {})
        if rel.get("decision") == "adapt":
            group = rel["rc3_comparison"].split("#")[1]
            section = mapping.split("### [" + group + "]", 1)[1].split("\n#", 1)[0]
            assert row["id"] in section.replace(",", " ").split()
            assert all(
                row[k]
                for k in (
                    "evidence",
                    "verified_behaviour",
                    "ha_equivalent",
                    "acceptance",
                )
            )
            groups[group] += 1
    assert groups == coverage["phase6_reconciliation"]["primary_rows_by_group"]
    print("PASS Android event order and crosswalk", sum(groups.values()), len(groups))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    check(Path(sys.argv[1]))
