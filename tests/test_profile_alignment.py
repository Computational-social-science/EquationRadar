"""Exhaust a synthetic family with fixed profiles and varying run contrasts."""

import unittest
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import groupby, product

BLOCKS = 10
BLOCK_WORDS = 26
EDGE_COUNT = BLOCKS * BLOCK_WORDS
U = "AAAB"
V = "ABAB"


@dataclass(frozen=True)
class Fixture:
    words: str
    codes: str
    breaks: frozenset[int]  # Zero-based left index of each crossing.


def make_fixture(orientations):
    word_blocks = []
    code_blocks = []
    internal_breaks = set()
    for block, v_first in enumerate(orientations):
        flank = "AB" + f"{block:04b}".translate(str.maketrans("01", "AB"))
        flank_codes = "222333" if block % 2 else "222222"
        first, second = (V, U) if v_first else (U, V)
        word_blocks.append(flank + first + flank + second + flank)
        code_blocks.append(flank_codes + "1111" + flank_codes + "1111" + flank_codes)
        offset = block * BLOCK_WORDS
        internal_breaks.update(offset + edge for edge in (6, 8, 16))

    words = "".join(word_blocks) + "A"
    codes = "".join(code_blocks) + "2"
    code_breaks = {
        left for left, (a, b) in enumerate(zip(codes, codes[1:])) if a != b
    }
    return Fixture(words, codes, frozenset(code_breaks | internal_breaks))


def first_appearances(words):
    return {word: index for index, word in reversed(list(enumerate(words)))}


def word_ngrams(words, length):
    return Counter(words[start:start + length] for start in range(len(words) - length + 1))


def lag_matches(words, lag):
    return sum(a == b for a, b in zip(words, words[lag:]))


def bin_profiles(fixture):
    profiles = tuple(Counter() for _ in range(BLOCKS))
    words, codes = fixture.words, fixture.codes
    for left, (a, b, code_a, code_b) in enumerate(zip(words, words[1:], codes, codes[1:])):
        index = BLOCKS * left // EDGE_COUNT
        crossing = left in fixture.breaks
        profiles[index][a, b, code_a, code_b, crossing] += 1
    return profiles


def bin_totals(profile):
    counts = sum(profile.values())
    matches = sum(count for (a, b, _, _, _), count in profile.items() if a == b)
    crossings = sum(count for (_, _, _, _, crossing), count in profile.items() if crossing)
    return counts, matches, crossings


def run_contrast(fixture, run_start, run_stop, p):
    edges = range(run_start, run_stop - 1)
    residuals = [
        Fraction(fixture.words[left] == fixture.words[left + 1]) - p for left in edges
    ]
    marked = [
        residual for left, residual in zip(edges, residuals) if left in fixture.breaks
    ]
    return sum(marked) - Fraction(len(marked), len(edges)) * sum(residuals)


def block_contrasts(fixture, p):
    contrasts = [Fraction(0) for _ in range(BLOCKS)]
    run_start = 0
    # A crossing annotation can mark an edge inside a maximal same-code run.
    for code, run in groupby(fixture.codes):
        run_stop = run_start + sum(1 for _ in run)
        if code == "1":
            contrast = run_contrast(fixture, run_start, run_stop, p)
            contrasts[run_start // BLOCK_WORDS] += contrast
        run_start = run_stop
    return tuple(contrasts)


class ProfileAlignmentTest(unittest.TestCase):
    def test_orientation_family(self):
        reference = make_fixture((False,) * BLOCKS)
        named_counts = Counter(reference.words)
        debuts = first_appearances(reference.words)
        code_counts = Counter(zip(reference.codes, reference.words))
        ngrams = tuple(word_ngrams(reference.words, length) for length in range(1, 8))
        lag_totals = tuple(lag_matches(reference.words, lag) for lag in range(1, 7))
        profiles = bin_profiles(reference)

        self.assertEqual((len(reference.words), len(reference.codes)), (261, 261))
        self.assertEqual(debuts, {"A": 0, "B": 1})
        self.assertEqual({reference.codes[index] for index in debuts.values()}, {"2"})
        self.assertEqual((code_counts["1", "A"], code_counts["1", "B"]), (50, 30))
        interior_breaks = {
            left for left in reference.breaks if reference.codes[left] == reference.codes[left + 1]
        }
        self.assertEqual(len(interior_breaks), 30)
        self.assertTrue(all(reference.codes[left] == "1" for left in interior_breaks))
        totals = tuple(map(bin_totals, profiles))
        counts, matches, crossings = zip(*totals)
        self.assertEqual(counts, (26,) * BLOCKS)
        self.assertEqual(matches, (14, 8, 8, 8, 8, 2, 8, 8, 14, 8))
        self.assertEqual(crossings, (7, 11) * 5)
        self.assertEqual(lag_totals, (86, 165, 106, 157, 101, 163))

        p = Fraction(50 * 49 + 30 * 29, 80 * 79)
        contrasts = set()
        for orientations in product((False, True), repeat=BLOCKS):
            fixture = make_fixture(orientations)
            context = f"Block orientations {orientations}"
            self.assertEqual(Counter(fixture.words), named_counts, context)
            self.assertEqual(first_appearances(fixture.words), debuts, context)
            self.assertEqual(Counter(zip(fixture.codes, fixture.words)), code_counts, context)
            self.assertEqual(fixture.codes, reference.codes, context)
            self.assertEqual(fixture.breaks, reference.breaks, context)
            for length, expected in enumerate(ngrams, start=1):
                self.assertEqual(word_ngrams(fixture.words, length), expected, context)
            self.assertEqual(
                tuple(lag_matches(fixture.words, lag) for lag in range(1, 7)),
                lag_totals,
                context,
            )
            observed_profiles = bin_profiles(fixture)
            self.assertEqual(observed_profiles, profiles, context)
            self.assertEqual(
                tuple(map(bin_totals, observed_profiles)),
                totals,
                context,
            )

            observed_contrasts = block_contrasts(fixture, p)
            expected = tuple(Fraction(1 if v_first else -1, 3) for v_first in orientations)
            self.assertEqual(observed_contrasts, expected, context)
            contrasts.add(observed_contrasts)

        self.assertEqual(len(contrasts), 1024)

    def test_moving_a_break_changes_the_crossing_profile(self):
        reference = make_fixture((False,) * BLOCKS)
        # Move the mark within the second 4-word run from an AB edge to a BA edge.
        remasked = replace(reference, breaks=(reference.breaks - {16}) | {17})
        original_profiles = bin_profiles(reference)
        changed_profiles = bin_profiles(remasked)
        self.assertEqual(
            tuple(map(bin_totals, original_profiles)),
            tuple(map(bin_totals, changed_profiles)),
        )
        self.assertNotEqual(original_profiles[0], changed_profiles[0])
        self.assertEqual(original_profiles[1:], changed_profiles[1:])


if __name__ == "__main__":
    unittest.main()
