"""Synthetic replay controls for post hoc position residual accounting."""

from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import io
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import position_support as audit


def row(*, x0=0, x1=1, x2=0, y=0):
    return {"x0": x0, "x1": x1, "x2": x2, "y": y, "m1": 0}


def quartiles(values):
    ordered = sorted(values)
    first, middle, last = (0, 0, 0) if len(ordered) == 1 else (1, 2, 3)
    return {"q1": ordered[first], "median": ordered[middle], "q3": ordered[last]}


def contrast(left, right):
    return {"left_rmse": left, "right_rmse": right, "difference": left - right}


def make_trial(job, position_rmse):
    arm, method = job["arm"], job["method"]
    seed_index = audit.plan.SEEDS.index(job["seed"])
    outcomes = {
        ("position", "linear"): ("1", 1, 1),
        ("crossings", "linear"): ("x1", 1, position_rmse),
        ("position", "linear_no_position"): ("0", 2, 0),
        ("crossings", "linear_no_position"): ("0", 2, 0),
    }
    formula, train, compare = outcomes.get((arm, method), (None, None, None))
    if method == "aifeynman":
        estimate = (1 + seed_index) * (2 if arm == "crossings" else 1)
        formula, train, compare = str(estimate), abs(estimate - 2), estimate
    if method == "operon" and seed_index == 0:
        formula, train, compare = "1", 1, 1
    if method == "operon" and seed_index == 1:
        formula, train = "1 / x1", math.sqrt((459 + (5 / 3) ** 2) / 460)
    if formula is None:
        return {"record": {**job, "fit": {"status": "failed"}}, "status": "failed", "metrics": {}}
    metrics = {"first": {"rmse": train}}
    status = "undefined_on_comparison"
    if compare is not None:
        metrics["reserved"] = {"rmse": compare}
        status = "ok"
    return {"record": {**job, "fit": {"status": "ok", "formula": formula}},
            "status": status, "metrics": metrics}


def fixture():
    first = [row(y=2) for _ in range(459)] + [row(x0=1, x1=3, x2=1, y=2)]
    reserved = [row() for _ in range(140)]
    reserved[0] = row(x0=-1, x1=0, x2=-1)
    reserved[1] = row(x0=2, x1=3, x2=1)
    reserved[10] = row(x1=4, x2=2)
    matrices = {"first": first, "reserved": reserved}
    m2_rmse = math.sqrt(162 / 140)
    trials = [make_trial(job, m2_rmse) for job in audit.plan.jobs()]
    arms = {}
    for arm in audit.plan.ARMS:
        arms[arm] = {}
        for method in audit.METHODS:
            selected = [trial for trial in trials
                        if (trial["record"]["arm"], trial["record"]["method"]) == (arm, method)]
            scores = [t["metrics"]["reserved"]["rmse"] for t in selected if t["status"] == "ok"]
            arms[arm][method] = {"planned": len(selected), "scored": len(scores),
                                 "scored_predictions": 140 * len(scores),
                                 "rmse": quartiles(scores) if len(scores) == len(selected) else None}
    controls = {
        "mean": {"first": {"rmse": 0}, "reserved": {"rmse": 2}},
        "m1": {"first": {"rmse": 2}, "reserved": {"rmse": 0}},
        "m2": {"first": {"rmse": 1}, "reserved": {"rmse": m2_rmse}},
    }
    report = {
        "total_attempts": len(trials),
        "total_scored": sum(t["status"] == "ok" for t in trials),
        "matrix_sha256": {key: audit.plan.digest(rows) for key, rows in matrices.items()},
        "controls": controls,
        "arms": arms,
        "crossings_minus_position": {
            "linear": contrast(m2_rmse, 1),
            "linear_no_position": contrast(0, 0),
            "aifeynman": contrast(2 * math.sqrt(11), math.sqrt(11)),
            "pysr": None,
            "operon": None,
        },
    }
    return report, trials, matrices


