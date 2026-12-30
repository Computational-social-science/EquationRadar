"""Exhaustively enumerate small speaker-coded word recordings.

Each output row describes one original (word, speaker) sequence pair. Its
count and edge-match probabilities summarize all pairs with the same speaker
sequence, the same joint speaker/word counts, and the same whole-recording
first position for each word.
"""

from fractions import Fraction
from itertools import product


def _validate(name, value, minimum):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


def _signature(words, speakers, alphabet, codes):
    """Return the stipulated invariants for one fixed speaker sequence."""
    joint_counts = [0] * (codes * alphabet)
    first_positions = [None] * alphabet
    for position, (word, speaker) in enumerate(zip(words, speakers)):
        joint_counts[speaker * alphabet + word] += 1
        if first_positions[word] is None:
            first_positions[word] = position
    return tuple(joint_counts), tuple(first_positions)


def cases(length, alphabet=2, codes=2):
    """Yield ``(words, speakers, count, matches)`` for every sequence pair.

    ``words`` and ``speakers`` are tuples of integer symbols. ``count`` is
    the exact number of pairs in the invariant group. ``matches`` contains,
    for each adjacent edge, the exact probability that its two words are
    equal when a member of that group is selected uniformly.

    Enumeration retains members for only one speaker sequence at a time.
    The empty recording has one empty pair, in a singleton group.
    """
    _validate("length", length, 0)
    _validate("alphabet", alphabet, 1)
    _validate("codes", codes, 1)

    def enumerate_cases():
        for speakers in product(range(codes), repeat=length):
            groups = {}
            for words in product(range(alphabet), repeat=length):
                signature = _signature(words, speakers, alphabet, codes)
                groups.setdefault(signature, []).append(words)

            for members in groups.values():
                count = len(members)
                matches = tuple(
                    Fraction(sum(words[edge] == words[edge + 1]
                                 for words in members), count)
                    for edge in range(max(0, length - 1))
                )
                for words in members:
                    yield words, speakers, count, matches

    return enumerate_cases()
