from itertools import product
import unittest

from bench_harness.speaker_support import support


def _adjacent_matches(words):
    return tuple(left == right for left, right in zip(words, words[1:]))


def _first_positions(values):
    return {value: values.index(value) for value in values}


def _category(movable_pairs=0, increase=False, decrease=False):
    return {"movable_pairs": movable_pairs, "increase": increase, "decrease": decrease}


def _result(admissible_swaps=0, within=None, across=None):
    within = within if within is not None else _category()
    across = across if across is not None else _category()
    return {
        "admissible_swaps": admissible_swaps,
        "movable_pairs": within["movable_pairs"] + across["movable_pairs"],
        "within": within,
        "across": across,
    }


def _direct_support(words, speakers, within, *, freeze_per_speaker=False):
    """Try full candidate orders and recount every pair from scratch."""
    words = tuple(words)
    first = _first_positions(words)
    fixed_keys = tuple(zip(words, speakers)) if freeze_per_speaker else words
    frozen = set(_first_positions(fixed_keys).values())
    before = _adjacent_matches(words)
    eligible = 0
    changed_positions = set()
    deltas = {category: [0] for category in (True, False)}
    for speaker in set(speakers):
        free = [index for index, owner in enumerate(speakers) if owner == speaker and index not in frozen]
        for left, right in zip(free, free[1:]):
            after_words = list(words)
            after_words[left], after_words[right] = after_words[right], after_words[left]
            if tuple(after_words) == words or _first_positions(after_words) != first:
                continue
            eligible += 1
            after = _adjacent_matches(after_words)
            changed_positions.update(index for index, pair in enumerate(zip(before, after)) if pair[0] != pair[1])
            for category, totals in deltas.items():
                positions = [index for index, entry in enumerate(within) if entry == category]
                totals.append(sum(after[index] for index in positions) - sum(before[index] for index in positions))

    categories = {
        category: _category(
            sum(within[index] == category for index in changed_positions),
            max(totals) > 0,
            min(totals) < 0,
        )
        for category, totals in deltas.items()
    }
    return _result(eligible, categories[True], categories[False])


class SpeakerSupportTests(unittest.TestCase):
    def test_length_and_mask_validation(self):
        for words, speakers, mask in [
            ("A", "", ()),
            ("AB", "SS", ()),
            ("", "", (True,)),
            ("AB", "SS", (True, False)),
            ("AB", "SS", (1,)),
            ("AB", "SS", (None,)),
            ("AB", "SS", "1"),
            ("AB", "SS", {True}),
            ("AB", "SS", {True: True}),
        ]:
            with self.subTest(words=words, speakers=speakers, mask=mask):
                with self.assertRaises(ValueError):
                    support(words, speakers, mask)

    def test_empty_singleton_and_frozen_inputs(self):
        for words in ("", "A", "ABCD", "AAAA", "AABAB"):
            with self.subTest(words=words):
                speakers = "SSSS" if words == "AAAA" else "STSTS"[:len(words)]
                mask = tuple(left == right for left, right in zip(speakers, speakers[1:]))
                self.assertEqual(support(words, speakers, mask), _result())
        self.assertEqual(support("AABA", "SSSS", (True,) * 3), _result())

    def test_global_debut_differs_from_per_speaker_first_use(self):
        words, speakers, mask = "ABAABA", "SSTTTT", (True, False, True, True, True)
        expected = _result(2, _category(3, increase=True))
        self.assertEqual(_direct_support(words, speakers, mask), expected)
        self.assertEqual(support(words, speakers, mask), expected)
        self.assertEqual(_direct_support(words, speakers, mask, freeze_per_speaker=True), _result())

    def test_overlapping_swaps_count_distinct_pair_locations(self):
        words, speakers = "ABABABA", "SSSSSSS"
        mask = (True,) * (len(words) - 1)
        expected = _result(4, _category(5, increase=True))
        self.assertEqual(_direct_support(words, speakers, mask), expected)
        self.assertEqual(support(words, speakers, mask), expected)

    def test_category_cancellation_and_direction(self):
        speakers = "112212"
        mask = (True, False, True, False, False)
        for words, within in [
            ("AABABB", _category(1, increase=True)),
            ("AABBBA", _category(1, decrease=True)),
        ]:
            with self.subTest(words=words):
                expected = _result(1, within, _category(2))
                self.assertEqual(_direct_support(words, speakers, mask), expected)
                self.assertEqual(support(words, speakers, mask), expected)

    def test_legal_swap_without_matching_changes(self):
        words, speakers = "ABACABCA", "SSSSSSSS"
        mask = (True,) * (len(words) - 1)
        self.assertEqual(support(words, speakers, mask), _result(3))

    def test_hashable_labels_and_no_input_mutation(self):
        words = [None, ("b",), None, ("b",), ("b",), None]
        speakers = [0, ("speaker",), 0, ("speaker",), 0, ("speaker",)]
        mask = [False] * (len(words) - 1)
        originals = (words.copy(), speakers.copy(), mask.copy())
        self.assertEqual(support(words, speakers, mask), _direct_support(words, speakers, mask))
        self.assertEqual((words, speakers, mask), originals)

    def test_exhaustive_small_inputs_against_full_recounts(self):
        for length in range(6):
            recordings = tuple(product("AB", repeat=length))
            masks = tuple(product((True, False), repeat=max(0, length - 1)))
            for words, speakers, mask in product(recordings, recordings, masks):
                self.assertEqual(
                    support(words, speakers, mask),
                    _direct_support(words, speakers, mask),
                    (words, speakers, mask),
                )


if __name__ == "__main__":
    unittest.main()
