"""Synthetic controls for the independent position-score verification path."""

from importlib.util import find_spec
import math
import unittest

from scripts.position_reference import predict, reference_paired, reference_score


_HAS_NUMPY = find_spec("numpy") is not None


class PredictionTests(unittest.TestCase):
    def test_arithmetic_syntax_and_row_order(self):
        features = {"position": [0.25, 1.0, 2.0], "length": [4, 8, 16]}
        self.assertEqual(
            predict("100 + 2 * (-position)^2 - +length / 4e0", features),
            [99.125, 100.0, 104.0],
        )
        self.assertEqual(predict("1_000.25", features), [1000.25] * 3)

    def test_whitelisted_functions(self):
        cases = {
            "abs": (-2, 2), "acos": (1, 0), "asin": (0, 0),
            "atan": (0, 0), "cos": (0, 1), "cosh": (0, 1),
            "exp": (0, 1), "log": (1, 0), "log10": (100, 2),
            "sin": (0, 0), "sinh": (0, 0), "sqrt": (4, 2),
            "tan": (0, 0), "tanh": (0, 0),
        }
        for function, (argument, expected) in cases.items():
            with self.subTest(function=function):
                self.assertEqual(predict(f"{function}(x)", {"x": [argument]}), [expected])

    def test_rejects_unknown_or_unbounded_syntax(self):
        formulas = (
            "", "missing", "True", "2j", "0x10", "1e300", "x[0]", "x.real",
            "x // 2", "x % 2", "sin(x, x)", "sin(x=x)", "sum(x)",
            "[x for x in x]", "__import__('math')", "x # comment",
            "x" + (" + x" * 25), "1" * 129, "x" * 4097,
        )
        for formula in formulas:
            with self.subTest(formula=formula):
                with self.assertRaises(ValueError):
                    predict(formula, {"x": [1, 2]})

    def test_partial_prediction_and_feature_dropout_raise(self):
        for formula in ("1 / x", "log(x)", "sqrt(x - 1)", "2 ** (x + 24)", "exp(400 * x)"):
            with self.subTest(formula=formula):
                with self.assertRaisesRegex(ValueError, "Undefined formula at row"):
                    predict(formula, {"x": [0, 2]})
        for features in (
            {}, {"x": []}, {"x": [1, 2], "y": [1]}, {"x": [1, True]},
            {"x": [1, math.inf]}, {"x": [1, None]},
        ):
            with self.subTest(features=features):
                with self.assertRaises(ValueError):
                    predict("x", features)


class ScoreTests(unittest.TestCase):
    def test_planted_losses_bin_means_and_unclipped_predictions(self):
        result = reference_score([0, 20, 40, 10_000], [-2, 22, 34, 10_008], bins=2)
        self.assertEqual(
            result,
            {"losses": [4.0, 50.0], "rmse": math.sqrt(27), "mae": 4.5,
             "outside": 2, "by_bin": [16.0, 5015.0]},
        )

    def test_bin_major_mixup_and_error_cancellation_are_detectable(self):
        observed = [4, 8, 12, 24, 48, 72]
        aligned = reference_score(observed, observed, bins=3)
        transposed = reference_score(observed, [4, 24, 8, 48, 12, 72], bins=3)
        self.assertEqual(aligned["losses"], [0, 0])
        self.assertEqual(transposed["losses"], [272 / 3, 624])
        self.assertNotEqual(transposed["by_bin"], aligned["by_bin"])

        observed = [10, 20, 10, 20]
        cancelled = reference_score(observed, [8, 23, 12, 17], bins=2)
        self.assertEqual(cancelled["by_bin"], [10, 20])
        self.assertEqual(cancelled["losses"], [6.5, 6.5])
        self.assertEqual(cancelled["mae"], 2.5)

    def test_invalid_observation_prediction_and_row_dropout(self):
        for observed, predicted, bins in (
            ([], [], 1), ([1, 2], [1], 1), ([1, 2, 3], [1, 2, 3], 2),
            ([1, 2], [math.nan, 1], 2), ([1, 2], [None, 1], 2),
            ([1, 2], [True, 1], 2), ([1, 2], [1e200, 1], 2),
            ([10_001], [0], 1), ([1], [1], True), ([[1]], [1], 1),
        ):
            with self.subTest(observed=observed, predicted=predicted, bins=bins):
                with self.assertRaises(ValueError):
                    reference_score(observed, predicted, bins=bins)