class PositionSupportTests(unittest.TestCase):
    def setUp(self):
        self.report, self.trials, self.matrices = fixture()
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.summary_path = Path(work.name) / "position_summary.json"
        self.trials_path = Path(work.name) / "position_trials.jsonl"

    def main(self, *, corrupt=None):
        trial_bytes = "".join(json.dumps(t) + "\n" for t in self.trials).encode()
        self.report["trials_sha256"] = sha256(trial_bytes).hexdigest()
        summary_bytes = json.dumps(self.report).encode()
        self.summary_path.write_bytes(summary_bytes + (b" " if corrupt == "summary" else b""))
        self.trials_path.write_bytes(trial_bytes + (b" " if corrupt == "trials" else b""))
        output = io.StringIO()
        with (patch.object(audit, "SUMMARY_SHA256", sha256(summary_bytes).hexdigest()),
              patch.multiple(audit.plan, SUMMARY=self.summary_path, TRIALS=self.trials_path,
                             read_matrix=self.matrices.__getitem__),
              patch("sys.argv", ["position_support"]),
              redirect_stdout(output)):
            audit.main()
        return output.getvalue()

    def test_entrypoint_recovers_planted_accounting(self):
        raw = self.main()
        self.assertEqual(raw, self.main())
        self.assertEqual(len(raw.splitlines()), 1)
        self.assertNotIn("run_id", raw)
        self.assertNotIn("formula", raw)
        self.assertNotIn("seed", raw)
        result = json.loads(raw)
        self.assertEqual(result["comparison_cells"], 140)
        self.assertEqual(result["comparison_recordings"], 14)
        self.assertEqual(result["strictly_outside_training_range"], {
            "x0": {"cells": 2, "recordings": 1},
            "x1": {"cells": 2, "recordings": 2},
            "x2": {"cells": 2, "recordings": 2},
        })
        arms = result["arms"]
        self.assertAlmostEqual(arms["position"]["linear"]["x1_exterior_sse_share"], 2 / 140)
        self.assertAlmostEqual(arms["crossings"]["linear"]["x1_exterior_sse_share"], 16 / 162)
        self.assertAlmostEqual(result["controls"]["m2"]["x1_exterior_sse_share"], 16 / 162)
        self.assertAlmostEqual(result["controls"]["mean"]["x1_exterior_sse_share"], 2 / 140)
        self.assertAlmostEqual(arms["position"]["aifeynman"]["pooled_mse"], 11)
        self.assertAlmostEqual(arms["crossings"]["aifeynman"]["pooled_mse"], 44)
        self.assertEqual(arms["crossings"]["aifeynman"]["scored_comparison_cells"], 700)
        shift = result["crossings_minus_position_pooled_mse"]
        self.assertAlmostEqual(shift["linear"]["x1_exterior"], 14 / 140)
        self.assertAlmostEqual(shift["linear"]["x1_complement"], 8 / 140)
        self.assertAlmostEqual(shift["linear"]["total"], 22 / 140)
        self.assertAlmostEqual(shift["aifeynman"]["x1_exterior"], 33 * 2 / 140)
        self.assertAlmostEqual(shift["aifeynman"]["x1_complement"], 33 * 138 / 140)
        self.assertAlmostEqual(shift["aifeynman"]["total"], 33)

    def test_zero_and_empty_and_incomplete(self):
        result = json.loads(self.main())
        arms = result["arms"]["crossings"]
        self.assertEqual(arms["linear_no_position"]["pooled_mse"], 0)
        self.assertIsNone(arms["linear_no_position"]["x1_exterior_sse_share"])
        self.assertIsNone(result["controls"]["m1"]["x1_exterior_sse_share"])
        for method, runs in (("pysr", 0), ("operon", 1)):
            with self.subTest(method=method):
                self.assertEqual(arms[method], {"planned_runs": 5, "scored_runs": runs,
                                               "scored_comparison_cells": 140 * runs,
                                               "pooled_mse": None, "x1_exterior_sse_share": None})
                self.assertIsNone(result["crossings_minus_position_pooled_mse"][method])
        empty, mask = audit.training_exterior([row()], [row()] * 10)
        self.assertEqual(empty["x1"], {"cells": 0, "recordings": 0})
        parts = audit.comparison_parts([row()] * 10, [2] * 10, mask, 2)
        pooled, _ = audit.pooled([parts], 1, 10)
        self.assertEqual(pooled["x1_exterior_sse_share"], 0)

    def test_incorrect_digests_fail_closed(self):
        for artifact in ("summary", "trials"):
            with self.subTest(artifact=artifact), self.assertRaisesRegex(RuntimeError, "Frozen digest"):
                self.main(corrupt=artifact)
        self.matrices["reserved"][0]["y"] = 1
        with self.assertRaisesRegex(RuntimeError, "reserved matrix digest"):
            self.main()

    def test_wrong_stored_rmse_and_contrast_fail_closed(self):
        original = deepcopy(self.trials[0]["metrics"])
        for label in ("first", "reserved"):
            with self.subTest(label=label):
                self.trials[0]["metrics"][label]["rmse"] += 1
                with self.assertRaisesRegex(RuntimeError, "Independent score mismatch"):
                    self.main()
                self.trials[0]["metrics"] = deepcopy(original)
        self.report["crossings_minus_position"]["linear"]["difference"] *= -1
        with self.assertRaisesRegex(RuntimeError, "Independent score mismatch"):
            self.main()


if __name__ == "__main__":
    unittest.main()
