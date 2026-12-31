"""Exact synthetic controls for the complete M2 and alignment path."""

from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import groupby, pairwise, permutations
from unittest import TestCase

from bench_harness.local_alignment import evaluate, measure
from scripts.alignment_reference import evaluate as decimal_alignment


def first_positions(words):
    return {word: words.index(word) for word in set(words)}


def enumerate_m2(words, speakers, *, keep_first_positions=True):
    """Count distinct words-only orders satisfying the fixed margins and first positions."""
    def margins(order):
        return Counter(zip(speakers, order, strict=True))

    observed_margins = margins(words)
    observed_first = first_positions(words)
    orders = [
        trial for trial in set(permutations(words))
        if margins(trial) == observed_margins
        and (not keep_first_positions or first_positions(trial) == observed_first)
    ]
    return tuple(
        Fraction(sum(trial[i] == trial[i + 1] for trial in orders), len(orders))
        for i in range(len(words) - 1)
    )


def average(values):
    return sum(values, Fraction()) / len(values)


def direct_alignment(words, speakers, units, probabilities):
    """Rotate marks by splicing and subtract the mean over the full orbit."""
    offsets = range(-3, 4)
    totals = Counter()
    counts = Counter()
    residual = tuple(int(a == b) - p for (a, b), p in zip(pairwise(words), probabilities))
    for _, group in groupby(range(len(words)), key=speakers.__getitem__):
        positions = tuple(group)[:-1]
        if not positions:
            continue
        marks = tuple(units[i] != units[i + 1] for i in positions)
        values = tuple(residual[i] for i in positions)
        orbit = [
            sum(value for flag, value in zip(marks[-k:] + marks[:-k], values) if flag)
            for k in range(len(positions))
        ]
        orbit_mean = average(orbit)
        totals["composition"] += orbit_mean
        for offset in offsets:
            totals[f"shift_{offset}"] += orbit[offset % len(orbit)] - orbit_mean
        marked = sum(marks)
        totals["weight"] += Fraction(marked * marks.count(False), len(positions))
        counts["pairs"] += len(positions)
        counts["breaks"] += marked
        for j, triple in enumerate(zip(marks, marks[1:], marks[2:]), start=1):
            if triple == (False, True, False):
                counts["isolated"] += 1
                totals["isolated"] += values[j] - average((values[j - 1], values[j + 1]))
    return counts, totals


class LocalAlignmentTest(TestCase):
    def test_both_paths_match_exhaustive_conditioning_and_rotations(self):
        fixtures = (
            ("aababaab", "AAAAAAAA", (0, 0, 1, 1, 1, 2, 2, 2)),
            ("ababbaba", "AAABBBBA", (0, 1, 1, 2, 2, 3, 3, 4)),
            ("aabacbaca", "AAAAABBAA", (0, 0, 1, 1, 2, 3, 3, 4, 4)),
            ("aaaba", "ABABA", (0, 1, 2, 3, 4)),
        )
        for words, speakers, units in fixtures:
            with self.subTest(words=words, speakers=speakers):
                expected = enumerate_m2(words, speakers)
                counts, totals = direct_alignment(words, speakers, units, expected)
                self.check_both_paths(words, speakers, units, expected, counts, totals)

    def check_both_paths(self, words, speakers, units, expected, counts, totals):
        checks = set(totals) | {"isolated", *(f"shift_{d}" for d in range(-3, 4))}
        binary, binary_counts, binary_sums = evaluate(words, speakers, units)
        decimal, decimal_counts, decimal_sums = decimal_alignment(words, speakers, units)
        with localcontext() as context:
            context.prec = 60
            for found, independent, exact in zip(binary, decimal, expected, strict=True):
                self.assertAlmostEqual(found, float(exact), delta=1e-14)
                self.assert_decimal_fraction(independent, exact)
            self.assertEqual(binary_counts, decimal_counts)
            for key in ("pairs", "breaks", "isolated"):
                self.assertEqual(binary_counts[key], counts[key])
            for key in checks:
                self.assertAlmostEqual(binary_sums[key], float(totals[key]), delta=1e-14)
                self.assert_decimal_fraction(decimal_sums[key], totals[key])
        break_excess = binary_counts["break_matches"] - binary_sums["reference_breaks"]
        self.assertAlmostEqual(break_excess, binary_sums["composition"] + binary_sums["shift_0"])
        self.assertAlmostEqual(binary_sums["shift_0"], binary_sums["raw"] - binary_sums["expected"])

    def assert_decimal_fraction(self, independent, exact):
        expected = Decimal(exact.numerator) / exact.denominator
        self.assertLess(abs(independent - expected), Decimal("1e-46"))

    def test_late_introduction_fixture_rejects_unconstrained_first_positions(self):
        words, speakers = "aabacbaca", "AAAAABBAA"
        locked = enumerate_m2(words, speakers)
        with_margins_only = enumerate_m2(words, speakers, keep_first_positions=False)
        self.assertEqual(locked[0], Fraction(1))
        self.assertGreater(locked[0], with_margins_only[0])
        found, _, _ = evaluate(words, speakers, tuple(range(len(words))))
        self.assertEqual(found[0], 1.0)

    def test_planted_signed_alignment_and_flat_run_support(self):
        words, speakers = "abbaabcdef", "AAAAAABBBB"
        probability = [0.25] * (len(words) - 1)
        positive_units = (0, 0, 1, 1, 2, 2, 3, 3, 4, 4)
        negative_units = (0, 0, 0, 1, 1, 2, 3, 3, 4, 4)
        counts, positive = measure(words, speakers, positive_units, probability)
        self.assertEqual(counts["flat_mixed_runs"], 1)
        self.assertEqual(counts["mixed_pairs"], 8)
        self.assertAlmostEqual(positive["weight"], 6 / 5 + 2 / 3)
        self.assertAlmostEqual(positive["shift_0"], 6 / 5)
        self.assertAlmostEqual(positive["isolated"], 2)
        _, negative = measure(words, speakers, negative_units, probability)
        self.assertAlmostEqual(negative["shift_0"], -4 / 5)
        self.assertLess(negative["isolated"], 0)

    def test_shift_direction_on_asymmetric_repeat(self):
        _, totals = measure("aabc", "AAAA", (0, 0, 1, 1), (0.25,) * 3)
        self.assertAlmostEqual(totals["shift_-1"], 2 / 3)
        self.assertAlmostEqual(totals["shift_1"], -1 / 3)
