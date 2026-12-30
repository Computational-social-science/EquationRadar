"""Planted and deliberately corrupted offline router dossiers."""

from __future__ import annotations

import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bench_harness import route
from scripts.verify_route import verify


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_route.py"


class VerifyRouteTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.data = self.root / "planted.csv"
        self.directory = self.root / "dossier"
        with self.data.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("x", "y", "group"))
            for x in range(1, 11):
                y = 2 * x + 1 + (3 if x == 10 else 0)
                writer.writerows((x, y, f"group-{x}") for _ in range(1 + x % 3))

    @staticmethod
    def solver(method, features, targets, seed, timeout):
        formulas = {"linear": "2*x0+1", "quadratic": "x0+1"}
        return {"status": "ok", "formula": formulas[method]}

    def fit(self, solver=None, *, high="x", group="group"):
        return route.fit(
            self.data, target="y", features=("x",), out=self.directory, group=group,
            holdout_high=high, methods=("linear", "quadratic"), solver=solver or self.solver,
            rules={"domain": {"x0": [1, 10]}, "positive": True},
        )

    def edit(self, name, change):
        path = self.directory / name
        if name.endswith(".jsonl"):
            records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            change(records)
            path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
        else:
            record = json.loads(path.read_text(encoding="utf-8"))
            change(record)
            path.write_text(json.dumps(record), encoding="utf-8")

    def test_planted_cli_from_another_directory(self):
        result = self.fit()
        self.assertEqual(result["method"], "linear")
        self.assertEqual(result["holdout"]["rows"], 3)
        self.assertAlmostEqual(result["holdout"]["group_balanced_rmse"], 3 / math.sqrt(2))
        self.assertNotAlmostEqual(result["holdout"]["group_balanced_rmse"], math.sqrt(6))
        self.edit("split.json", lambda split: split.update(input="portable.csv"))
        completed = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(self.data), str(self.directory)],
            cwd=self.root, capture_output=True, text=True, check=True,
        )
        report = json.loads(completed.stdout)
        self.assertEqual(report["verification"], "passed")
        self.assertEqual(report["chosen_method"], "linear")
        self.assertEqual(report["holdout_groups"], 2)
        self.assertEqual(report["validation_group_mse_records"], 16)

    def test_corrupted_trial_group_mse_fails(self):
        self.fit()

        def damage(trials):
            scores = trials[0]["validation_group_mse"]
            scores[next(iter(scores))] += 0.1

        self.edit("trials.jsonl", damage)
        with self.assertRaisesRegex(ValueError, "validation_group_mse"):
            verify(self.data, self.directory)

    def test_group_mismatch_fails(self):
        self.fit()
        self.edit("split.json", lambda split: split["groups"][0]["rows"].append(5))
        with self.assertRaisesRegex(ValueError, "group membership"):
            verify(self.data, self.directory)

    def test_holdout_leak_fails(self):
        self.fit()

        def leak(split):
            split["validation_group_ids"][0].append(split["holdout_group_ids"][0])

        self.edit("split.json", leak)
        with self.assertRaisesRegex(ValueError, "split membership"):
            verify(self.data, self.directory)

    def test_wrong_holdout_rmse_fails(self):
        self.fit()
        self.edit("result.json", lambda result: result["holdout"].update(group_balanced_rmse=0))
        with self.assertRaisesRegex(ValueError, "holdout group scores"):
            verify(self.data, self.directory)

    def test_default_groups_and_seeded_split(self):
        result = self.fit(high=None, group=None)
        self.assertEqual(result["status"], "scored")
        self.assertEqual(verify(self.data, self.directory)["chosen_method"], "linear")

    def test_abstention_and_unavailable_methods(self):
        result = self.fit(lambda *args: {"status": "unavailable", "reason": "fixture"})
        self.assertEqual(result["status"], "abstain")
        self.assertEqual(verify(self.data, self.directory)["result_status"], "abstain")

    def test_mechanism_failure_does_not_relax_accuracy_ceiling(self):
        def solver(method, features, targets, seed, timeout):
            formula = "2*x0+1-1000*sin(3.141592653589793*x0)**2" if method == "linear" else "x0+1"
            return {"status": "ok", "formula": formula}

        result = self.fit(solver)
        self.assertEqual(result["status"], "abstain")
        decision = json.loads((self.directory / "decision.json").read_text(encoding="utf-8"))
        self.assertEqual(decision["best_predictor"], "linear")
        self.assertIn("mechanism_failed", decision["reasons"]["linear"])
        self.assertIn("above_accuracy_limit", decision["reasons"]["quadratic"])
        self.assertEqual(verify(self.data, self.directory)["result_status"], "abstain")

    def test_refit_failure_and_frozen_artifact_requirement(self):
        def solver(method, features, targets, seed, timeout):
            if seed == 20261233:
                return {"status": "timeout", "reason": "fixture"}
            return self.solver(method, features, targets, seed, timeout)

        result = self.fit(solver)
        self.assertEqual(result["status"], "refit_failed")
        self.assertEqual(verify(self.data, self.directory)["result_status"], "refit_failed")
        (self.directory / "model.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unexpected frozen model"):
            verify(self.data, self.directory)

    def test_raw_csv_digest_fails(self):
        self.fit()
        with self.data.open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaisesRegex(ValueError, "input SHA-256"):
            verify(self.data, self.directory)

    def test_formula_outside_bounded_grammar_fails(self):
        self.fit()

        def replace(trials):
            invalid = "2**(1000000**1000000)"
            trials[0]["formula"] = trials[0]["solver"]["formula"] = invalid

        self.edit("trials.jsonl", replace)
        with self.assertRaisesRegex(ValueError, "validation_group_mse"):
            verify(self.data, self.directory)


if __name__ == "__main__":
    unittest.main()
