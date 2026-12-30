"""Aggregate aligned pair-level measurements into fixed positional bins."""

from math import ceil, fsum, isfinite
from numbers import Integral, Real


def _sequence(values, *, name: str) -> tuple:
    try:
        return tuple(values)
    except TypeError as exc:
        raise ValueError(f"{name} must be a sequence") from exc


def _probability_values(values: tuple, *, name: str) -> None:
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError(f"{name} must contain real probabilities")
        if not isfinite(value) or not 0 <= value <= 1:
            raise ValueError(f"{name} probabilities must be finite and within [0, 1]")


def position_bins(hits, m1, m2, across, *, bins: int = 10) -> list[dict]:
    """Aggregate four aligned measurements by left-pair position.

    Pair index ``j`` belongs to bin ``floor(bins * j / n)``. Every pair is
    retained, including the final pair and pairs at transitions between bins.
    ``hits`` and ``across`` must contain strict Python booleans; ``m1`` and
    ``m2`` must contain finite probabilities. Returned rates are per 10,000.
    """
    if isinstance(bins, bool) or not isinstance(bins, Integral) or bins < 1:
        raise ValueError("bins must be a positive integer")
    bins = int(bins)

    hit_values = _sequence(hits, name="hits")
    m1_values = _sequence(m1, name="m1")
    m2_values = _sequence(m2, name="m2")
    across_values = _sequence(across, name="across")
    lengths = {len(hit_values), len(m1_values), len(m2_values), len(across_values)}
    if len(lengths) != 1:
        raise ValueError("hits, m1, m2, and across must have equal lengths")
    n = len(hit_values)
    if n < bins:
        raise ValueError("at least bins observations are required")
    if any(type(value) is not bool for value in hit_values):
        raise ValueError("hits must contain strict Python booleans")
    if any(type(value) is not bool for value in across_values):
        raise ValueError("across must contain strict Python booleans")
    _probability_values(m1_values, name="m1")
    _probability_values(m2_values, name="m2")

    result = []
    for k in range(bins):
        start = ceil(k * n / bins)
        stop = ceil((k + 1) * n / bins)
        size = stop - start
        matches = sum(hit_values[start:stop])
        crossed = sum(across_values[start:stop])
        result.append(
            {
                "x0": (k + 0.5) / bins,
                "x1": 10_000 * fsum(m2_values[start:stop]) / size,
                "x2": crossed / size,
                "y": 10_000 * matches / size,
                "m1": 10_000 * fsum(m1_values[start:stop]) / size,
                "pairs": size,
                "matches": matches,
                "crossed": crossed,
            }
        )
    return result
