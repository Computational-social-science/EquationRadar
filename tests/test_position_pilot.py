"""Exercise the planned ledger, sign rules and the actual scoring path on artificial data."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import fit_positions as plan
from scripts import position_controls as controls
from scripts import score_positions as score
from scripts.measure_speech import write_new

COMMIT = "b" * 40


def data(recordings):
    return [{"x0": (k + .5) / 10, "x1": 10 + i, "x2": (i % 3) / 10, "m1": 20,
             "y": 10 + i + k + .5, "pairs": 20000, "matches": 21 + 2*i + 2*k,
             "crossed": 2000 * (i % 3)} for i in range(recordings) for k in range(10)]


def synthetic_fit(method, features, targets, seed, timeout):
    if len(targets) != 460 or timeout != plan.TIMEOUT or seed not in plan.SEEDS:
        raise AssertionError("Unexpected solver input")
    if method == "linear":
        formula = "x1 + 10*x0" if min(features["x0"]) < 1 else "x0"
    elif method == "pysr":
        formula = "x1 + 10*x0 + 2"
    elif method == "operon":
        formula = "0 - x1"
    else:
        return {"elapsed_s": timeout, "reason": "synthetic deadline", "status": "timeout"}
    return {"elapsed_s": .01, "formula": formula, "version": "test", "implementation": "fixture",
            "status": "ok"}


def ledger(train):
    with patch.object(plan, "run_fit", side_effect=synthetic_fit):
        return [plan.fit_one(job, train, COMMIT) for job in plan.jobs()]


class PilotTests(unittest.TestCase):
    def setUp(self):
        current = patch.object(plan, "DESIGN", Path(__file__))
        current.start()
        self.addCleanup(current.stop)

    def test_synthetic_truth_and_adapters(self):
        controls.controls()
        self.assertEqual(set(controls.synthetic("two-uneven")[0]), {"x0", "x1"})
        self.assertEqual(len(controls.synthetic("three-exact")[1]), 460)

    def test_kill_is_not_silently_classified_as_timeout(self):
        from bench_harness import route_solvers as solver

        for code, label in ((124, "timeout"), (137, "failed")):
            with (TemporaryDirectory() as temp,
                  patch.object(solver, "_linux_command", return_value=["test"]),
                  patch.object(solver, "_execute", return_value=code)):
                result = solver._run_worker("operon", {}, 1e20, Path(temp), {}, "/x", "Linux", {})
            self.assertEqual(result["status"], label)
            self.assertIn(str(code), result["reason"])

    def test_schedule_and_missing_data(self):
        train = data(46)
        fits = ledger(train)
        self.assertEqual(len(fits), 34)
        self.assertEqual({k for k in plan.features(fits[1], train)}, {"x0"})
        self.assertEqual(plan.features(fits[1], train)["x0"], [r["x1"] for r in train])
        self.assertEqual(fits[3]["inputs"], ["x1", "x2"])
        with self.assertRaisesRegex(RuntimeError, "Missing scheduled"):
            plan.commitment(fits[:-1], train, COMMIT)
        with self.assertRaisesRegex(RuntimeError, "identity"):
            plan.commitment(fits[:-1] + [fits[0]], train, COMMIT)
        with self.assertRaisesRegex(RuntimeError, "identity"):
            plan.commitment(fits, train[10:] + train[:10], COMMIT)

    def test_comparison_is_never_consumed_by_fit_or_unsealed_score(self):
        with TemporaryDirectory() as out:
            folder = Path(out)
            with (patch.object(plan, "SEAL", folder/"seal.json"), patch.object(plan, "JOBS", folder/"j"),
                  patch.object(plan, "TRIALS", folder/"trials"), patch.object(plan, "SUMMARY", folder/"s"),
                  patch.object(plan, "read_matrix", return_value=data(46)) as read,
                  patch.object(plan, "run_fit", side_effect=synthetic_fit) as fit,
                  patch.object(plan, "check_design"), patch.object(plan, "preflight"),
                  patch.object(plan.speech.original.strict, "_check_runtime"),
                  patch.dict(plan.os.environ, EQUATIONRADAR_RUNTIMES=__file__)):
                plan.train_all(COMMIT)
                read.assert_called_once_with("first")
                self.assertEqual(fit.call_count, 34)
                for call, trial in zip(fit.call_args_list, plan.jobs(), strict=True):
                    self.assertEqual(call.args[1], plan.features(trial, data(46)))
                    self.assertEqual(call.args[2], [x["y"] for x in data(46)])
                with self.assertRaisesRegex(RuntimeError, "already sealed"):
                    plan.train_all(COMMIT)
                self.assertEqual(fit.call_count, 34)
                book = json.loads(plan.SEAL.read_bytes())
                book["records"][0]["training_record_sha256"] = "0"*64
                plan.SEAL.write_text(json.dumps(book))
                read.reset_mock()
                with self.assertRaisesRegex(RuntimeError, "Unsealed"):
                    score.run(check=False)
                read.assert_called_once_with("first")

    def test_matrices_bound_to_recording_order(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with (patch.object(plan.speech, "PRIVATE", folder),
                  patch.object(plan.speech, "OUTPUT", folder / "aggregate.json"),
                  patch.object(plan.speech, "SUPPORT", Path(__file__)),
                  patch.object(plan.speech, "DESIGN", Path(__file__))):
                truth = data(46)
                d = plan.sha(Path(__file__))
                write_new(plan.speech.OUTPUT, {"design_sha256": d, "support_sha256": d,
                                              "sets": {"first": {"matrix_sha256": plan.digest(truth)}}})
                write_new(folder / "first.json", truth[10:] + truth[:10])
                with self.assertRaisesRegex(RuntimeError, "ordering"):
                    plan.read_matrix("first")

    def test_one_formula_undefined_only_on_comparison(self):
        matrices = {"first": data(46), "reserved": data(14)}
        singular = {"inputs": ["x0", "x1"], "fit": {"status": "ok", "formula": "1 / x1"}}
        matrices["reserved"][4]["x1"] = 0
        trial, losses = score.score_one(singular, matrices)
        self.assertEqual(trial["status"], "undefined_on_comparison")
        self.assertNotIn("reserved", trial["metrics"])
        self.assertIsNone(losses)

    def test_score_every_job_keep_failures_and_out_of_range_values(self):
        train = data(46)
        fits = ledger(train)
        seal = plan.commitment(fits, train, COMMIT)
        # Keep full individual scoring but shorten interval replay only in this fixture.
        actual, other = score.paired, score.reference_paired
        with (patch.object(score, "paired", side_effect=lambda a, b: actual(a, b, draws=100)),
              patch.object(score, "reference_paired", side_effect=lambda a, b: other(a, b, draws=100))):
            trials, report = score.assess(fits, {"first": train, "reserved": data(14)}, seal)
        self.assertEqual(report["total_scored"], 24)
        self.assertEqual(len(score.encode(trials).splitlines()), 34)
        for group in report["arms"].values():
            self.assertLess(group["linear"]["rmse"]["median"], 1e-12)
            self.assertAlmostEqual(group["pysr"]["rmse"]["median"], 2)
            self.assertEqual(group["linear"]["contrasts"]["linear_no_position"]["direction"], "lower")
            self.assertEqual(group["operon"]["outside"], 700)
            self.assertEqual(group["operon"]["follow_up"], "invalid_rate")
            self.assertEqual(group["aifeynman"]["status_counts"], {"timeout": 5})
            self.assertIsNone(group["aifeynman"]["rmse"])
            self.assertEqual(group["aifeynman"]["follow_up"], "incomplete")
        self.assertNotIn('"losses"', json.dumps(report))
        self.assertNotIn('"losses"', json.dumps(trials))

    def test_a_perfect_mean_curve_can_hide_each_recording_error(self):
        rows = [{"y": 10}] * 20
        result = score.checked_score(rows, [13] * 10 + [7] * 10)
        self.assertEqual(result["curve_rmse"], 0)
        self.assertEqual(result["between_recording_rmse"], 3)
        self.assertEqual(result["rmse"], 3)

    def test_follow_up_is_conjunctive(self):
        stats = {"scored": 5, "planned": 5, "outside": 0, "outside_training": 0,
                 "contrasts": {k: {"direction": "lower"} for k in ("mean", "linear", "m2")}}
        self.assertEqual(score.eligibility(stats), "independent_follow_up")
        stats["contrasts"]["m2"]["direction"] = "unresolved"
        self.assertEqual(score.eligibility(stats), "no_consistent_gain")
        stats["contrasts"].pop("linear")
        self.assertEqual(score.eligibility(stats), "missing_comparator")
        stats["scored"] = 4
        self.assertEqual(score.eligibility(stats), "incomplete")


if __name__ == "__main__":
    unittest.main()
