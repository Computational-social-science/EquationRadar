"""Within-run controls for alignment of consecutive identical words and breaks."""

from collections import Counter, defaultdict
from itertools import pairwise
from math import fsum, isfinite

from bench_harness.speaker_order import speaker_order

OFFSETS = tuple(range(-3, 4))
FLAT = 1e-10
COUNTS = (
    "words", "runs", "singletons", "pairs", "breaks", "matches", "break_matches",
    "all_break_runs", "no_break_runs", "mixed_runs", "mixed_pairs", "mixed_breaks",
    "flat_runs", "flat_mixed_runs", "isolated",
)
TOTALS = (
    "weight", "reference", "reference_breaks", "composition", "raw", "expected",
    "isolated", *(f"shift_{d}" for d in OFFSETS),
)


def runs(speakers):
    """Return half-open word intervals, including one-word runs."""
    start = 0
    for i in range(1, len(speakers)):
        if speakers[i] != speakers[i - 1]:
            yield start, i
            start = i
    if speakers:
        yield start, len(speakers)


def _add_support(counts, length, marks, flat):
    counts["pairs"] += length
    counts["breaks"] += marks
    counts["flat_runs"] += flat
    if marks == 0:
        counts["no_break_runs"] += 1
    elif marks == length:
        counts["all_break_runs"] += 1
    else:
        counts["mixed_runs"] += 1
        counts["mixed_pairs"] += length
        counts["mixed_breaks"] += marks
        counts["flat_mixed_runs"] += flat


def _add_run(labels, matches, probabilities, counts, totals):
    n = len(labels)
    b = sum(labels)
    proportion = b / n
    residual = [y - p for y, p in zip(matches, probabilities, strict=True)]
    _add_support(counts, n, b, max(residual) - min(residual) <= FLAT)
    counts["matches"] += sum(matches)
    counts["break_matches"] += sum(x * y for x, y in zip(labels, matches, strict=True))
    totals["reference"].append(fsum(probabilities))
    totals["reference_breaks"].append(fsum(labels[j] * probabilities[j] for j in range(n)))
    totals["composition"].append(proportion * fsum(residual))
    if not 0 < b < n:
        return

    # The denominator retains flat runs. Their observed variation never determines selection.
    totals["weight"].append(b * (n - b) / n)
    centered = [bit - proportion for bit in labels]
    for name, values in (("raw", matches), ("expected", probabilities)):
        totals[name].append(fsum(centered[j] * values[j] for j in range(n)))
    for delta in OFFSETS:
        # Only labels rotate. The residuals refer to the same actual pairs throughout.
        totals[f"shift_{delta}"].append(
            fsum(centered[(j - delta) % n] * value for j, value in enumerate(residual))
        )
    for j in range(1, n - 1):
        if labels[j] and not labels[j - 1] and not labels[j + 1]:
            counts["isolated"] += 1
            totals["isolated"].append(residual[j] - (residual[j - 1] + residual[j + 1]) / 2)


def measure(words, speakers, units, probabilities):
    """Condition the recording before splitting it into runs of one speaker."""
    size = len(words)
    if size < 2 or len(speakers) != size or len(units) != size or len(probabilities) != size - 1:
        raise ValueError("Misaligned recording or missing pair.")
    if any(not isfinite(p) or not 0 <= p <= 1 for p in probabilities):
        raise ValueError("Invalid probability.")
    counts = Counter(words=size)
    totals = defaultdict(list)
    for start, end in runs(speakers):
        counts["runs"] += 1
        if end - start == 1:
            counts["singletons"] += 1
            continue
        marks = [int(a != b) for a, b in pairwise(units[start:end])]
        hits = [int(a == b) for a, b in pairwise(words[start:end])]
        _add_run(marks, hits, probabilities[start:end - 1], counts, totals)
    return {k: counts[k] for k in COUNTS}, {k: fsum(totals[k]) for k in TOTALS}


def evaluate(words, speakers, units):
    probabilities = speaker_order(words, speakers).probabilities
    counts, totals = measure(words, speakers, units, probabilities)
    return probabilities, counts, totals
