"""Independent finite checks for the speaker-coded enumeration fixture."""

from collections import defaultdict
from fractions import Fraction
from itertools import product
import unittest

from scripts.speaker_cases import cases


def exhaustive_oracle(length, alphabet, codes):
    """Rebuild groups by direct pair enumeration, independently of the API."""
    records = []
    for speaker_tuple in product(range(codes), repeat=length):
        for word_tuple in product(range(alphabet), repeat=length):
            joint = tuple(
                sum(speaker_tuple[i] == speaker and word_tuple[i] == word
                    for i in range(length))
                for speaker in range(codes)
                for word in range(alphabet)
            )
            first = tuple(
                next((i for i, token in enumerate(word_tuple) if token == word), None)
                for word in range(alphabet)
            )
            records.append((word_tuple, speaker_tuple, (joint, first)))

    groups = defaultdict(list)
    for words, speakers, key in records:
        groups[speakers, key].append(words)

    expected = {}
    for words, speakers, key in records:
        members = groups[speakers, key]
        expected[words, speakers] = (
            len(members),
            tuple(Fraction(sum(member[i] == member[i + 1] for member in members),
                           len(members)) for i in range(max(0, length - 1))),
        )
    return expected


def global_only_key(words):
    """Invariant that deliberately ignores speaker assignments."""
    counts = tuple(words.count(word) for word in (0, 1))
    first = tuple(next((i for i, token in enumerate(words) if token == word), None)
                  for word in (0, 1))
    return counts, first


def speaker_local_first(words, speakers, codes, alphabet):
    """First position of each word within each speaker's subsequence."""
    return tuple(
        next((i for i, (token, code) in enumerate(zip(words, speakers))
              if token == word and code == speaker), None)
        for speaker in range(codes)
        for word in range(alphabet)
    )


class SpeakerCases(unittest.TestCase):
    def test_small_domains_match_independent_complete_enumeration(self):
        for length, alphabet, codes in (
                (0, 2, 2), (1, 2, 2), (2, 2, 2), (3, 2, 2), (4, 2, 2)):
            with self.subTest(length=length, alphabet=alphabet, codes=codes):
                expected = exhaustive_oracle(length, alphabet, codes)
                observed = {
                    (words, speakers): (count, matches)
                    for words, speakers, count, matches in cases(length, alphabet, codes)
                }
                self.assertEqual(observed, expected)
                self.assertEqual(len(observed), (alphabet * codes) ** length)

    def test_empty_recording_is_one_empty_singleton(self):
        self.assertEqual(list(cases(0)), [((), (), 1, ())])

    def test_rejects_non_integer_and_out_of_range_arguments(self):
        for args in ((-1, 2, 2), (1, 0, 2), (1, 2, 0),
                     (True, 2, 2), (1, False, 2), (1, 2, 2.0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                cases(*args)

    def test_global_first_positions_do_not_pin_each_speakers_own_first(self):
        # At code-0 positions 2 and 3, word 1 moves while all stipulated
        # invariants stay fixed. Pinning each speaker's first would split it.
        speakers = (0, 1, 0, 0)
        left = (0, 1, 1, 0)
        right = (0, 1, 0, 1)
        oracle = exhaustive_oracle(4, 2, 2)
        self.assertEqual(oracle[left, speakers], oracle[right, speakers])
        self.assertNotEqual(speaker_local_first(left, speakers, 2, 2),
                            speaker_local_first(right, speakers, 2, 2))
        self.assertEqual(oracle[left, speakers][0], 2)

    def test_ignoring_codes_merges_a_pair_that_joint_counts_separate(self):
        speakers = (0, 1, 0, 1)
        left = (0, 1, 1, 0)
        right = (0, 1, 0, 1)
        oracle = exhaustive_oracle(4, 2, 2)
        self.assertEqual(global_only_key(left), global_only_key(right))
        self.assertNotEqual(oracle[left, speakers], oracle[right, speakers])
        self.assertEqual((oracle[left, speakers][0], oracle[right, speakers][0]), (1, 1))


if __name__ == "__main__":
    unittest.main()
