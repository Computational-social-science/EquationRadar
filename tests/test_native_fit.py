"""Offline controls for the native worker contract and expression selection."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from bench_harness import native_fit as worker


class NativeSelectionTests(unittest.TestCase):
    def test_fit_only_receives_ordered_training_and_chooses_verified_expression(self):
        native = Mock(return_value=(
            [
                worker.Candidate("x0 + x1", lambda: [30, 40, 50]),
                worker.Candidate("x1 + x0", lambda: [4, 6, 8]),
                worker.Candidate("x0 + x1", lambda: [4, 6, 8]),
                worker.Candidate("x0 + x1 + 0", lambda: [4, 6, 8]),
                worker.Candidate("0", lambda: [0, 0, 0]),
            ],
            {"pyoperon": "stub"},
        ))
        label, version, settings, _ = worker._METHODS["operon"]
        payload = {
            "method": "operon", "features": {"x1": [3, 4, 5], "x0": [1, 2, 3]},
            "targets": [4, 6, 8], "seed": 7,
        }
        with patch.dict(worker._METHODS, {"operon": (label, version, settings, native)}):
            result = worker._fit(payload)

        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(result["formula"], "x0 + x1")
        matrix, targets, names, seed = native.call_args.args
        np.testing.assert_array_equal(matrix, [[1, 3], [2, 4], [3, 5]])
        np.testing.assert_array_equal(targets, [4, 6, 8])
        self.assertEqual(names, ("x0", "x1"))
        self.assertEqual(seed, 7)
        diagnostics = result["diagnostics"]
        self.assertEqual(diagnostics["frontier_count"], 5)
        self.assertEqual(diagnostics["rejected_count"], 1)
        self.assertEqual(diagnostics["rejection_reasons"], {"native_export_mismatch": 1})
        self.assertEqual(diagnostics["max_numeric_export_abs_error"], 42)
        self.assertEqual(diagnostics["selected_numeric_export_abs_error"], 0)
        self.assertEqual(diagnostics["training_mse"], 0)

    def test_rejects_untrusted_formulas_before_native_prediction(self):
        predict = Mock()
        candidates = [
            worker.Candidate("__import__('os').system('echo blocked')", predict),
            worker.Candidate("x1", predict),
            worker.Candidate("1 / (x0 - 1)", predict),
        ]
        diagnostics = {}
        with self.assertRaises(worker.NativeFailure):
            worker._select("pysr", candidates, {"x0": [1, 2]}, [1, 2], diagnostics)
        self.assertEqual(diagnostics["rejected_count"], 3)
        self.assertEqual(diagnostics["rejection_reasons"], {
            "unsupported_formula": 2, "invalid_training_prediction": 1,
        })
        predict.assert_not_called()

    def test_feynman_frontier_maps_constants_and_powers_as_data(self):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "frontier.txt"
            path.write_text("1 2 3 4 5 x0^(3/2) + pi + E + 1E-3\nbad row\n", encoding="utf-8")
            diagnostics = {}
            formula = worker._select(
                "aifeynman", worker._feynman_frontier(path), {"x0": [1, 4]}, [1, 8], diagnostics,
            )
        self.assertEqual(formula, "x0**(3/2) + 3.141592653589793 + 2.718281828459045 + 1E-3")
        self.assertEqual(diagnostics["frontier_count"], 2)
        self.assertEqual(diagnostics["rejected_count"], 1)
        self.assertIsNone(diagnostics["max_numeric_export_abs_error"])

    def test_invalid_native_vectors_fail_candidate_verification(self):
        diagnostics = {}
        candidates = [
            worker.Candidate("x0", lambda: [1.0]),
            worker.Candidate("x0", lambda: [1.0, float("nan")]),
            worker.Candidate("x0"),
        ]
        with self.assertRaises(worker.NativeFailure):
            worker._select("operon", candidates, {"x0": [1, 2]}, [1, 2], diagnostics)
        self.assertEqual(diagnostics["rejection_reasons"], {
            "invalid_native_prediction": 2, "missing_native_prediction": 1,
        })

    def test_standalone_rejects_extra_fields_with_output_outside_launch_cwd(self):
        script = Path(worker.__file__).resolve()
        with tempfile.TemporaryDirectory() as scratch:
            directory = Path(scratch)
            other_cwd = directory / "other"
            other_cwd.mkdir()
            source = directory / "input.json"
            output = directory / "output.json"
            source.write_text(json.dumps({
                "method": "operon", "features": {"x0": [1, 2]}, "targets": [1, 2],
                "seed": 7, "holdout": {},
            }), encoding="utf-8")
            subprocess.run(
                [sys.executable, "-B", str(script), str(source), str(output)], cwd=other_cwd,
                check=True, capture_output=True, timeout=8,
            )
            result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "unsupported")
        self.assertNotIn("formula", result)

    def test_pysr_requires_both_offline_flags(self):
        for flags in ({}, {"JULIA_PKG_OFFLINE": "true"}, {"PYTHON_JULIAPKG_OFFLINE": "yes"}):
            with self.subTest(flags=flags), patch.dict(os.environ, flags, clear=True):
                with self.assertRaises(worker.NativeUnavailable):
                    worker._pysr(None, None, (), 0)

    def test_pysr_passes_fixed_budget_and_requests_exact_frontier_index(self):
        matrix = np.asarray([[1.], [2.]])
        target = matrix[:, 0].copy()
        julia = SimpleNamespace(VERSION="1.11.9", seval=Mock(side_effect=["1.11.3", 1]))
        native = Mock()
        native.equations_.itertuples.return_value = [SimpleNamespace(equation="x0")]
        native.predict.return_value = target
        pysr = ModuleType("pysr")
        pysr.PySRRegressor = Mock(return_value=native)
        julia_import = ModuleType("pysr.julia_import")
        julia_import.jl = julia
        flags = {"JULIA_PKG_OFFLINE": "true", "PYTHON_JULIAPKG_OFFLINE": "yes"}
        with (
            patch.dict(os.environ, flags),
            patch.dict(sys.modules, {"pysr": pysr, "pysr.julia_import": julia_import}),
            patch.object(worker, "_require_versions", return_value={"pysr": "1.5.9"}),
        ):
            frontier, runtime = worker._pysr(matrix, target, ("x0",), 5)
            self.assertEqual(frontier[0].formula, "x0")
            np.testing.assert_array_equal(frontier[0].native_predictions(), target)
        self.assertEqual(runtime["julia_threads"], 1)
        pysr.PySRRegressor.assert_called_once_with(random_state=5, **worker.PY_SR)
        native.fit.assert_called_once_with(matrix, target, variable_names=["x0"])
        native.predict.assert_called_once_with(matrix, index=0)

    def test_operon_uses_native_symbol_ids_and_original_fold(self):
        matrix = np.asarray([[1., 4.], [2., 3.]])
        target = matrix[:, 0].copy()
        native = Mock()
        native.variables_ = (47, 23)
        native.pareto_front_ = [{"tree": "stub"}]
        native.evaluate_model.return_value = target
        operon = ModuleType("pyoperon")
        operon.InfixFormatter = SimpleNamespace(Format=Mock(return_value="x0"))
        operon_sklearn = ModuleType("pyoperon.sklearn")
        operon_sklearn.SymbolicRegressor = Mock(return_value=native)
        with (
            patch.dict(sys.modules, {"pyoperon": operon, "pyoperon.sklearn": operon_sklearn}),
            patch.object(worker, "_require_versions", return_value={"pyoperon": "0.6.2"}),
        ):
            frontier, _ = worker._operon(matrix, target, ("x0", "x1"), 5)
            np.testing.assert_array_equal(frontier[0].native_predictions(), target)
        operon.InfixFormatter.Format.assert_called_once_with("stub", {47: "x0", 23: "x1"}, 17)
        native.fit.assert_called_once_with(matrix, target)
        native.evaluate_model.assert_called_once_with("stub", matrix)


if __name__ == "__main__":
    unittest.main()
