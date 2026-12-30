"""Offline controls for the training-only EquationRadar solver dispatcher."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from bench_harness.metrics import evaluate, parse_expression
from bench_harness.route_solvers import METHODS, run_fit


class DispatchTests(unittest.TestCase):
    def test_fixed_portfolio(self):
        self.assertEqual(
            METHODS,
            ("linear", "quadratic", "sparse", "power", "exponential", "reciprocal", "pysr", "operon", "aifeynman"),
        )

    def test_invalid_input_is_rejected_before_dispatch(self):
        cases = (
            ("nonexistent", {"x0": [1]}, [1], 1, 1),
            ("linear", {"x1": [1]}, [1], 1, 1),
            ("linear", {"x0": [float("inf")]}, [1], 1, 1),
            ("linear", {"x0": [1]}, [float("nan")], 1, 1),
            ("linear", {"x0": [1], "x1": []}, [1], 1, 1),
            ("linear", {"x0": [1]}, [1], 1, float("inf")),
        )
        with patch("bench_harness.route_solvers._launch") as launch:
            for args in cases:
                with self.subTest(args=args):
                    self.assertEqual(run_fit(*args)["status"], "unsupported")
            launch.assert_not_called()

    def test_native_configuration_is_required_and_paths_are_checked(self):
        with patch.dict(os.environ, {"EQUATIONRADAR_RUNTIMES": ""}):
            for method in METHODS[-3:]:
                with self.subTest(method=method):
                    self.assertEqual(run_fit(method, {"x0": [1]}, [1], 1, 5)["status"], "unavailable")
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / "runtime.json"
            config.write_text(json.dumps({"pysr": {"python": str(Path(temp) / "missing")}}), encoding="utf-8")
            with patch.dict(os.environ, {"EQUATIONRADAR_RUNTIMES": str(config)}):
                self.assertEqual(run_fit("pysr", {"x0": [1]}, [1], 1, 5)["status"], "unavailable")

    def test_formula_syntax_and_finite_training_arithmetic(self):
        for formula in ("__import__('os')", "unknown*x0", "1/(x0-1)", "1e999", "x0 # hidden"):
            with self.subTest(formula=formula):
                with patch("bench_harness.route_solvers._launch", return_value={"status": "ok", "formula": formula}):
                    result = run_fit("linear", {"x0": [1]}, [1], 1, 5)
                self.assertEqual(result["status"], "failed")
                self.assertNotIn("formula", result)

    def test_workspace_cleanup_retries_sharing_violation_and_preserves_fit(self):
        error = PermissionError(13, "localized sharing violation")
        error.winerror = 32
        fit = {"status": "ok", "formula": "2*x0", "diagnostics": {"frontier_count": 1}}
        cleanup = tempfile.TemporaryDirectory.cleanup
        calls = []

        def release(workspace):
            calls.append(workspace.name)
            if len(calls) == 1:
                raise error
            cleanup(workspace)

        with patch("bench_harness.route_solvers._run_worker", return_value=fit):
            with patch.object(tempfile.TemporaryDirectory, "cleanup", release):
                result = run_fit("linear", {"x0": [1]}, [2], 1, 5)
        self.assertEqual(len(calls), 2)
        self.assertFalse(Path(calls[0]).exists())
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["diagnostics"], {"frontier_count": 1})

    def test_workspace_cleanup_reports_only_safe_error_codes(self):
        error = PermissionError(13, "private workspace path")
        error.winerror = 1234
        fit = {"status": "ok", "formula": "2*x0", "diagnostics": {"frontier_count": 1}}
        cleanup = tempfile.TemporaryDirectory.cleanup

        def report_problem(workspace):
            cleanup(workspace)
            raise error

        with patch("bench_harness.route_solvers._run_worker", return_value=fit):
            with patch.object(tempfile.TemporaryDirectory, "cleanup", report_problem):
                result = run_fit("linear", {"x0": [1]}, [2], 1, 5)
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["diagnostics"]["frontier_count"], 1)
        diagnostic = result["diagnostics"]["workspace_cleanup"]
        self.assertIn("PermissionError, winerror=1234, errno=13", diagnostic)
        self.assertNotIn("private workspace path", diagnostic)


    def _fixture(self, temp, source):
        config = Path(temp) / "runtime.json"
        config.write_text(json.dumps({"operon": {"python": sys.executable}}), encoding="utf-8")
        worker = Path(temp) / "native_fixture.py"
        worker.write_text(source, encoding="utf-8")
        return config, worker

    def test_native_worker_receives_only_training_payload(self):
        source = """
