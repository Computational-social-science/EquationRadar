"""Synthetic alignment and direct conditional enumeration for the reference."""

from collections import Counter
from dataclasses import replace
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
import unittest

from bench_harness.sbc_words import SBCRecording, _parse_recording
from scripts.boundary_reference import reference_partition


def _chat(body: str) -> bytes:
    return f"@UTF8\n@Begin\n{body}\n@End".encode("utf-8")


def _condition(words: tuple[str, ...]) -> tuple[tuple[str, int, int], ...]:
    return tuple(sorted((word, count, words.index(word))
                        for word, count in Counter(words).items()))


def _exact_expectations(words: tuple[str, ...], atoms: tuple[str, ...]) -> dict[str, Fraction]:
    condition = _condition(words)
    totals = Counter()
    orders = 0
    for candidate in product(sorted(set(words)), repeat=len(words)):
        if _condition(candidate) != condition:
            continue
        orders += 1
        totals.update(atom for index, atom in enumerate(atoms)
                      if candidate[index] == candidate[index + 1])
    return {atom: Fraction(totals[atom], orders)
            for atom in ("inside", "moved", "same", "change")}


class BoundaryReferenceTests(unittest.TestCase):
    def test_physical_marks_and_local_indices(self):
        raw = _chat(
            "*Q:\t&=event \x150_0\x15\n"
            "*A:\ta a \x15100_200\x15 b\n"
            "\tb [=! a] \x15100_150\x15 \x15100_100\x15 a \x1510_50\x15\n"
            "%com:\tignored \x15not-a-mark\x15\n"
            "\tignored continuation\n"
            "*A:\ta \x1550_50\x15\n"
            "\tb \x1540_60\x15\n"
            "*B:\tb a \x1550_90\x15"
        )
        record = SBCRecording("synthetic", tuple("aabbaabba"), (1,) * 7 + (2,) * 2,
                              (1,) * 5 + (2,) * 2 + (3,) * 2, {})
        self.assertEqual(record.words, _parse_recording("synthetic", raw).words)
        atoms = ("inside", "moved", "inside", "moved", "same", "moved", "change", "inside")
        expected = _exact_expectations(record.words, atoms)
        got = reference_partition(record, raw, precision=50)
        self.assertEqual(
            {atom: pair["opportunities"] for atom, pair in got.items()},
            {"inside": 3, "moved": 3, "same": 1, "change": 1},
        )
        self.assertEqual(
            {atom: pair["observed_count"] for atom, pair in got.items()},
            {"inside": 2, "moved": 0, "same": 1, "change": 1},
        )
        with localcontext() as context:
            context.prec = 50
            for atom, rational in expected.items():
                target = Decimal(rational.numerator) / rational.denominator
                self.assertLess(abs(got[atom]["m1_expected_count"] - target), Decimal("1e-47"))

    def test_complete_binary_sequences_and_boundary_classes(self):
        templates = (
            ("*A:\t{} {}\x150_1\x15 {}\x151_2\x15\n*A:\t{}\x152_3\x15\n*B:\t{}\x153_4\x15",
             ("inside", "moved", "same", "change")),
            ("*A:\t{}\x150_1\x15\n*B:\t{}\x151_2\x15\n*B:\t{} {}\x152_3\x15 {}\x153_4\x15",
             ("change", "same", "inside", "moved")),
        )
        for words in product("ab", repeat=5):
            for template, atoms in templates:
                raw = _chat(template.format(*words))
                got = reference_partition(_parse_recording("synthetic", raw), raw)
                expected = _exact_expectations(words, atoms)
                with self.subTest(words=words, atoms=atoms), localcontext() as context:
                    context.prec = 42
                    for atom, rational in expected.items():
                        target = Decimal(rational.numerator) / rational.denominator
                        self.assertLess(
                            abs(got[atom]["m1_expected_count"] - target), Decimal("1e-39"),
                        )
                        self.assertEqual(got[atom]["opportunities"], atoms.count(atom))

    def test_first_positions_force_a_repeat_that_counts_alone_do_not(self):
        raw = _chat("*A:\ta a \x150_1\x15 b \x151_2\x15\n*A:\ta \x152_3\x15\n*B:\tb \x153_4\x15")
        got = reference_partition(_parse_recording("synthetic", raw), raw)
        self.assertEqual(got["inside"]["m1_expected_count"], Decimal(1))
        self.assertNotEqual(got["inside"]["m1_expected_count"], Decimal("0.4"))

    def test_empty_word_view_and_singleton(self):
        for text in ("&=event", "a"):
            raw = _chat(f"*A:\t{text} \x151_1\x15")
            got = reference_partition(_parse_recording("synthetic", raw), raw)
            self.assertEqual(len(got), 4)
            for atom in got.values():
                self.assertEqual(atom, {
                    "opportunities": 0, "observed_count": 0, "m1_expected_count": Decimal(0),
                })

    def test_invalid_mark_or_unmarked_words(self):
        raw = _chat("*A:\ta \x150_9\x15")
        record = _parse_recording("synthetic", raw)
        cases = (
            ("*A:\ta \x1510_9\x15", "end precedes"),
            ("*A:\ta \x150-9\x15", "Malformed CHAT media mark"),
            ("*A:\ta \x150_9", "Unpaired CHAT media delimiter"),
            ("*A:\ta", "Retained words"),
            ("*A:\ta \x150_9\x15 a", "Retained words"),
            ("*A:\ta \x150_9\x15\n\ta", "Retained words"),
        )
        for body, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                reference_partition(record, _chat(body))

    def test_mapping_disagreements(self):
        raw = _chat("*A:\ta \x150_9\x15")
        record = _parse_recording("synthetic", raw)
        for update in ({"words": ("b",)}, {"units": (1,)}, {"speakers": (1,)},
                       {"units": ()}, {"words": ("a", "a"), "speakers": (0, 0), "units": (0, 0)}):
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, "aligned|alignment"):
                reference_partition(replace(record, **update), raw)


if __name__ == "__main__":
    unittest.main()
