"""Independent enumeration and replay controls for the M2 sampler."""

from collections import Counter
from fractions import Fraction
from itertools import permutations, product
import unittest

import numpy as np

from bench_harness.m2_sampler import _sample, draw


def first_positions(words):
    return {word: words.index(word) for word in set(words)}


def order_signature(words, speakers):
    return first_positions(words), Counter(zip(speakers, words, strict=True))


def eligible_radices(words, speakers):
    """Count unspent eligible copies directly from the original prefix."""
    first = first_positions(words)
    suffix_counts = Counter(zip(speakers, words, strict=True))
    for index, (speaker, word) in enumerate(zip(speakers, words, strict=True)):
        if first[word] < index:
            available = sum(count for (owner, candidate), count in suffix_counts.items()
                            if owner == speaker and first[candidate] < index)
            if available > 1:
                yield available
        suffix_counts[speaker, word] -= 1


class EnumeratedRanks:
    def __init__(self, bounds, ranks):
        self._calls = iter(zip(bounds, ranks, strict=True))

    def integers(self, high, size):
        expected, rank = next(self._calls)
        if high != expected or size != 1:
            raise AssertionError((expected, high, size))
        return np.array([rank], dtype=np.intp)

    def assert_finished(self):
        if next(self._calls, None) is not None:
            raise AssertionError("Sampler skipped a nontrivial selection.")


class SamplerTests(unittest.TestCase):
    def test_exhaustive_paths_match_uniform_brute_force(self):
        cases = (
            ("AAABABA", "xxxyxxx"),
            ("ABABAA", "xxyxyx"),
            ("ABCCBAA", "xyxyxyx"),
            ("AABBBCA", "xxxxxxx"),
            ("AAAA", "xyyz"),
        )
        for words, speakers in cases:
            with self.subTest(words=words, speakers=speakers):
                signature = order_signature(words, speakers)
                compatible = {p for p in set(permutations(words))
                              if order_signature(p, speakers) == signature}
                labels = tuple(dict.fromkeys(words))
                radices = tuple(eligible_radices(words, speakers))
                observed = Counter()
                for ranks in product(*(range(bound) for bound in radices)):
                    rng = EnumeratedRanks(radices, ranks)
                    sample = _sample(words, speakers, 1, rng)[0]
                    rng.assert_finished()
                    observed[tuple(labels[item] for item in sample)] += 1
                self.assertEqual(set(observed), compatible)
                mass = sum(observed.values())
                self.assertTrue(all(Fraction(v, mass) == Fraction(1, len(compatible))
                                    for v in observed.values()))

    def test_wrong_orders_fail_conditioning(self):
        # Swaps leave overall word counts alone. One changes the first B.
        # The other holds first appearances but violates speaker inventories.
        words, speakers = "ABABABB", "xxyxyyx"
        first_wrong, counts_wrong = "AABBABB", "ABBAABB"
        original = order_signature(words, speakers)
        self.assertEqual(Counter(first_wrong), Counter(words))
        self.assertEqual(Counter(counts_wrong), Counter(words))
        self.assertNotEqual(first_positions(first_wrong), original[0])
        self.assertEqual(first_positions(counts_wrong), original[0])
        self.assertNotEqual(order_signature(counts_wrong, speakers)[1], original[1])

    def test_multi_draw_dimensions_invariants_replay_and_change_of_seed(self):
        words, speakers = "CABCABACBCA", "ABAABBBAABA"
        a = draw(words, speakers, 31, 703)
        self.assertEqual(a.shape, (31, 11))
        self.assertEqual(a.dtype, np.dtype(np.int32))
        np.testing.assert_array_equal(a, draw(words, speakers, 31, 703))
        self.assertFalse(np.array_equal(a, draw(words, speakers, 31, 704)))
        labels = tuple(dict.fromkeys(words))
        for row in a:
            sampled = tuple(labels[item] for item in row)
            self.assertEqual(order_signature(sampled, speakers), order_signature(words, speakers))

    def test_empty_and_invalid_inputs(self):
        self.assertEqual(draw([], [], 2, 1).shape, (2, 0))
        with self.assertRaisesRegex(ValueError, "equal lengths"):
            draw(["a"], [], 2, 1)
        with self.assertRaisesRegex(ValueError, "At least one"):
            draw([], [], 0, 1)
        with self.assertRaises(TypeError):
            draw([], [], 1.5, 1)
