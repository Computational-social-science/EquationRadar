"""Independent finite controls for recording-level position scores."""

from collections import Counter
import json
import math
import unittest

import numpy as np

from bench_harness.position_scores import paired, score, summary


def _weighted_rmse(losses, counts):
    total = sum(row[index] * count for row in losses for index, count in counts.items())
    return math.sqrt(total / (len(losses) * sum(counts.values())))


def _linear_percentile(sorted_sample, probability):
    rank = (len(sorted_sample) - 1) * probability
    lower, upper = math.floor(rank), math.ceil(rank)
    return sorted_sample[lower] + (rank - lower) * (
        sorted_sample[upper] - sorted_sample[lower]
    )


class ScoreTests(unittest.TestCase):
    def test_planted_scores_and_unclipped_predictions(self):
        result = score([0, 10_000, 10, 20], [-2, 10_005, 14, 17], bins=2)
        self.assertEqual(result["losses"], [14.5, 12.5])
        self.assertAlmostEqual(result["rmse"], math.sqrt(13.5))
        self.assertEqual(result["mae"], 3.5)
        self.assertEqual(result["outside"], 2)
        self.assertEqual(result["by_bin"], [6.0, 5011.0])
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_repeated_predictor_and_recording_order_at_default_shape(self):
        observed = [100 * recording + position for recording in range(14) for position in range(10)]
        predicted = list(range(10)) * 14
        result = score(observed, predicted)
        self.assertEqual(result["losses"], [(100 * recording) ** 2 for recording in range(14)])
        self.assertEqual(result["by_bin"], list(range(10)))
        self.assertEqual(result["mae"], 650.0)
        self.assertEqual(result["outside"], 0)
        self.assertAlmostEqual(result["rmse"], math.sqrt(585_000.0))

    def test_invalid_scores(self):
        cases = [
            ([], [], 1),
            ([0], [0, 1], 1),
            ([0, 1, 2], [0, 1, 2], 2),
            ([[0]], [0], 1),
            ([0], [[0]], 1),
            ([0], [0], True),
            ([0], [0], 0),
            ([0], [0], 1.0),
            ([1, True], [0, 0], 1),
            ([0], [np.bool_(False)], 1),
            ([None], [0], 1),
            ([0], ["1"], 1),
            ([math.nan], [0], 1),
            ([0], [math.inf], 1),
            ([-1], [0], 1),
            ([10_001], [0], 1),
            ([0], [1e200], 1),
        ]
        for observed, predicted, bins in cases:
            with self.subTest(observed=observed, predicted=predicted, bins=bins):
                with self.assertRaises(ValueError):
                    score(observed, predicted, bins=bins)


class PairedTests(unittest.TestCase):
    def test_paired_intervals_against_independent_weighting(self):
        left = [[0, 25, 36, 1], [4, 9, 16, 9], [1, 4, 64, 25]]
        right = [[9, 0, 4, 16]]
        seed, draws = 182, 150
        result = paired(left, right, seed=seed, draws=draws)
        expected_left = math.sqrt(194 / 12)
        expected_right = math.sqrt(29 / 4)
        self.assertAlmostEqual(result["left_rmse"], expected_left)
        self.assertAlmostEqual(result["right_rmse"], expected_right)
        self.assertAlmostEqual(result["difference"], expected_left - expected_right)
        self.assertEqual(result["recordings"], 4)
        self.assertEqual(result["draws"], draws)
        self.assertEqual(result["seed"], seed)

        generator = np.random.Generator(np.random.PCG64(seed))
        differences = []
        for _ in range(draws):
            counts = Counter(generator.integers(0, 4, size=4))
            differences.append(_weighted_rmse(left, counts) - _weighted_rmse(right, counts))
        differences.sort()
        for actual, probability in zip(result["interval_95"], (0.025, 0.975)):
            self.assertAlmostEqual(actual, _linear_percentile(differences, probability))

        omissions = []
        for held_out in range(4):
            counts = Counter(index for index in range(4) if index != held_out)
            omissions.append(_weighted_rmse(left, counts) - _weighted_rmse(right, counts))
        for actual, expected in zip(result["omission_range"], (min(omissions), max(omissions))):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_same_repeated_runs_and_default_settings(self):
        result = paired([[0, 4, 16]], [[0, 4, 16]] * 3)
        self.assertEqual(result["difference"], 0)
        self.assertEqual(result["interval_95"], [0, 0])
        self.assertEqual(result["omission_range"], [0, 0])
        self.assertEqual(result["draws"], 10_000)
        self.assertEqual(result["seed"], 301229)

    def test_degenerate_nonzero_and_signed_reversal(self):
        constant = paired([[4, 4]], [[1, 1]], draws=7)
        self.assertEqual(constant["difference"], 1)
        self.assertEqual(constant["interval_95"], [1, 1])
        self.assertEqual(constant["omission_range"], [1, 1])

        forward = paired([[1, 4, 9]], [[4, 9, 16]], draws=87)
        reverse = paired([[4, 9, 16]], [[1, 4, 9]], draws=87)
        self.assertLess(forward["difference"], 0)
        self.assertEqual(forward["difference"], -reverse["difference"])
        for key in ("interval_95", "omission_range"):
            for actual, expected in zip(forward[key], reversed(reverse[key])):
                self.assertAlmostEqual(actual, -expected)

    def test_invalid_pairs_and_resampling_arguments(self):
        valid = [[0, 1]]
        cases = [
            ([], valid, {}),
            ([[]], valid, {}),
            ([0, 1], valid, {}),
            ([[0, 1], [2]], valid, {}),
            ([[0, 1, 2]], valid, {}),
            ([[1]], [[2]], {}),
            ([[0, None]], valid, {}),
            ([[0, math.nan]], valid, {}),
            ([[0, -1]], valid, {}),
            ([[0, True]], valid, {}),
            ([[1e308, 1e308]] * 2, valid, {}),
            (valid, valid, {"draws": 0}),
            (valid, valid, {"draws": True}),
            (valid, valid, {"seed": -1}),
            (valid, valid, {"seed": 2.5}),
        ]
        for left, right, options in cases:
            with self.subTest(left=left, right=right, options=options):
                with self.assertRaises(ValueError):
                    paired(left, right, **options)


class SummaryTests(unittest.TestCase):
    def test_linear_quartiles_and_singleton(self):
        self.assertEqual(summary([14, 0, 10, 2]), {"median": 6.0, "q1": 1.5, "q3": 11.0})
        self.assertEqual(summary([2]), {"median": 2.0, "q1": 2.0, "q3": 2.0})

    def test_invalid_input(self):
        for values in ([], [[1]], [0, False], [math.nan], [math.inf]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    summary(values)


if __name__ == "__main__":
    unittest.main()
