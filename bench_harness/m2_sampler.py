"""Uniform complete word orders under the M2 speaker and first-position constraints."""

from collections import Counter, defaultdict
import operator

import numpy as np


def _prepare(words, speakers):
    """Allocate IDs by first appearance and schedule release of free copies."""
    if len(words) != len(speakers):
        raise ValueError("Word and speaker sequences must have equal lengths.")
    ids = {}
    first = {}
    for index, word in enumerate(words):
        if word not in ids:
            ids[word] = len(ids)
            first[word] = index

    slots = Counter(speakers)
    free = Counter((speaker, word) for index, (speaker, word) in
                   enumerate(zip(speakers, words, strict=True)) if index != first[word])
    releases = defaultdict(list)
    for (speaker, word), count in free.items():
        releases[first[word]].append((speaker, ids[word], count))
    return ids, first, slots, releases


def _sample(words, speakers, draws, rng):
    ids, first, slots, releases = _prepare(words, speakers)
    urn = {speaker: np.empty((count, draws), dtype=np.int32)
           for speaker, count in slots.items()}
    sizes = dict.fromkeys(slots, 0)
    # A position-major layout gives contiguous updates across the draws.
    orders = np.empty((len(words), draws), dtype=np.int32)
    columns = np.arange(draws, dtype=np.intp)

    for index, (speaker, word) in enumerate(zip(speakers, words, strict=True)):
        if index == first[word]:
            orders[index] = ids[word]
            for owner, word_id, count in releases.get(index, ()):
                start = sizes[owner]
                urn[owner][start:start + count] = word_id
                sizes[owner] += count
            continue

        pool = urn[speaker]
        last = sizes[speaker] - 1
        if last < 0:
            raise RuntimeError("M2 sampling encountered an empty eligible urn.")
        if last == 0:
            orders[index] = pool[0]
        else:
            selected = rng.integers(last + 1, size=draws)
            orders[index] = pool[selected, columns]
            pool[selected, columns] = pool[last]
        sizes[speaker] = last

    if any(sizes.values()):
        raise RuntimeError("M2 sampling left free copies in an urn.")
    return orders.T


def draw(words, speakers, draws, seed):
    """Generate a (draws, words) int32 array using the PCG64 generator.

    Word IDs start at zero in original first-appearance order. Each first slot
    releases its word's remaining copies into the appropriate speaker urns.
    At every free slot, one eligible copy is chosen uniformly and removed.

    The number of eligible copies at each draw depends only on the fixed
    release and slot schedules. Each compatible labelled order consequently
    has the same path probability. A word order has the product of factorials
    of the per-speaker free word counts as its number of labelled lifts, which
    is constant across compatible orders.
    """
    draws = operator.index(draws)
    if draws < 1:
        raise ValueError("At least one draw is required.")
    return _sample(words, speakers, draws, np.random.Generator(np.random.PCG64(seed)))
