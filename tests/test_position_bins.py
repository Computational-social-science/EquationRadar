"""Synthetic controls for fixed pair-position aggregation."""

import math
import random
import unittest

from bench_harness.position_bins import position_bins


class PositionBinsTests(unittest.TestCase):
    def test_uneven_partition_keeps_boundaries_and_separates_counts(self):
        n, bins = 13, 5
        hits = [index in {2, 5, 12} for index in range(n)]
        across = [index in {0, 4, 7, 9} for index in range(n)]
        m1 = [index / 12 for index in range(n)]
        m2 = [(12 - index) / 12 for index in range(n)]

        result = position_bins(hits, m1, m2, across, bins=bins)

        self.assertTrue(all(type(row) is dict for row in result))
        self.assertEqual(
            set(result[0]),
            {"x0", "x1", "x2", "y", "m1", "pairs", "matches", "crossed"},
        )
        self.assertEqual([row["pairs"] for row in result], [3, 3, 2, 3, 2])
        self.assertEqual([row["matches"] for row in result], [1, 1, 0, 0, 1])
        self.assertEqual([row["crossed"] for row in result], [1, 1, 1, 1, 0])
        self.assertAlmostEqual(result[0]["x2"], 1 / 3)
        self.assertEqual(result[-1]["x2"], 0)
        self.assertEqual(sum(row["pairs"] for row in result), n)
        self.assertEqual(sum(row["matches"] for row in result), sum(hits))
        self.assertEqual(sum(row["crossed"] for row in result), sum(across))
        self.assertEqual([row["x0"] for row in result], [0.1, 0.3, 0.5, 0.7, 0.9])
        self.assertNotEqual(sum(row["matches"] for row in result), sum(row["crossed"] for row in result))
        self.assertAlmostEqual(result[-1]["m1"], 10_000 * (11.5 / 12))
        self.assertAlmostEqual(result[-1]["x1"], 10_000 * (0.5 / 12))

    def test_randomized_against_independent_position_grouping(self):
        generator = random.Random(73021)
        for n, bins in ((10, 10), (17, 6), (29, 8), (41, 9)):
            with self.subTest(n=n, bins=bins):
                hits = [generator.choice((False, True)) for _ in range(n)]
                across = [generator.choice((False, True)) for _ in range(n)]
                m1 = [generator.random() for _ in range(n)]
                m2 = [generator.random() for _ in range(n)]
                actual = position_bins(hits, m1, m2, across, bins=bins)

                for k, row in enumerate(actual):
                    # Independently select positions by their normalized location.
                    indices = [j for j in range(n) if k <= bins * j / n < k + 1]
                    self.assertEqual(row["pairs"], len(indices))
                    self.assertEqual(row["matches"], sum(hits[j] for j in indices))
                    self.assertEqual(row["crossed"], sum(across[j] for j in indices))
                    self.assertAlmostEqual(row["m1"], 10_000 * math.fsum(m1[j] for j in indices) / len(indices))
                    self.assertAlmostEqual(row["x1"], 10_000 * math.fsum(m2[j] for j in indices) / len(indices))
                    self.assertAlmostEqual(row["y"], 10_000 * sum(hits[j] for j in indices) / len(indices))
                    self.assertAlmostEqual(row["x2"], sum(across[j] for j in indices) / len(indices))

    def test_invalid_inputs(self):
        valid = ([True, False], [0.2, 0.8], [0.1, 0.9], [False, True])
        cases = [
            (([True], [0.2, 0.8], [0.1, 0.9], [False, True]), {}),
            (([True], [0.2], [0.1], [False]), {"bins": 2}),
            (([1, False], [0.2, 0.8], [0.1, 0.9], [False, True]), {}),
            (([True, False], [0.2, 0.8], [0.1, 0.9], [0, True]), {}),
            (([True, False], [True, 0.8], [0.1, 0.9], [False, True]), {}),
            (([True, False], [0.2, math.nan], [0.1, 0.9], [False, True]), {}),
            (([True, False], [0.2, 1.01], [0.1, 0.9], [False, True]), {}),
            (([True, False], [0.2, 0.8], [0.1, math.inf], [False, True]), {}),
            (([True, False], [0.2, 0.8], [0.1, -0.01], [False, True]), {}),
            (valid, {"bins": 0}),
            (valid, {"bins": True}),
            (valid, {"bins": 1.5}),
        ]
        for values, options in cases:
            with self.subTest(values=values, options=options):
                with self.assertRaises(ValueError):
                    position_bins(*values, **options)


if __name__ == "__main__":
    unittest.main()
