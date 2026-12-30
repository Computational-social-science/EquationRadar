"""Synthetic checks through the public fit/predict operator."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import math
import statistics
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bench_harness import route, route_profiles


class RouteTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = self.root / "input.csv"
        self.dataset(self.data)

    @staticmethod
    def dataset(path, poison_holdout=False):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["x", "z", "y", "g", "note"])
            for x in range(1, 23):
                y = 2 * x + 1
                if poison_holdout and x >= 18:
                    y += 140
                z = 400 + x if poison_holdout and x >= 18 else x * x
                writer.writerows((x, z, y, f"g{x}", "metadata") for _ in range(x % 3 + 1))

    @staticmethod
    def read(directory, filename):
        return json.loads((directory / filename).read_text(encoding="utf-8"))

    @staticmethod
    def trials(directory):
        return [json.loads(line) for line in (directory / "trials.jsonl").read_text(encoding="utf-8").splitlines()]

    def fit(self, label, solver, **kwargs):
        return route.fit(
            kwargs.pop("data", self.data), target="y", features=kwargs.pop("features", ("x", "z")),
            out=self.root / label, methods=kwargs.pop("methods", ("linear",)),
            seed=123, solver=solver, **kwargs,
        )

    def test_fixed_folds_and_holdout_poisoning(self):
        calls = {}
        alternate_data = self.root / "perturbed.csv"
        self.dataset(alternate_data, True)
        rules = {
            "domain": {"x0": [1, 22], "x1": [1, 600]},
            "monotone": {"x0": "increasing"}, "required": ["x0"],
        }

        for label, source in (("original", self.data), ("poisoned", alternate_data)):
            directory = self.root / label
            calls[label] = []

            def solver(method, features, targets, seed, timeout, *, label=label, directory=directory):
                self.assertEqual(list(features), ["x0", "x1"])
                self.assertLessEqual(max(features["x0"]), 17)
                self.assertEqual(targets, [2 * x + 1 for x in features["x0"]])
                calls[label].append((method, features, targets, seed, timeout))
                if seed == 126:
                    self.assertTrue((directory / "decision.json").is_file())
                    self.assertFalse((directory / "model.json").exists())
                return {"status": "ok", "formula": "2*x0+1" if method == "linear" else "x0+1"}

            score = route._holdout

            def check_freeze(*args, directory=directory, score=score):
                self.assertEqual(self.read(directory, "model.json")["formula"], "2*x0+1")
                return score(*args)

            with patch.object(route, "_holdout", side_effect=check_freeze) as holdout:
                actual = self.fit(
                    label, solver, data=source, group="g", holdout_high="x", rules=rules,
                    methods=("linear", "quadratic"),
                )
                self.assertEqual(holdout.call_count, 1)
            self.assertEqual(actual, self.read(directory, "result.json"))
            self.assertEqual(actual["status"], "scored")
            self.assertEqual(actual["decision_status"], "constrained")
            self.assertEqual(actual["method"], "linear")
            self.assertEqual(actual["holdout"]["groups"], 5)
            self.assertEqual(actual["holdout"]["group_balanced_rmse"], 0 if label == "original" else 140)
            self.assertEqual(actual["holdout"]["beats_baseline"], True)

        self.assertEqual(calls["original"], calls["poisoned"])
        first = self.root / "original"
        second = self.root / "poisoned"
        self.assertEqual(self.read(first, "decision.json"), self.read(second, "decision.json"))
        linear, quadratic = calls["original"][:3], calls["original"][3:6]
        for a, b in zip(linear, quadratic):
            self.assertEqual(a[1:], b[1:])
        split = self.read(first, "split.json")
        self.assertNotEqual(split["input_sha256"], self.read(second, "split.json")["input_sha256"])
        names = {group["id"]: group["key"] for group in split["groups"]}
        self.assertEqual({names[i] for i in split["holdout_group_ids"]}, {f"g{i}" for i in range(18, 23)})
        cv = split["validation_group_ids"]
        self.assertEqual(len({group for fold in cv for group in fold}), sum(map(len, cv)))
        self.assertTrue(set().union(*map(set, cv)).isdisjoint(split["holdout_group_ids"]))
        self.assertEqual(len(self.trials(first)), 7)

    def test_attempts_and_metrics_from_unequal_groups(self):
        def solver(method, features, targets, seed, timeout):
            if method == "quadratic" and seed == 124:
                raise TimeoutError("synthetic timeout")
            if method == "sparse":
                return {"status": "unavailable", "reason": "synthetic missing dependency"}
            return {"status": "ok", "formula": "2*x0"}

        actual = self.fit("metrics", solver, methods=("linear", "quadratic", "sparse"), holdout_high="x")
        self.assertEqual(actual["status"], "scored")
        directory = self.root / "metrics"
        decision = self.read(directory, "decision.json")
        rows = {row["method"]: row for row in decision["rows"]}
        self.assertEqual(rows["quadratic"]["folds_completed"], 2)
        self.assertEqual(rows["sparse"]["folds_completed"], 0)
        self.assertEqual(rows["quadratic"]["status"], "incomplete")
        self.assertEqual(rows["linear"]["mechanism"], "unassessed")
        self.assertEqual(decision["status"], "provisional")
        ys = [2 * x + 1 for x in range(1, 18)]
        variance = statistics.pvariance(ys)
        self.assertAlmostEqual(decision["development_variance"], variance)
        self.assertAlmostEqual(rows["linear"]["loss"], 1 / variance)
        self.assertEqual(rows["linear"]["se"], 0)
        baseline_by_group = {}
        for fold in decision["baseline_folds"]:
            baseline_by_group.update({int(k): v / variance for k, v in fold["validation_group_mse"].items()})
        values = list(baseline_by_group.values())
        self.assertAlmostEqual(decision["baseline"], statistics.mean(values))
        self.assertAlmostEqual(decision["baseline_se"], statistics.stdev(values) / math.sqrt(len(values)))
        attempts = self.trials(directory)
        self.assertEqual(len(attempts), 10)
        self.assertEqual([row["status"] for row in attempts[3:6]], ["ok", "timeout", "ok"])
        self.assertEqual([row["status"] for row in attempts[6:9]], ["unavailable"] * 3)

    def test_abstention_and_refit_failure_do_not_score(self):
        def unavailable(*_):
            return {"status": "unavailable", "reason": "synthetic failure"}

        with patch.object(route, "_holdout", side_effect=AssertionError("holdout opened")):
            self.assertEqual(self.fit("abstain", unavailable)["status"], "abstain")
            self.assertFalse((self.root / "abstain" / "model.json").exists())

            def solver(method, features, targets, seed, timeout):
                formula = "-2*x0-1" if seed == 126 else "2*x0+1"
                return {"status": "ok", "formula": formula}

            rules = {"domain": {"x0": [1, 22], "x1": [1, 500]}, "positive": True}
            result = self.fit("refit_failure", solver, rules=rules, methods=("linear", "quadratic"))
            self.assertEqual(result["status"], "refit_failed")
            self.assertEqual(result["mechanism"]["status"], "failed")
            attempts = self.trials(self.root / "refit_failure")
            self.assertEqual([trial["method"] for trial in attempts if trial["stage"] == "refit"], ["linear"])
            self.assertFalse((self.root / "refit_failure" / "model.json").exists())

    def test_predict_preserves_metadata_checks_domain_and_refuses_overwrite(self):
        rules = {"domain": {"x0": [1, 500], "x1": [1, 22]}, "positive": True}
        def solver(*_):
            return {"status": "ok", "formula": "2*x1+1"}

        self.fit("predict", solver, rules=rules, features=("z", "x"))
        directory = self.root / "predict"
        self.assertEqual(self.read(directory, "model.json")["feature_map"], {"x0": "z", "x1": "x"})
        model = directory / "model.json"
        prediction_data = self.root / "new.csv"
        prediction_data.write_text("note,x,z\npreserve,4,16\n", encoding="utf-8")
        output = self.root / "prediction.csv"
        self.assertEqual(route.predict(prediction_data, model=model, out=output), 1)
        self.assertEqual(output.read_text(), "note,x,z,prediction\npreserve,4,16,9.0\n")
        with self.assertRaises(FileExistsError):
            route.predict(prediction_data, model=model, out=output)
        with self.assertRaises(FileExistsError):
            self.fit("predict", solver)
        for values in ("4,NaN", "23,16", "4,Inf"):
            with self.subTest(values=values):
                prediction_data.write_text(f"x,z\n{values}\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    route.predict(prediction_data, model=model, out=self.root / "invalid.csv")
        self.assertFalse((self.root / "invalid.csv").exists())

    def test_rejects_ambiguous_inputs(self):
        def solver(*_):
            self.fail("invalid input reached solver")

        for arguments in ({"features": ("x", "x")}, {"group": "y"}, {"holdout_high": "y"}):
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                self.fit("bad", solver, **arguments)
        for input_csv in ("x,x,y\n1,2,3\n", "x,z,y\nNaN,1,2\n", "x,z,y\n1,2\n"):
            with self.subTest(input_csv=input_csv):
                self.data.write_text(input_csv, encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.fit("bad", solver)
        self.assertFalse((self.root / "bad").exists())

    @staticmethod
    def command(*arguments):
        return subprocess.run(
            [sys.executable, "-B", "-m", "bench_harness.route", *map(str, arguments)],
            capture_output=True, text=True, check=False, timeout=60,
        )

    def cli_fit(self, directory, *options):
        return [
            "fit", str(self.data), "--target", "y", "--features", "x", "--group", "g",
            "--holdout-high", "x", "--methods", "linear", "--out", str(directory), *options,
        ]

    def test_cli_fit_and_predict(self):
        directory = self.root / "cli"
        run = self.command(*self.cli_fit(directory))
        self.assertEqual(run.returncode, 0, msg=run.stderr + run.stdout)
        self.assertEqual(run.stderr, "")
        payload = json.loads(run.stdout)
        self.assertEqual(payload["status"], "scored")
        self.assertEqual(payload, self.read(directory, "result.json"))
        report = (directory / "report.html").read_text(encoding="utf-8")
        self.assertIn('"run_status":"scored"', report)
        self.assertIn('"within_1pct":' + str(payload["holdout"]["rows"]), report)
        output = self.root / "out.csv"
        result = self.command("predict", self.data, "--model", directory / "model.json", "--out", output)
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        with output.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), sum(x % 3 + 1 for x in range(1, 23)))
        self.assertEqual(rows[0]["note"], "metadata")
        self.assertAlmostEqual(float(rows[-1]["prediction"]), 45.0)
        again = self.command("predict", self.data, "--model", directory / "model.json", "--out", output)
        self.assertEqual(again.returncode, 2)

    def test_cli_fit_generates_abstention_report(self):
        directory = self.root / "abstention"
        rules = self.root / "rules.json"
        constraints = {"domain": {"x0": [1, 22]}, "monotone": {"x0": "decreasing"}}
        rules.write_text(json.dumps(constraints), encoding="utf-8")
        run = self.command(*self.cli_fit(directory, "--rules", str(rules)))
        self.assertEqual(run.returncode, 0, msg=run.stderr + run.stdout)
        self.assertEqual(run.stderr, "")
        payload = json.loads(run.stdout)
        self.assertEqual(payload, self.read(directory, "result.json"))
        self.assertEqual(payload["status"], "abstain")
        report = (directory / "report.html").read_text(encoding="utf-8")
        self.assertIn('"run_status":"abstain"', report)
        self.assertIn('"holdout":null', report)
        self.assertFalse((directory / "model.json").exists())

    def test_cli_fit_preserves_evidence_when_report_rendering_fails(self):
        directory = self.root / "failed-report"
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(route, "run_fit", return_value={"status": "ok", "formula": "2*x0+1"}),
            patch.object(route_profiles, "_report", side_effect=OSError("template unavailable")),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
            self.assertRaises(SystemExit) as error,
        ):
            route._main(self.cli_fit(directory))
        self.assertEqual(error.exception.code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("report generation failed: template unavailable", stderr.getvalue())
        self.assertEqual(self.read(directory, "result.json")["status"], "scored")
        self.assertEqual(self.read(directory, "model.json")["formula"], "2*x0+1")
        self.assertFalse((directory / "report.html").exists())


if __name__ == "__main__":
    unittest.main()
