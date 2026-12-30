"""Deterministic witnesses of reorderability under the M2 constraints."""

from __future__ import annotations

from collections.abc import Hashable, Iterator, Sequence
from typing import TypedDict


class _CategorySupport(TypedDict):
    movable_pairs: int
    increase: bool
    decrease: bool


class _SwapSupport(TypedDict):
    admissible_swaps: int
    movable_pairs: int
    within: _CategorySupport
    across: _CategorySupport


def _eligible_swaps(
    word_codes: Sequence[int], speakers: Sequence[Hashable],
) -> Iterator[tuple[int, int]]:
    last_free: dict[Hashable, int] = {}
    for right, (code, speaker) in enumerate(zip(word_codes, speakers, strict=True)):
        if right == code:
            continue
        left = last_free.get(speaker)
        if left is not None and code < left and word_codes[left] != code:
            yield left, right
        last_free[speaker] = right


def _pair_changes(
    word_codes: Sequence[int], left: int, right: int,
) -> Iterator[tuple[int, int]]:
    swapped_codes = {left: word_codes[right], right: word_codes[left]}
    for pair in {left - 1, left, right - 1, right}:
        if 0 <= pair < len(word_codes) - 1:
            first, second = word_codes[pair], word_codes[pair + 1]
            before = first == second
            after = swapped_codes.get(pair, first) == swapped_codes.get(pair + 1, second)
            if before != after:
                yield pair, int(after) - int(before)


def support(
    words: Sequence[Hashable], speakers: Sequence[Hashable], within: Sequence[bool],
) -> _SwapSupport:
    """Witness changes to adjacent equalities through individual legal swaps.

    The caller supplies the pair categories (True for within and False for
    across). Each exchange starts from the observed sequence, and the scan
    covers consecutive free slots in each speaker stream. The movable counts
    are lower bounds across all M2 orders. The signs indicate changes in a
    category's total, including cancellation between affected pairs.
    """
    if len(words) != len(speakers):
        raise ValueError("Words and speakers must have the same length.")
    if not isinstance(within, Sequence) or len(within) != max(0, len(words) - 1):
        raise ValueError("The pair mask must be a sequence with one entry per adjacent pair.")
    if any(type(category) is not bool for category in within):
        raise ValueError("The pair mask must contain only bool values.")

    first_positions: dict[Hashable, int] = {}
    word_codes = [first_positions.setdefault(word, index) for index, word in enumerate(words)]
    categories: dict[bool, _CategorySupport] = {
        True: {"movable_pairs": 0, "increase": False, "decrease": False},
        False: {"movable_pairs": 0, "increase": False, "decrease": False},
    }
    movable: set[int] = set()
    admissible = 0
    for left, right in _eligible_swaps(word_codes, speakers):
        admissible += 1
        changes = {True: 0, False: 0}
        for pair, change in _pair_changes(word_codes, left, right):
            if pair not in movable:
                movable.add(pair)
                categories[within[pair]]["movable_pairs"] += 1
            changes[within[pair]] += change
        for within_category, stats in categories.items():
            delta = changes[within_category]
            stats["increase"] |= delta > 0
            stats["decrease"] |= delta < 0

    return {
        "admissible_swaps": admissible,
        "movable_pairs": len(movable),
        "within": categories[True],
        "across": categories[False],
    }
