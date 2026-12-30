"""Hand-worked synthetic checks for word-order nulls."""

from fractions import Fraction
import math
import unittest

from bench_harness.word_order import adjacent_expectations, analyze


class WordOrderTests(unittest.TestCase):
    def test_multiple_orders_preserve_all_first_positions(self):
        # After "aab", two a copies and one b can appear in any order.
        sequence = "aababa"
        other = "aabbaa"
        result = analyze(sequence, lags=range(1, 7), exact=True)
        paired = analyze(other, lags=range(1, 7), exact=True)
        self.assertEqual((result.n, result.types), (6, 2))
        self.assertEqual((result.orders_counts, result.orders_fixed), (15, 3))
        self.assertAlmostEqual(result.log2_counts, math.log2(15))
        self.assertAlmostEqual(result.log2_fixed, math.log2(3))
        expected_fixed = [2, Fraction(4, 3), Fraction(5, 3), Fraction(4, 3), Fraction(2, 3), 0]
        for lag, observed, fixed in zip(range(1, 7), [1, 3, 1, 1, 1, 0], expected_fixed, strict=True):
            with self.subTest(lag=lag):
                record = result.lags[lag]
                self.assertEqual(record.opportunities, 6 - lag)
                self.assertEqual(record.observed, observed)
                self.assertEqual(record.counts_only, (6 - lag) * Fraction(7, 15))
                self.assertEqual(record.fixed_first, fixed)
                self.assertEqual(paired.lags[lag].fixed_first, fixed)
                self.assertIsInstance(record.fixed_first, Fraction)
        self.assertNotEqual(result.lags[1].observed, paired.lags[1].observed)

    def test_interleaved_release_survival_and_pair_moments(self):
        # At position 2 the pool is A,A,B. If that draw is B, the
        # last three slots draw from A,A,C; if A, all three differ.
        sequence = "abacbca"
        result = analyze(sequence, lags=range(1, 7), exact=True)
        self.assertEqual((result.orders_counts, result.orders_fixed), (210, 9))
        expected_fixed = [Fraction(n, 9) for n in (8, 12, 7, 8, 6, 4)]
        for lag, observed, fixed in zip(range(1, 7), [0, 2, 1, 1, 0, 1], expected_fixed, strict=True):
            with self.subTest(lag=lag):
                record = result.lags[lag]
                self.assertEqual(record.opportunities, 7 - lag)
                self.assertEqual(record.observed, observed)
                self.assertEqual(record.fixed_first, fixed)
                self.assertEqual(record.counts_only, (7 - lag) * Fraction(5, 21))
        adjacent = list(adjacent_expectations(sequence, exact=True))
        self.assertEqual(adjacent, [Fraction(n, 9) for n in (0, 3, 0, 3, 1, 1)])
        self.assertEqual(sum(adjacent), result.lags[1].fixed_first)

    def test_floating_and_exact_agree_on_tiny_fixture(self):
        words = [(1, 0), None, (1, 0), 2, None, 2, (1, 0)]
        floating = analyze(words, lags=(6, 1, 4))
        exact = analyze(words, lags=(6, 1, 4), exact=True)
        self.assertEqual(list(floating.lags), [6, 1, 4])
        self.assertIsNone(floating.orders_counts)
        self.assertIsNone(floating.orders_fixed)
        self.assertAlmostEqual(floating.log2_counts, exact.log2_counts)
        self.assertAlmostEqual(floating.log2_fixed, exact.log2_fixed)
        for lag in floating.lags:
            self.assertAlmostEqual(floating.lags[lag].counts_only, exact.lags[lag].counts_only)
            self.assertAlmostEqual(floating.lags[lag].fixed_first, exact.lags[lag].fixed_first)

    def test_degenerate_inputs_and_uninformative_lags(self):
        for words, types in (("", 0), ("x", 1), ("xxx", 1)):
            with self.subTest(words=words):
                result = analyze(words, lags=(1, 6), exact=True)
                self.assertEqual((result.n, result.types), (len(words), types))
                self.assertEqual((result.orders_counts, result.orders_fixed), (1, 1))
                self.assertEqual((result.log2_counts, result.log2_fixed), (0.0, 0.0))
                for lag, record in result.lags.items():
                    number = max(0, len(words) - lag)
                    self.assertEqual(record.opportunities, number)
                    self.assertEqual(record.observed, number)
                    self.assertEqual(record.counts_only, number)
                    self.assertEqual(record.fixed_first, number)
        self.assertEqual(list(adjacent_expectations("aaa", exact=True)), [Fraction(1)] * 2)
        self.assertEqual(list(adjacent_expectations("")), [])
        self.assertEqual(list(adjacent_expectations("a")), [])
        result = analyze("ab", lags=(1, 2), exact=True)
        self.assertEqual(result.lags[1].opportunities, 1)
        self.assertEqual(result.lags[2].opportunities, 0)
        self.assertEqual((result.orders_counts, result.orders_fixed), (2, 1))

    def test_empty_lag_list_still_computes_exact_order_counts(self):
        result = analyze("abacbca", (), exact=True)
        self.assertEqual(result.lags, {})
        self.assertEqual((result.orders_counts, result.orders_fixed), (210, 9))

    def test_invalid_lags(self):
        for lags in ((0,), (-1,), (1.5,), (True,), (1, 1)):
            with self.subTest(lags=lags), self.assertRaises(ValueError):
                analyze("ab", lags)


if __name__ == "__main__":
    unittest.main()
