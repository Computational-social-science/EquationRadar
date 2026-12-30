"""Run the frozen transcript readers and pilot measurements on a finite, invented family."""

from __future__ import annotations

from fractions import Fraction
from itertools import product

from bench_harness.sbc_words import _parse_recording
from bench_harness.speaker_order import speaker_order
from bench_harness.word_order import adjacent_expectations
from scripts.measure_speech import require
from scripts.speaker_pairs import measure_record


def transcript(orientations, *, positive_control=False):
    """Encode tiers directly, keeping all half-open bin joins and their final pair."""
    tiers = []

    def surround(index):
        words = "AB" + "".join("B" if index & (1 << bit) else "A" for bit in (3, 2, 1, 0))
        segments = [("TWO", words)]
        if index % 2:
            segments = [("TWO", words[:3]), ("THREE", words[3:])]
        for code, letters in segments:
            if tiers and tiers[-1][0] == code:
                tiers[-1][1] += letters
            else:
                tiers.append([code, letters])

    for i, reverse in enumerate(orientations):
        u, v = "AAAB", "ABAB"
        if positive_control and i == 0:
            v = "AABB"  # Same counts and endpoints, two extra adjacent matches.
        first, second = (v, u) if reverse else (u, v)
        surround(i)
        tiers.extend([["ONE", first[:1]], ["ONE", first[1:3]], ["ONE", first[3:]]])
        surround(i)
        tiers.extend([["ONE", second[:1]], ["ONE", second[1:]]])
        surround(i)
    tiers.append(["TWO", "A"])  # The last context ends in code THREE.
    lines = [f"*{c}:\t{' '.join(w)} \x15{2*i}_{2*i+1}\x15" for i, (c, w) in enumerate(tiers)]
    return "\n".join(["@Begin", *lines, "@End"]).encode()


def pipeline(orientations, *, positive_control=False):
    raw = transcript(orientations, positive_control=positive_control)
    record = _parse_recording("Constructed transcript", raw)
    require(len(record.words) == 261 and len(set(record.units)) == 91, "Unexpected parsing.")
    results = measure_record(record, raw, affected=False)
    m2 = speaker_order(record.words, record.speakers, exact=True).probabilities
    same = record.speakers[6]
    free_pairs = [p for j, p in enumerate(m2)
                  if record.speakers[j] == record.speakers[j + 1] == same]
    require(free_pairs == [Fraction(83, 158)] * 60, "Wrong probability in a four-word run.")
    return (results.bins, results.m1.tier, results.m2.tier, tuple(adjacent_expectations(record.words)),
            m2, record.speakers, record.units)


def main():
    original = (False,) * 10
    reference = pipeline(original)
    bins = reference[0]
    matches = [b["matches"] for b in bins]
    crossings = [b["crossed"] for b in bins]
    require(matches == [14, 8, 8, 8, 8, 2, 8, 8, 14, 8] and crossings == [7, 11] * 5
            and all(b["pairs"] == 26 for b in bins), "Unexpected position profile.")
    control = pipeline(original, positive_control=True)
    require(control[0][0]["matches"] == matches[0] + 2
            and control[0][1:] == bins[1:] and control[3:] == reference[3:],
            "The positive control did not isolate a change in local repetition.")
    count = 0
    for orientation in product((False, True), repeat=10):
        require(pipeline(orientation) == reference, "A frozen observable distinguished the orders.")
        count += 1
    require(count == 1024, "Incomplete control enumeration.")
    print(count, "constructed transcripts agree on all 10 rows, both tier tables, both")
    print("probability sequences, code slots and boundaries. Positive control detected.")
    print("Matches", matches, "crossings", crossings, "among 26 pairs per bin.")


if __name__ == "__main__":
    main()