@unittest.skipUnless(_HAS_NUMPY, "NumPy is needed for the pinned PCG64 draws.")
class PairedTests(unittest.TestCase):
    def test_unequal_run_pools_use_all_runs_and_shared_recordings(self):
        left = [[0, 36, 144], [0, 0, 0], [0, 108, 0]]
        right = [[0, 3, 3]]
        result = reference_paired(left, right)
        high = math.sqrt(48) - math.sqrt(3)
        self.assertEqual(result["recordings"], 3)
        self.assertEqual(result["draws"], 10_000)
        self.assertEqual(result["seed"], 301229)
        self.assertEqual(result["left_rmse"], math.sqrt(32))
        self.assertEqual(result["right_rmse"], math.sqrt(2))
        self.assertEqual(result["difference"], math.sqrt(32) - math.sqrt(2))
        self.assertEqual(result["interval_95"], [0, high])
        self.assertEqual(result["omission_range"], [math.sqrt(24) - math.sqrt(1.5), high])

        dropped_seed = reference_paired(left[:2], right, draws=4)
        self.assertNotEqual(dropped_seed["difference"], result["difference"])

    def test_recording_mixup_preserves_point_difference_but_breaks_pairing(self):
        left = [[0, 4, 16]]
        paired = reference_paired(left, left, draws=197)
        mispaired = reference_paired(left, [[16, 4, 0]], draws=197)
        self.assertEqual(paired["difference"], mispaired["difference"])
        self.assertEqual(paired["interval_95"], [0, 0])
        self.assertEqual(paired["omission_range"], [0, 0])
        self.assertLess(mispaired["interval_95"][0], 0)
        self.assertGreater(mispaired["interval_95"][1], 0)
        self.assertEqual(
            mispaired["omission_range"],
            [math.sqrt(2) - math.sqrt(10), math.sqrt(10) - math.sqrt(2)],
        )

    def test_invalid_recording_dropout_and_resampling_arguments(self):
        valid = [[0, 1]]
        for left, right, options in (
            ([], valid, {}), ([[1]], valid, {}), ([[0, 1], [1]], valid, {}),
            ([[0, 1, 2]], valid, {}), ([[0, -1]], valid, {}),
            ([[0, math.inf]], valid, {}), ([[0, None]], valid, {}),
            (valid, valid, {"draws": 0}), (valid, valid, {"seed": True}),
        ):
            with self.subTest(left=left, right=right, options=options):
                with self.assertRaises(ValueError):
                    reference_paired(left, right, **options)


@unittest.skipUnless(_HAS_NUMPY, "NumPy is needed to exercise the production scorer.")
class AgreementTests(unittest.TestCase):
    def assert_agreement(self, actual, expected):
        self.assertEqual(actual.keys(), expected.keys())
        for key, value in actual.items():
            with self.subTest(field=key):
                if isinstance(value, list):
                    self.assertEqual(len(value), len(expected[key]))
                    for item, target in zip(value, expected[key]):
                        self.assertLess(abs(item - target), 1e-8)
                elif isinstance(value, float):
                    self.assertLess(abs(value - expected[key]), 1e-8)
                else:
                    self.assertEqual(value, expected[key])

    def test_independent_and_production_arithmetic_on_pilot_shape(self):
        from bench_harness.metrics import evaluate_rows, parse_expression
        from bench_harness.position_scores import score

        position = [index / 10 for index in range(10)] * 14
        length = [100 + 7 * recording for recording in range(14) for _ in range(10)]
        observed = [350 + (row * 39) % 477 for row in range(140)]
        formula = "(-2.9) * sin(position / 2) + (0.2 * length)^2 + 6.37"
        predictions = predict(formula, {"position": position, "length": length})
        expression = parse_expression(formula, ("position", "length"))
        production_predictions = evaluate_rows(
            expression, ({"position": p, "length": n} for p, n in zip(position, length)),
        )
        self.assertEqual(predictions, list(production_predictions))
        self.assert_agreement(reference_score(observed, predictions), score(observed, predictions))

    def test_independent_and_production_pairing_for_odd_number_of_recordings(self):
        from bench_harness.position_scores import paired

        left = [[(207 * index + 17 * run) / 3 for index in range(13)] for run in range(3)]
        right = [[(313 * index + run) / 7 for index in reversed(range(13))] for run in range(2)]
        self.assert_agreement(reference_paired(left, right), paired(left, right))


if __name__ == "__main__":
    unittest.main()
