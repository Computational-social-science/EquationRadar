from dataclasses import FrozenInstanceError
from fractions import Fraction
import math
import unittest

from bench_harness.speaker_order import speaker_order
from bench_harness.word_order import adjacent_expectations, analyze


class SpeakerOrderTests(unittest.TestCase):
    def check_orders(self, words, speakers, probabilities, orders):
        exact = speaker_order(words, speakers, exact=True)
        self.assertEqual(exact.probabilities, probabilities)
        self.assertTrue(all(isinstance(value, Fraction) for value in exact.probabilities))
        self.assertEqual(exact.orders, orders)
        self.assertEqual(exact.log2_orders, math.log2(orders))

        approximate = speaker_order(words, speakers)
        self.assertIsNone(approximate.orders)
        self.assertAlmostEqual(approximate.log2_orders, exact.log2_orders, delta=1e-10)
        self.assertEqual(len(approximate.probabilities), len(probabilities))
        for value, expected in zip(approximate.probabilities, probabilities, strict=True):
            self.assertIsInstance(value, float)
            if expected in (0, 1):
                self.assertEqual(value, expected)
            else:
                self.assertAlmostEqual(value, expected, delta=1e-10)

    def test_debut_constrains_global_first_position_only(self):
        # Speaker S has the two pinned debuts. Speaker T may put its single b
        # in any of four positions, including before any a from T.
        quarter = Fraction(1, 4)
        half = Fraction(1, 2)
        self.check_orders("abaaba", "SSTTTT", (0, quarter, half, half, half), 4)
        # Pinning T's observed first use of a at slot 2 would give zero here.
        self.assertNotEqual(speaker_order("abaaba", "SSTTTT", exact=True).probabilities[1], 0)

    def test_free_pairs_between_speakers(self):
        # Each speaker has one a and one b left, with independent orderings.
        self.check_orders("ababba", "ABABAB", (0, *(Fraction(1, 2),) * 4), 4)

    def test_draws_and_later_releases(self):
        # After the later b debut, A can place its b in any of three slots.
        # B's remaining b is forced at slot 4, after using its a at slot 1.
        third = Fraction(1, 3)
        self.check_orders("aababba", "ABBABAA", (1, 0, third, third, third, third), 3)

    def test_speaker_blind_alternative_disagrees(self):
        words = "ababa"
        self.check_orders(words, "SSTST", (0, 0, 0, 0), 1)
        actual = speaker_order(words, "SSTST", exact=True)
        self.assertNotEqual(actual.probabilities, tuple(adjacent_expectations(words, exact=True)))

    def test_one_speaker_agrees_with_m1(self):
        words = ("ababcbaaccabba", "aaaaaaaa", "abcde", "a", "")
        for sequence in words:
            with self.subTest(sequence=sequence):
                reference = analyze(sequence, lags=(1,), exact=True)
                probabilities = tuple(adjacent_expectations(sequence, exact=True))
                self.check_orders(sequence, ("S",) * len(sequence), probabilities, reference.orders_fixed)

    def test_heterogeneous_labels(self):
        words = (0, "b", 0, "b", "b", 0)
        speakers = (("speaker",), 0, ("speaker",), 0, ("speaker",), 0)
        self.check_orders(words, speakers, (0, *(Fraction(1, 2),) * 4), 4)

    def test_empty_mismatch_and_frozen_result(self):
        self.check_orders((), (), (), 1)
        with self.assertRaisesRegex(ValueError, "same length"):
            speaker_order(("a",), ())
        result = speaker_order((), ())
        with self.assertRaises(FrozenInstanceError):
            result.orders = 1


if __name__ == "__main__":
    unittest.main()
