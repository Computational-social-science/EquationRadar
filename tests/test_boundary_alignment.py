"""Finite M2 control for same-code boundary attribution and local alignment."""

from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
from statistics import mean
import sys
import unittest


WORDS = "ABAAAABBABABB"
CODES = "3411114222212"
# Each edge index refers to the zero-based position of its left word.
FIRST_RUN = frozenset((2, 3, 4))
SECOND_RUN = frozenset((7, 8, 9))


def first_positions(words):
    return {word: words.index(word) for word in set(words)}


def members_of_m2():
    """Filter all binary strings by the fixed per-code counts and global debuts."""
    types = sorted(set(WORDS))
    counts = Counter(zip(CODES, WORDS, strict=True))
    debuts = first_positions(WORDS)
    members = []
    for candidate in product(types, repeat=len(WORDS)):
        if Counter(zip(CODES, candidate, strict=True)) == counts:
            if first_positions(candidate) == debuts:
                members.append(candidate)
    return members


def matches(words):
    return tuple(left == right for left, right in zip(words[:-1], words[1:], strict=True))


def alignment(residuals, run_edges, boundary_edges):
    boundary_mean = mean(residuals[edge] for edge in run_edges & boundary_edges)
    internal_mean = mean(residuals[edge] for edge in run_edges - boundary_edges)
    return boundary_mean - internal_mean


def match_totals(edges, observed, expected):
    return len(edges), sum(observed[edge] for edge in edges), sum(expected[edge] for edge in edges)


class BoundaryAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.members = members_of_m2()
        cls.probabilities = tuple(
            Fraction(sum(edge_matches), len(cls.members))
            for edge_matches in zip(*(matches(member) for member in cls.members), strict=True)
        )

    def test_direct_enumeration_agrees_with_exact_reference(self):
        from bench_harness.speaker_order import speaker_order

        self.assertEqual(len(set(WORDS)), 2)
        self.assertEqual(len(self.members), 50)
        self.assertIn(tuple(WORDS), self.members)
        reference = speaker_order(WORDS, CODES, exact=True)
        self.assertEqual(reference.orders, len(self.members))
        self.assertEqual(reference.probabilities, self.probabilities)
        self.assertTrue(all(isinstance(value, Fraction) for value in reference.probabilities))

    def test_crossing_excess_and_pooling_without_within_run_alignment(self):
        observed = matches(WORDS)
        expected = self.probabilities
        residuals = tuple(match - p for match, p in zip(observed, expected, strict=True))
        code_changes = {
            edge for edge, same_code in enumerate(matches(CODES)) if not same_code
        }
        same_code = FIRST_RUN | SECOND_RUN
        self.assertEqual(code_changes, set(range(len(WORDS) - 1)) - same_code)

        configurations = list(product(combinations(sorted(FIRST_RUN), 2), sorted(SECOND_RUN)))
        self.assertEqual(len(configurations), 9)
        for first_boundaries, second_boundary in configurations:
            boundaries = set(first_boundaries) | {second_boundary}
            with self.subTest(boundaries=boundaries):
                within_tier = match_totals(same_code - boundaries, observed, expected)
                same_code_crossings = match_totals(boundaries, observed, expected)
                code_crossing_totals = match_totals(code_changes, observed, expected)
                self.assertEqual(within_tier, (3, 1, Fraction(7, 5)))
                self.assertEqual(same_code_crossings, (3, 2, Fraction(8, 5)))
                self.assertEqual(code_crossing_totals, (6, 2, Fraction(47, 25)))

                all_crossings = boundaries | code_changes
                crossing_excess = sum(residuals[edge] for edge in all_crossings)
                same_code_excess = sum(residuals[edge] for edge in boundaries)
                self.assertEqual(Fraction(len(boundaries), len(all_crossings)), Fraction(1, 3))
                self.assertEqual(same_code_excess / crossing_excess, Fraction(10, 13))
                self.assertEqual(alignment(residuals, FIRST_RUN, boundaries), 0)
                self.assertEqual(alignment(residuals, SECOND_RUN, boundaries), 0)
                # Unequal boundary rates mix runs with different mean residuals.
                self.assertEqual(alignment(residuals, same_code, boundaries), Fraction(4, 15))

    def test_positive_control_is_sensitive_to_boundary_placement(self):
        # Swap one-based sites 6 and 12, both code 1, to change the first run to AAAB.
        control = list(WORDS)
        control[5], control[11] = control[11], control[5]
        self.assertIn(tuple(control), self.members)
        residuals = tuple(
            match - p for match, p in zip(matches(control), self.probabilities, strict=True)
        )
        run_mean = mean(residuals[edge] for edge in FIRST_RUN)
        for first_boundaries in combinations(sorted(FIRST_RUN), 2):
            with self.subTest(first_boundaries=first_boundaries):
                boundaries = set(first_boundaries) | {min(SECOND_RUN)}
                centered_sum = sum(residuals[edge] - run_mean for edge in first_boundaries)
                if FIRST_RUN - boundaries == {4}:
                    self.assertEqual(centered_sum, Fraction(2, 3))
                    self.assertEqual(alignment(residuals, FIRST_RUN, boundaries), 1)
                else:
                    self.assertEqual(centered_sum, Fraction(-1, 3))
                    self.assertEqual(alignment(residuals, FIRST_RUN, boundaries), Fraction(-1, 2))
                self.assertEqual(alignment(residuals, SECOND_RUN, boundaries), 0)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    unittest.main()
