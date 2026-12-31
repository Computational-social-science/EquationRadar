import itertools
import unittest

from scripts.alignment_inference import SIGN_TOLERANCE, summarize


class AlignmentInferenceTests(unittest.TestCase):
    def test_natural_panel_first_passing_count(self):
        groups = [[-10.0]] + [[float(i)] for i in range(1, 8)]
        result = summarize(groups)
        self.assertEqual(result["n"], 8)
        self.assertEqual(result["k"], 7)
        self.assertEqual(result["positive"], 7)
        self.assertEqual(result["lower"], 1.0)
        self.assertEqual(result["coverage"], 247 / 256)
        self.assertEqual(result["median"], 3.5)
        self.assertEqual((result["loo_min"], result["loo_max"]), (3.0, 4.0))
        outcomes = list(itertools.product((0, 1), repeat=8))
        self.assertEqual(result["p"], sum(sum(signs) >= 7 for signs in outcomes) / len(outcomes))
        self.assertTrue(result["passed"])

    def test_task_panel_cutoff_and_lower_bound(self):
        groups = [[float(i)] for i in range(-8, 20)]
        result = summarize(groups)
        self.assertEqual(result["n"], 28)
        self.assertEqual(result["k"], 19)
        self.assertEqual(result["positive"], 19)
        self.assertEqual(result["lower"], 1.0)
        self.assertAlmostEqual(result["p"], 0.04357927665114403)
        self.assertTrue(result["passed"])
        groups[9] = [0.0]
        self.assertFalse(summarize(groups)["passed"])

    def test_group_means_have_equal_weight_and_sign_ties_remain(self):
        result = summarize([[-8.0] * 5, [2.0, 4.0], [SIGN_TOLERANCE], [4.0]])
        self.assertEqual(result["means"], [-8.0, SIGN_TOLERANCE, 3.0, 4.0])
        self.assertEqual(result["median"], (3.0 + SIGN_TOLERANCE) / 2)
        self.assertEqual(result["positive"], 2)
        self.assertEqual(result["p"], 11 / 16)
        self.assertIsNone(result["k"])
        self.assertIsNone(result["lower"])
        self.assertFalse(result["passed"])

    def test_missing_support_prevents_any_inference(self):
        result = summarize([[1.0] * 4, [1.0, None, None], [], [2.0]])
        self.assertEqual(result["missing"], 3)
        self.assertEqual(result["n"], 4)
        self.assertEqual(result["means"], [])
        self.assertFalse(result["passed"])
        for key in ("median", "positive", "p", "k", "lower", "coverage", "loo_min", "loo_max"):
            self.assertIsNone(result[key])

    def test_empty_and_single_component_panels(self):
        self.assertIsNone(summarize([])["median"])
        one = summarize([[1.0]])
        self.assertEqual(one["p"], 0.5)
        self.assertIsNone(one["loo_min"])
        self.assertFalse(one["passed"])

    def test_nonfinite_values_raise(self):
        for invalid in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                summarize([[1.0], [invalid]])


if __name__ == "__main__":
    unittest.main()
