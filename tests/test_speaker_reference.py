"""Synthetic exact controls for the reverse-placement speaker reference."""

from collections import Counter
from dataclasses import FrozenInstanceError
from decimal import Context, Decimal, Inexact, ROUND_UP, localcontext
from fractions import Fraction
from itertools import product
from math import log2
from random import Random
import unittest

from scripts.speaker_reference import reference_order


def _enumerated_order(words, speakers):
    """Retain all distinct strings with the specified counts and first positions."""
    vocabulary = tuple(dict.fromkeys(words))
    first_slots = tuple(words.index(word) for word in vocabulary)
    margins = Counter(zip(speakers, words))
    repeats = [0] * (len(words) - 1)
    orders = 0
    for candidate in product(vocabulary, repeat=len(words)):
        if Counter(zip(speakers, candidate)) != margins:
            continue
        if tuple(candidate.index(word) for word in vocabulary) != first_slots:
            continue
        orders += 1
        for slot, (first, second) in enumerate(zip(candidate, candidate[1:])):
            repeats[slot] += first == second
    return orders, tuple(Fraction(matches, orders) for matches in repeats)


class SpeakerReferenceTests(unittest.TestCase):
    def assert_enumeration(self, words, speakers, precision=50):
        observed = reference_order(words, speakers, precision=precision)
        orders, probabilities = _enumerated_order(words, speakers)
        self.assertEqual(observed.orders, orders)
        self.assertEqual(observed.log2_orders, log2(orders))
        with localcontext(Context(prec=precision)):
            expected = tuple(Decimal(value.numerator) / value.denominator for value in probabilities)
        self.assertEqual(observed.probabilities, expected)

    def test_later_speakers_first_use_can_move(self):
        result = reference_order("ababab", "XXYYYY")
        one_third = Decimal("0." + "3" * 50)
        self.assertEqual(result.orders, 6)
        self.assertEqual(result.log2_orders, log2(6))
        self.assertEqual(result.probabilities, (Decimal(0), Decimal("0.5"), *(one_third,) * 3))

    def test_heterogeneous_labels_and_cross_code_pair(self):
        words = (None, ("b",), None, ("b",), None, ("b",))
        speakers = (11, 11, 11, 11, "other", "other")
        result = reference_order(words, speakers)
        self.assertEqual(result.orders, 4)
        self.assertEqual(result.probabilities, tuple(map(Decimal, ("0", ".5", "0", ".5", "0"))))
        self.assert_enumeration(words, speakers)

    def test_empty_and_no_free_slots(self):
        for words, speakers, expected in [
            ("", "", ()),
            ("a", "X", ()),
            ("abc", "XYX", (Decimal(0), Decimal(0))),
        ]:
            with self.subTest(words=words):
                result = reference_order(words, speakers)
                self.assertEqual(result.orders, 1)
                self.assertEqual(result.log2_orders, 0.0)
                self.assertEqual(result.probabilities, expected)
        with self.assertRaises(FrozenInstanceError):
            result.orders = 0

    def test_validation_and_caller_decimal_state(self):
        with self.assertRaisesRegex(ValueError, "same length"):
            reference_order("a", "")
        with self.assertRaises(ValueError):
            reference_order("", "", precision=0)
        with localcontext() as context:
            context.prec = 7
            context.rounding = ROUND_UP
            context.traps[Inexact] = True
            self.assertEqual(
                reference_order("ababab", "XXYYYY", precision=28).probabilities[-1],
                Decimal("0." + "3" * 28),
            )
            self.assertEqual(context.prec, 7)
            self.assertEqual(context.rounding, ROUND_UP)
            self.assertTrue(context.traps[Inexact])

    def test_degenerate_and_switching_pairs(self):
        for words, speakers in [
            ("aaabbcc", "XYXYXYX"),
            ("aababba", "XYXYXYX"),
            ("aaaabba", "XXYYYXY"),
            ("abcabaa", "XYZXYZX"),
            ("abcbaca", "XXXXXXX"),
            ("aaabbbc", "XXXXXXX"),
            ("aaaaaaa", "XYZXYZX"),
            ("abcabaa", "JKLMNOP"),
        ]:
            with self.subTest(words=words, speakers=speakers):
                self.assert_enumeration(words, speakers)

    def test_every_binary_word_and_code_sequence_up_to_five_slots(self):
        for length in range(6):
            for words in product("ab", repeat=length):
                for speakers in product("XY", repeat=length):
                    with self.subTest(words=words, speakers=speakers):
                        self.assert_enumeration(words, speakers, precision=28)

    def test_seeded_three_word_and_code_sequences(self):
        generator = Random(72177)
        for _ in range(100):
            words = tuple(generator.choices("abc", k=7))
            speakers = tuple(generator.choices("XYZ", k=7))
            with self.subTest(words=words, speakers=speakers):
                self.assert_enumeration(words, speakers)
