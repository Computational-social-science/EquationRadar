"""Small, auditable summaries for frozen validation, test and anytime records."""

from __future__ import annotations

import math
import random
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass
from statistics import median


def _check_score(score: float | None) -> None:
    if score is not None and (isinstance(score, bool) or not math.isfinite(score)):
        raise ValueError("Scores must be finite numbers or None.")


@dataclass(frozen=True)
class SeedScore:
    seed: int
    validation: float | None
    test: float | None


@dataclass(frozen=True)
class SeedSummary:
    scheduled: int
    available_test: int
    median_test: float | None
    k: int
    available_validation_in_k: int
    selected_seed: int | None
    selected_validation: float | None
    selected_test: float | None


def summarize_seeds(
    records: Sequence[SeedScore], *, lower_is_better: bool, k: int | None = None,
) -> SeedSummary:
    """Report the cohort median and pick one of the first K seeds by validation alone."""
    count = len(records)
    k = count if k is None else k
    if type(k) is not int or not 0 <= k <= count or (count and k == 0):
        raise ValueError("K must be within the predeclared candidate cohort.")
    if len({r.seed for r in records}) != count:
        raise ValueError("Seed records must have distinct identifiers.")
    for record in records:
        _check_score(record.validation)
        _check_score(record.test)
    test_values = [record.test for record in records if record.test is not None]
    eligible = [record for record in records[:k] if record.validation is not None]
    scored = [
        ((record.validation if lower_is_better else -record.validation, index), record)
        for index, record in enumerate(eligible)
        if record.validation is not None
    ]
    selected = min(scored, key=lambda pair: pair[0])[1] if scored else None
    return SeedSummary(
        count, len(test_values), median(test_values) if test_values else None, k, len(eligible),
        selected.seed if selected else None, selected.validation if selected else None,
        selected.test if selected else None,
    )


@dataclass(frozen=True)
class PairedInterval:
    scheduled: int
    available: int
    mean_difference: float | None
    lower: float | None
    upper: float | None
    confidence: float
    draws: int


def _quantile(ordered: list[float], probability: float) -> float:
    position = (len(ordered) - 1) * probability
    index = math.floor(position)
    weight = position - index
    successor = min(index + 1, len(ordered) - 1)
    return (1 - weight) * ordered[index] + weight * ordered[successor]


def paired_bootstrap_interval(
    left: Mapping[Hashable, float | None],
    right: Mapping[Hashable, float | None],
    *,
    draws: int = 2000,
    confidence: float = 0.95,
    random_seed: int = 0,
) -> PairedInterval:
    """Percentile bootstrap for the mean left-minus-right complete-pair difference."""
    if left.keys() != right.keys():
        raise ValueError("Comparison arms must provide the same planned pair identifiers.")
    if type(draws) is not int or draws < 1 or not 0 < confidence < 1:
        raise ValueError("Expected positive draws and confidence strictly between zero and one.")
    differences = []
    for key in left:
        a, b = left[key], right[key]
        _check_score(a)
        _check_score(b)
        if a is not None and b is not None:
            difference = a - b
            _check_score(difference)
            differences.append(difference)
    n = len(differences)
    if n < 2:
        return PairedInterval(len(left), n, differences[0] if n else None, None, None, confidence, 0)
    rng = random.Random(random_seed)
    samples = sorted(math.fsum(rng.choice(differences) / n for _ in range(n)) for _ in range(draws))
    alpha = (1 - confidence) / 2
    estimate = math.fsum(d / n for d in differences)
    return PairedInterval(len(left), n, estimate, _quantile(samples, alpha), _quantile(samples, 1 - alpha), confidence, draws)


def anytime_incumbent(
    checkpoints: Sequence[tuple[float, float | None]],
    budgets: Sequence[float],
    *,
    lower_is_better: bool,
) -> tuple[float | None, ...]:
    """Return reached validation incumbents at predeclared, ordered budget thresholds."""
    for costs in ([cost for cost, _ in checkpoints], budgets):
        if any(not math.isfinite(cost) or cost < 0 for cost in costs):
            raise ValueError("Costs must be finite and nonnegative.")
        if any(a > b for a, b in zip(costs, costs[1:])):
            raise ValueError("Costs and budgets must be ordered from low to high.")
    for _, score in checkpoints:
        _check_score(score)
    better = min if lower_is_better else max
    output = []
    index = 0
    best = None
    for budget in budgets:
        while index < len(checkpoints) and checkpoints[index][0] <= budget:
            _, score = checkpoints[index]
            if score is not None:
                best = score if best is None else better(best, score)
            index += 1
        output.append(best)
    return tuple(output)
