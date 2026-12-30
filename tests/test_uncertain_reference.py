"""Synthetic controls for the unknown within-tier boundary reference."""

from collections import Counter
from dataclasses import replace
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
import unittest

from bench_harness.sbc_words import SBCRecording
from scripts.uncertain_reference import reference_unknown


def _enumerate_matches(words: tuple[str, ...], atoms: tuple[str, ...]) -> dict[str, Fraction]:
    counts = Counter(words)
    first = {word: words.index(word) for word in counts}
    matches = Counter()
    orders = 0
    for order in product(tuple(counts), repeat=len(words)):
        if Counter(order) != counts or any(order.index(word) != index
                                         for word, index in first.items()):
            continue
        orders += 1
        matches.update(atom for atom, word, next_word in zip(atoms, order, order[1:])
                       if word == next_word)
    return {atom: Fraction(matches[atom], orders) for atom in ("miss", "hit", "same", "change")}


class UncertainReferenceTests(unittest.TestCase):
    def test_nontrivial_repeat_and_nonrepeat_weights(self):
        words = tuple("abaabba")
        atoms = ("miss", "miss", "hit", "same", "change", "miss")
        record = SBCRecording("synthetic", words, (0, 0, 0, 0, 0, 1, 1),
                              (1, 1, 1, 1, 2, 4, 4), {})
        exact = _enumerate_matches(words, atoms)
        self.assertTrue(0 < exact["hit"] < 1)
        self.assertTrue(0 < exact["miss"] < 3)
        self.assertEqual(exact["hit"], Fraction(2, 5))
        self.assertEqual(exact["miss"], Fraction(4, 5))

        got = reference_unknown(record, precision=43)
        self.assertEqual({atom: cell["opportunities"] for atom, cell in got.items()},
                         {"miss": 3, "hit": 1, "same": 1, "change": 1})
        self.assertEqual({atom: cell["observed_count"] for atom, cell in got.items()},
                         {"miss": 0, "hit": 1, "same": 0, "change": 1})
        with localcontext() as context:
            context.prec = 43
            for atom, value in exact.items():
                target = Decimal(value.numerator) / value.denominator
                self.assertLess(abs(got[atom]["m1_expected_count"] - target), Decimal("1e-40"))

    def test_boundary_classes_stay_fixed_for_every_binary_order(self):
        for words in product("ab", repeat=5):
            record = SBCRecording("synthetic", words, (0, 0, 0, 1, 1), (0, 1, 1, 2, 2), {})
            atoms = ("same", "hit" if words[1] == words[2] else "miss",
                     "change", "hit" if words[3] == words[4] else "miss")
            exact = _enumerate_matches(words, atoms)
            got = reference_unknown(record, precision=36)
            with self.subTest(words=words), localcontext() as context:
                context.prec = 36
                for atom, value in exact.items():
                    self.assertEqual(got[atom]["opportunities"], atoms.count(atom))
                    target = Decimal(value.numerator) / value.denominator
                    self.assertLess(abs(got[atom]["m1_expected_count"] - target), Decimal("1e-33"))

    def test_no_eligible_pairs(self):
        for words in ((), ("a",)):
            indices = (0,) * len(words)
            record = SBCRecording("synthetic", words, indices, indices, {})
            got = reference_unknown(record, precision=42)
            self.assertEqual(set(got), {"miss", "hit", "same", "change"})
            for atom in got.values():
                self.assertEqual(atom, {
                    "opportunities": 0, "observed_count": 0, "m1_expected_count": Decimal(0),
                })

    def test_misaligned_input(self):
        record = SBCRecording("synthetic", ("a", "a"), (0, 0), (0, 0), {})
        for fields, expected in (
            ({"units": (0,)}, "misaligned"),
            ({"speakers": ()}, "misaligned"),
            ({"speakers": (0, 1)}, "inconsistent speaker"),
            ({"units": (1, 0)}, "out of order"),
        ):
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, expected):
                reference_unknown(replace(record, **fields), precision=42)


if __name__ == "__main__":
    unittest.main()