import json
import os
import sys
from pathlib import Path
train, result = map(Path, sys.argv[1:])
payload = json.loads(train.read_text(encoding="utf-8"))
assert payload == {"method": "operon", "features": {"x0": [1]}, "targets": [2], "seed": 3}
assert train.parent == Path.cwd()
assert os.environ["OPENBLAS_NUM_THREADS"] == "1"
assert sys.stdin.read() == ""
result.write_text(json.dumps({
    "status": "ok", "formula": "2*x0", "implementation": "synthetic fixture",
    "diagnostics": {"frontier_count": 1},
}))
"""
        with tempfile.TemporaryDirectory() as temp:
            config, worker = self._fixture(temp, source)
            with patch.dict(os.environ, {"EQUATIONRADAR_RUNTIMES": str(config)}):
                with patch("bench_harness.route_solvers._NATIVE_WORKER", worker):
                    result = run_fit("operon", {"x0": [1]}, [2], 3, 5)
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["implementation"], "synthetic fixture")
        self.assertEqual(result["diagnostics"], {"frontier_count": 1})

    def test_timeout_reaps_owned_process_tree(self):
        source = """
import json
import subprocess
import sys
import time
from pathlib import Path
train, result = map(Path, sys.argv[1:])
directory = Path(__file__).parent
marker = directory / "descendant-survived.txt"
code = "import time; from pathlib import Path; time.sleep(1.2); Path(" + repr(str(marker)) + ").touch()"
child = subprocess.Popen([sys.executable, "-B", "-c", code])
(directory / "started.txt").touch()
child.wait()
result.write_text(json.dumps({"status": "ok", "formula": "x0"}))
"""
        with tempfile.TemporaryDirectory() as temp:
            config, worker = self._fixture(temp, source)
            with patch.dict(os.environ, {"EQUATIONRADAR_RUNTIMES": str(config)}):
                with patch("bench_harness.route_solvers._NATIVE_WORKER", worker):
                    result = run_fit("operon", {"x0": [1]}, [1], 1, 0.8)
            self.assertEqual(result["status"], "timeout", result)
            self.assertLess(result["elapsed_s"], 1.5)
            self.assertTrue((Path(temp) / "started.txt").is_file(), "Fixture did not start within its budget.")
            time.sleep(1.3)
            self.assertFalse((Path(temp) / "descendant-survived.txt").exists())


@unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy is unavailable")
class NumericalFitTests(unittest.TestCase):
    def check_fit(self, method, target, features, unseen):
        names = tuple(features)
        targets = [target(*row) for row in zip(*features.values())]
        result = run_fit(method, features, targets, 1, 5)
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["implementation"], "numpy.linalg.lstsq")
        expression = parse_expression(result["formula"], names)
        for row in unseen:
            self.assertAlmostEqual(evaluate(expression, dict(zip(names, row))), target(*row), places=9)
        return result["formula"]

    def test_affine_and_full_quadratic(self):
        features = {"x0": [1, 2, 3, 1, 2, 3, 1, 2, 3], "x1": [1, 1, 1, 2, 2, 2, 3, 3, 3]}
        unseen = [(0.5, 1.1), (2.1, 3.7)]
        self.check_fit("linear", lambda x, y: -2 + 3 * x + y, features, unseen)
        self.check_fit("quadratic", lambda x, y: 3 + x * x - 4 * x * y + y * y, features, unseen)

    def test_sparse_product_and_domain_transforms(self):
        import math

        features = {"x0": [1, 2, 3, 2, 4, 5, 1], "x1": [1, 3, 2, 4, 1, 3, 5]}
        formula = self.check_fit("sparse", lambda x, y: x * y, features, [(2, 2.5), (0.1, 3.8)])
        self.assertEqual(formula, "(x0*x1)")
        for transform in (lambda x: 1 / x, math.sqrt, math.log, lambda x: x * x):
            with self.subTest(transform=transform):
                self.check_fit(
                    "sparse", lambda x, transform=transform: 3.2 * transform(x) - 1.3,
                    {"x0": [1, 2, 3, 5, 10]}, [(0.55,), (4.3,)],
                )

    def test_power_exponential_and_reciprocal_response(self):
        import math

        features = {"x0": [1, 2, 3, 2, 4, 5, 1], "x1": [1, 3, 2, 4, 1, 3, 5]}
        unseen = [(1.1, 2.5), (3.2, 3.8)]
        self.check_fit("power", lambda x, y: 2.4 * x**0.7 * y**-1.2, features, unseen)
        self.check_fit("exponential", lambda x, y: math.exp(0.7 + x / 3 - y / 4), features, unseen)
        self.check_fit("reciprocal", lambda x, y: 1 / (0.7 + x / 3 - y / 8), features, unseen)

    def test_rank_deficiency_and_invalid_response_domain(self):
        deficient = run_fit("linear", {"x0": [1, 2, 3], "x1": [1, 2, 3]}, [1, 2, 3], 1, 5)
        self.assertEqual(deficient["status"], "unsupported")
        self.assertIn("rank deficient", deficient["reason"])
        for method, targets in (("power", [-1, 2, 3]), ("exponential", [0, 2, 3]), ("reciprocal", [0, 2, 3])):
            with self.subTest(method=method):
                result = run_fit(method, {"x0": [1, 2, 3]}, targets, 1, 5)
                self.assertEqual(result["status"], "unsupported", result)
