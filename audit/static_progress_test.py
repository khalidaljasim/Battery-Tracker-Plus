"""Offline regression tests for the static scoring rules."""

import csv
import json
import unittest
from fractions import Fraction

from static_progress import ROOT, score


class Progress(unittest.TestCase):
    def setUp(self):
        self.tasks = json.loads((ROOT / "AUDIT_TASKS.json").read_text())
        self.c = json.loads((ROOT / "COVERAGE.json").read_text())
        with (ROOT / "NAMED_METHODS.tsv").open() as f:
            self.m = list(csv.DictReader(f, delimiter="\t"))
        self.c["static_score_v1"]["signoffs"]["final"] = None

    def value(self):
        return score(self.tasks, self.c, self.m)[0]

    def test_credit_once(self):
        self.m[0]["evidence"] = "open"
        initial = self.value()
        self.m[0]["evidence"] = "ref:MASTER_AUDIT.md"
        self.assertEqual(initial, self.value())
        self.m[0]["evidence"] = "read"
        self.assertEqual(self.value() - initial, Fraction(20, 1394))

    def test_duplicate(self):
        self.m[0] = self.m[1]
        with self.assertRaises(ValueError):
            self.value()

    def test_unrecognized(self):
        self.m[0]["evidence"] = "looked-at"
        with self.assertRaises(ValueError):
            self.value()

    def test_runtime_independent(self):
        before = self.value()
        del self.c["local_release"]
        del self.c["rc5"]
        self.assertEqual(self.value(), before)

    def test_final(self):
        self.m[0]["evidence"] = "open"
        self.c["static_score_v1"]["signoffs"]["final"] = {
            "evidence": "MASTER_AUDIT.md",
            "decision": "test",
            "limitations": "test",
        }
        with self.assertRaisesRegex(ValueError, "Premature"):
            self.value()

    def test_contract(self):
        row = next(t for t in self.tasks if t["id"] == "api-1")
        row["status"] = "partial"
        row.pop("static_disposition", None)
        initial = self.value()
        row["static_disposition"] = {
            "path_review": "test",
            "ha_decision": "test",
            "limitations": "test",
            "evidence": "PHASE_3.md",
        }
        self.assertEqual(self.value() - initial, Fraction(30, 348))
        self.assertEqual(row["status"], "partial")


if __name__ == "__main__":
    unittest.main()
