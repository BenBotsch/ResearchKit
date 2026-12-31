"""Checks for the reference experiment, the study plan and the local store."""

import json
import re
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "examples" / "reference_experiment"))

import demo  # noqa: E402
from bb_contracts import Reference, digest_of  # noqa: E402


class ReferenceExperimentTest(unittest.TestCase):
    def test_missing_pair_blocks_the_comparison(self) -> None:
        row = {"id": "a", "group": "a", "hit": 1}
        with self.assertRaisesRegex(ValueError, "unpaired"):
            demo.compare([row], [{**row, "id": "b"}])

    def test_comparison_is_deterministic(self) -> None:
        left = [{"id": str(i), "group": str(i), "hit": 0} for i in range(4)]
        right = [{**row, "hit": i % 2} for i, row in enumerate(left)]
        first = demo.compare(left, right)
        self.assertEqual(first, demo.compare(left, right))
        self.assertEqual(first["macro_delta"], 0.5)

    def test_contract_digest_matches_the_reference_experiment(self) -> None:
        rows = [{"id": "a1", "group": "a", "status": "abstain", "value": None, "hit": 0}]
        self.assertEqual(str(digest_of(rows)), demo.digest(rows))


class FilesTest(unittest.TestCase):
    def test_study_plan_uses_versioned_references(self) -> None:
        plan = json.loads((ROOT / "schemas/examples/study-plan.json").read_text(encoding="utf-8"))
        for key in ("protocol", "dataset", "split", "primary"):
            self.assertEqual(str(Reference.parse(plan[key])), plan[key])

    def test_metric_pattern_still_rejects_digits(self) -> None:
        """Documents the open point of RK-01-06 until it is decided."""
        path = ROOT / "schemas/v1/metric_result.schema.json"
        pattern = json.loads(path.read_text(encoding="utf-8"))["properties"]["metric"]["pattern"]
        self.assertTrue(re.search(pattern, "recall@1"))
        self.assertFalse(re.search(pattern, "ndcg10@1"))


class LocalStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(
            (ROOT / "docs/architecture/local-store.sql").read_text(encoding="utf-8")
        )
        self.db.execute("INSERT INTO runs VALUES ('r1','s','p','d','c',17,1,'Running')")

    def insert(self, *values: object) -> None:
        self.db.execute("INSERT INTO predictions VALUES (?,?,?,?,?,?)", values)

    def test_valid_rows_are_stored(self) -> None:
        self.insert("r1", "a", "g", "ok", '"old"', None)
        self.insert("r1", "b", "g", "abstain", None, "unknown_date")

    def test_invalid_rows_are_rejected(self) -> None:
        for row in (
            ("r1", "a", "g", "abstain", None, None),
            ("r1", "a", "g", "ok", None, None),
            ("r2", "a", "g", "ok", "1", None),
        ):
            with self.subTest(row=row), self.assertRaises(sqlite3.IntegrityError):
                self.insert(*row)


if __name__ == "__main__":
    unittest.main()
