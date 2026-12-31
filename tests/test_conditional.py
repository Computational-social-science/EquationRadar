"""Planted alignment, support and calibration controls."""

from collections import Counter
import unittest

import numpy as np

from scripts import conditional as c


class Controls(unittest.TestCase):
    def test_markers(self):
        result = c.align([0, 200000, 200000, 500000, 800000], [10, 19, 40, 69, 91])
        self.assertEqual(result.tolist(), [True, False, True, False])

    def test_crossing(self):
        row, _ = c.matrix(list("AABBB"), np.array([0, 1, 0, 1], bool))
        self.assertEqual(row[1].tolist(), [0] * 7)
        self.assertEqual(row[:, 3].tolist(), [0, 0, -10000, 10000])

    def test_wrong_order(self):
        with self.assertRaises(RuntimeError):
            c.validate_draw([0, 1, 1, 0], list("AAAA"), [0, 0, 1, 1])

    def test_two_equiprobable_orders(self):
        # ABBA has one repeat at the break. ABAB has none. Both preserve the first slots.
        masks = {"x": np.array([0, 1, 0], bool), "y": np.zeros(3, bool)}
        scores = c.one_record("ABBA", list("AAAA"), masks, 123, {"x": Counter(), "y": Counter()}, 999)
        self.assertIsNone(scores["y"])
        self.assertFalse(c.summarize([[None]])["passed"])
        self.assertAlmostEqual(scores["x"][0, 3], 5000)
        np.testing.assert_allclose(np.unique(scores["x"][:, 3]), [-5000, 5000])
        self.assertLess(abs(np.mean(scores["x"][1:, 3])), 700)

    def test_look_elsewhere(self):
        a = np.zeros((1000, 7))
        a[0, 3] = 1
        report = c.summarize([[a], [a]])
        self.assertTrue(report["passed"])
        self.assertEqual(report["max7"]["p"], .001)
        self.assertAlmostEqual(report["max7"]["upper95"], 1 - .05 ** (1 / 999))
        a[1:, 0] = 1
        report = c.summarize([[a], [a]])
        self.assertFalse(report["passed"])
        self.assertEqual(report["max7"]["p"], 1.)
        self.assertEqual(report["zero"]["p"], .001)
