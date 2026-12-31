"""Synthetic controls for speaker-run alignment and cyclic boundary shifts."""

from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import pairwise
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from scripts.alignment_reference import evaluate


class AlignmentReferenceTests(TestCase):
    def test_all_run_types_and_explicit_boundary_permutations(self):
        words = ("a", "a", "b", "c", "c", "d", "d", "d", "e", "f", "g", "g", "g", "h")
        speakers = ("A",) * 6 + ("B",) + ("A",) * 3 + ("C",) * 2 + ("D",) * 2
        units = (0, 0, 1, 1, 1, 2, 3, 4, 5, 5, 6, 7, 8, 8)
        probabilities = tuple(map(Decimal, (
            ".10", ".20", ".30", ".40", ".50", ".99", ".98",
            ".25", ".25", ".97", ".60", ".96", ".80",
        )))
        reference = SimpleNamespace(probabilities=probabilities)

        with patch("scripts.alignment_reference.reference_order", return_value=reference) as order:
            returned, counts, sums = evaluate(words, speakers, units, precision=42)
        order.assert_called_once_with(words, speakers, precision=42)
        self.assertIs(returned, probabilities)
        self.assertEqual(counts, {
            "words": 14, "runs": 5, "singletons": 1, "pairs": 9,
            "breaks": 4, "matches": 3, "break_matches": 1,
            "all_break_runs": 1, "no_break_runs": 1, "mixed_runs": 2,
            "mixed_pairs": 7, "mixed_breaks": 3, "flat_runs": 3,
            "flat_mixed_runs": 1, "isolated": 1,
        })

        expected = {
            "weight": "1.70", "reference": "3.40", "reference_breaks": "1.55",
            "composition": ".35", "raw": "-.80", "expected": ".10", "isolated": "-.50",
            "shift_-3": ".20", "shift_-2": "-1.00", "shift_-1": "1.30",
            "shift_0": "-.90", "shift_1": ".40", "shift_2": ".20", "shift_3": "-1.00",
        }
        self.assertEqual(sums.keys(), expected.keys())
        for key, value in sums.items():
            with self.subTest(key=key):
                self.assertIsInstance(value, Decimal)
                self.assertLess(abs(value - Decimal(expected[key])), Decimal("1e-40"))

        # Directly sum the centered coefficients for each enumerated rotation.
        permutations = {
            -3: (0, 1, 0, 1, 0),
            -2: (0, 0, 1, 0, 1),
            -1: (1, 0, 0, 1, 0),
            0: (0, 1, 0, 0, 1),
            1: (1, 0, 1, 0, 0),
            2: (0, 1, 0, 1, 0),
            3: (0, 0, 1, 0, 1),
        }
        residuals = tuple(map(Fraction, (".9", "-.2", "-.3", ".6", "-.5")))
        for shift, flags in permutations.items():
            contrast = sum((flag - Fraction(2, 5)) * residual
                           for flag, residual in zip(flags, residuals))
            self.assertEqual(contrast, Fraction(expected[f"shift_{shift}"]))

        # Reversing the rotation sign gives a different result on this fixture.
        self.assertGreater(abs(sums["shift_1"] - Decimal(expected["shift_-1"])), Decimal(".8"))
        # Including speaker changes counts three extra boundary matches.
        crossing_included = sum(
            left_word == right_word and left_unit != right_unit
            for (left_word, left_unit), (right_word, right_unit) in pairwise(zip(words, units))
        )
        self.assertEqual(crossing_included, 4)
        self.assertNotEqual(counts["break_matches"], crossing_included)

        # Closing each nonsingleton run adds three false boundaries.
        run_ends = ((0, 5), (7, 9), (10, 11), (12, 13))
        wrap_breaks = sum(units[first] != units[last] for first, last in run_ends)
        self.assertEqual(wrap_breaks, 3)
        self.assertNotEqual(counts["breaks"], 4 + wrap_breaks)

        # A flat mixed run contributes zero contrast but positive support.
        self.assertNotEqual(counts["mixed_pairs"], 5)
        self.assertNotEqual(sums["weight"], Decimal("1.20"))

    def test_locked_m2_full_recording_keeps_crossing_probabilities(self):
        words = ("x", "y", "x", "y", "x")
        speakers = ("A", "A", "B", "A", "A")
        units = (0, 1, 1, 2, 2)
        probabilities, counts, sums = evaluate(words, speakers, units)
        self.assertEqual(probabilities, (Decimal(0), Decimal(0), Decimal(".5"), Decimal(0)))
        self.assertEqual(counts["pairs"], 2)
        self.assertEqual(counts["singletons"], 1)
        self.assertEqual(counts["all_break_runs"], 1)
        self.assertEqual(counts["no_break_runs"], 1)
        self.assertTrue(all(value == 0 for value in sums.values()))

    def test_flat_threshold_and_input_length(self):
        words = tuple("abcdef")
        speakers = ("A",) * 3 + ("B",) * 3
        units = (0, 1, 1, 2, 3, 3)
        probabilities = tuple(map(Decimal, (".25", ".2500000001", ".9", ".25", ".2500000001001")))
        with localcontext() as caller:
            caller.prec = 6
            with patch("scripts.alignment_reference.reference_order",
                       return_value=SimpleNamespace(probabilities=probabilities)):
                _, counts, sums = evaluate(words, speakers, units)
            self.assertEqual(caller.prec, 6)
        self.assertEqual(counts["mixed_runs"], 2)
        self.assertEqual(counts["flat_mixed_runs"], 1)
        self.assertEqual(sums["weight"], Decimal(1))
        self.assertEqual(sums["shift_0"], Decimal(".00000000010005"))

        for bad_input in (((), (), ()), (("a",), ("A",), (0,)), (("a", "b"), ("A",), (0, 1)),
                          (("a", "b"), ("A", "B"), (0,))):
            with self.subTest(bad_input=bad_input), self.assertRaises(ValueError):
                evaluate(*bad_input)

    def test_singletons_only_return_decimal_zeros(self):
        probabilities, counts, sums = evaluate(("x", "x"), ("A", "B"), (1, 2))
        self.assertEqual(probabilities, (Decimal(1),))
        self.assertEqual(counts["singletons"], 2)
        self.assertEqual(counts["pairs"], 0)
        self.assertTrue(all(isinstance(value, Decimal) and value == 0 for value in sums.values()))
