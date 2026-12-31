"""Independent within-speaker-run alignment arithmetic for one recording."""

from collections.abc import Hashable, Sequence
from decimal import Context, Decimal, localcontext
from itertools import compress, groupby

from scripts.speaker_reference import reference_order


_ZERO = Decimal(0)
_FLAT_TOLERANCE = Decimal("1e-10")
_SHIFTS = range(-3, 4)
_COUNT_KEYS = (
    "words", "runs", "singletons", "pairs", "breaks", "matches",
    "break_matches", "all_break_runs", "no_break_runs", "mixed_runs",
    "mixed_pairs", "mixed_breaks", "flat_runs", "flat_mixed_runs", "isolated",
)
_SUM_KEYS = (
    "weight", "reference", "reference_breaks", "composition", "raw", "expected",
    "isolated", *(f"shift_{shift}" for shift in _SHIFTS),
)


def _add_shifted_contrasts(
    sums: dict[str, Decimal],
    flags: tuple[bool, ...],
    residuals: tuple[Decimal, ...],
    break_count: int,
    weight: Decimal,
) -> None:
    """Rotate the boundary flags and contrast residual means in the two strata."""
    pair_count = len(flags)
    residual_sum = sum(residuals, _ZERO)
    for shift in _SHIFTS:
        rotated_flags = (flags[(index - shift) % pair_count] for index in range(pair_count))
        flagged_sum = sum(compress(residuals, rotated_flags), _ZERO)
        flagged_mean = flagged_sum / break_count
        unflagged_mean = (residual_sum - flagged_sum) / (pair_count - break_count)
        sums[f"shift_{shift}"] += weight * (flagged_mean - unflagged_mean)


def _accumulate_run(
    counts: dict[str, int],
    sums: dict[str, Decimal],
    flags: tuple[bool, ...],
    matches: tuple[bool, ...],
    probabilities: tuple[Decimal, ...],
) -> None:
    pair_count = len(flags)
    break_count = sum(flags)
    match_count = sum(matches)
    break_matches = sum(compress(matches, flags))
    residuals = tuple(
        int(match) - probability for match, probability in zip(matches, probabilities)
    )
    reference = sum(probabilities, _ZERO)
    reference_breaks = sum(compress(probabilities, flags), _ZERO)
    break_fraction = Decimal(break_count) / pair_count
    weight = Decimal(break_count * (pair_count - break_count)) / pair_count
    mixed = 0 < break_count < pair_count
    flat = max(residuals) - min(residuals) <= _FLAT_TOLERANCE

    counts["pairs"] += pair_count
    counts["breaks"] += break_count
    counts["matches"] += match_count
    counts["break_matches"] += break_matches
    counts["all_break_runs"] += int(break_count == pair_count)
    counts["no_break_runs"] += int(break_count == 0)
    counts["flat_runs"] += int(flat)

    sums["weight"] += weight
    sums["reference"] += reference
    sums["reference_breaks"] += reference_breaks
    sums["composition"] += break_fraction * sum(residuals, _ZERO)
    sums["raw"] += break_matches - break_fraction * match_count
    sums["expected"] += reference_breaks - break_fraction * reference

    for index in range(1, pair_count - 1):
        if flags[index] and not (flags[index - 1] or flags[index + 1]):
            counts["isolated"] += 1
            neighbor_mean = (residuals[index - 1] + residuals[index + 1]) / 2
            sums["isolated"] += residuals[index] - neighbor_mean

    if mixed:
        counts["mixed_runs"] += 1
        counts["mixed_pairs"] += pair_count
        counts["mixed_breaks"] += break_count
        counts["flat_mixed_runs"] += int(flat)
        _add_shifted_contrasts(sums, flags, residuals, break_count, weight)


def evaluate(
    words: Sequence[Hashable],
    speakers: Sequence[Hashable],
    units: Sequence[Hashable],
    precision: int = 50,
) -> tuple[tuple[Decimal, ...], dict[str, int], dict[str, Decimal]]:
    """Return full-recording M2 probabilities and internal adjacent-pair summaries."""
    word_count = len(words)
    if word_count < 2 or len(speakers) != word_count or len(units) != word_count:
        raise ValueError("words, speakers and units must have the same length of at least two")

    probabilities = reference_order(words, speakers, precision=precision).probabilities
    counts = dict.fromkeys(_COUNT_KEYS, 0)
    counts["words"] = word_count
    sums = dict.fromkeys(_SUM_KEYS, _ZERO)

    with localcontext(Context(prec=precision)) as working:
        working.prec += len(str(word_count)) + 4
        start = 0
        for _, run in groupby(speakers):
            stop = start + sum(1 for _ in run)
            counts["runs"] += 1
            if stop - start == 1:
                counts["singletons"] += 1
            else:
                pair_indices = range(start, stop - 1)
                flags = tuple(units[index] != units[index + 1] for index in pair_indices)
                matches = tuple(words[index] == words[index + 1] for index in pair_indices)
                _accumulate_run(counts, sums, flags, matches, probabilities[start : stop - 1])
            start = stop

        working.prec = precision
        return probabilities, counts, {key: +value for key, value in sums.items()}
