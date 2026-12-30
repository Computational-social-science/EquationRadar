"""Frozen public assertions for the two released routing demonstrations."""

from __future__ import annotations

import json
import math
from pathlib import Path
import unittest

from bench_harness.metrics import parse_expression, symbolic_recovery
from scripts.build_digest import routing_profiles


ROOT = Path(__file__).resolve().parents[1]
ROUTES = ROOT / "data" / "routes"
METHODS = {
    "linear", "quadratic", "sparse", "power", "exponential", "reciprocal",
    "pysr", "operon", "aifeynman",
}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _trials(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class ReleasedProfilesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = {
            profile["id"]: profile
            for profile in json.loads(routing_profiles())["datasets"]
        }

    def test_both_dossiers_have_nine_methods_three_folds_and_one_refit(self):
        self.assertEqual(set(self.profiles), {"chwirut1", "interaction"})
        for name, profile in self.profiles.items():
            with self.subTest(dataset=name):
                self.assertEqual(profile["folds"], 3)
                self.assertEqual({row["id"] for row in profile["methods"]}, METHODS)
                self.assertTrue(all(row["valid_folds"] == 3 for row in profile["methods"]))
                records = _trials(ROUTES / name / "trials.jsonl")
                validation = [record for record in records if record["stage"] == "validation"]
                refits = [record for record in records if record["stage"] == "refit"]
                self.assertEqual(len(validation), 9 * 3)
                self.assertEqual({record["method"] for record in validation}, METHODS)
                self.assertEqual({record["fold"] for record in validation}, {0, 1, 2})
                self.assertEqual(len(refits), 1)
                self.assertEqual(refits[0]["method"], profile["method"])

    def test_chwirut1_selection_and_holdout_scores(self):
        profile = self.profiles["chwirut1"]
        decisions = _json(ROUTES / "chwirut1" / "decision.json")
        rows = {row["id"]: row for row in profile["methods"]}
        self.assertEqual(profile["method"], "operon")
        self.assertEqual(profile["best_predictor"], "pysr")
        self.assertEqual(decisions["eligible"], ["operon"])
        self.assertLess(rows["pysr"]["loss"], rows["operon"]["loss"])

        pysr_auc = math.fsum(max(0.0, 1.0 - error) for error in rows["pysr"]["errors"]) / len(
            rows["pysr"]["errors"]
        )
        operon_auc = math.fsum(max(0.0, 1.0 - error) for error in rows["operon"]["errors"]) / len(
            rows["operon"]["errors"]
        )
        self.assertLess(pysr_auc, operon_auc)
        self.assertAlmostEqual(pysr_auc, rows["pysr"]["axes"][0], places=14)
        self.assertAlmostEqual(operon_auc, rows["operon"]["axes"][0], places=14)

        self.assertEqual((profile["holdout_groups"], profile["holdout"]["rows"]), (5, 34))
        self.assertEqual(profile["holdout"]["within_1pct"], 0)
        self.assertEqual(profile["holdout"]["within_10pct"], 16)
        self.assertAlmostEqual(profile["holdout"]["row_nmse"], 1.06536, places=5)
        self.assertAlmostEqual(profile["holdout"]["rmse"], 1.751425, places=6)

    def test_interaction_exact_recovery_swap_coverage_and_test_scores(self):
        profile = self.profiles["interaction"]
        rows = {row["id"]: row for row in profile["methods"]}
        for method in ("aifeynman", "pysr"):
            self.assertEqual(rows[method]["loss"], 0)
            self.assertEqual(rows[method]["valid_folds"], 3)

        target = parse_expression("2*x0*x1", ("x0", "x1"))
        attempts = _trials(ROUTES / "interaction" / "trials.jsonl")
        equivalent = [record for record in attempts
                      if record["stage"] == "validation" and record["method"] in {"aifeynman", "pysr"}]
        equivalent += [record for record in attempts
                       if record["stage"] == "refit" and record["method"] == "aifeynman"]
        self.assertEqual(len(equivalent), 7)
        for record in equivalent:
            with self.subTest(stage=record["stage"], method=record["method"], fold=record["fold"]):
                candidate = parse_expression(record["formula"], ("x0", "x1"))
                self.assertEqual(symbolic_recovery(candidate, target).status, "confirmed")

        self.assertEqual(rows["aifeynman"]["instability"], 0)
        self.assertAlmostEqual(rows["pysr"]["instability"], 0.20, places=12)

        split = _json(ROUTES / "interaction" / "split.json")
        groups = {record["id"]: tuple(record["key"]) for record in split["groups"]}
        development = set().union(*(set(fold) for fold in split["validation_group_ids"]))
        heldout = set(split["holdout_group_ids"])
        development_pairs = {groups[group] for group in development}
        swapped_covered = sum((groups[group][1], groups[group][0]) in development_pairs for group in heldout)
        self.assertEqual((len(heldout), swapped_covered), (17, 13))

        result = _json(ROUTES / "interaction" / "result.json")
        scores = result["holdout"]["scores"]
        self.assertEqual(scores["total"], 17)
        self.assertEqual(scores["predicted"], 17)
        self.assertEqual(scores["all_points_acc"]["0.01"], 1)
        self.assertEqual(scores["all_points_acc"]["0.1"], 1)
        self.assertEqual(scores["nmse"], 0)


if __name__ == "__main__":
    unittest.main()
