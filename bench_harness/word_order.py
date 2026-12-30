"""Finite counts-only and fixed-first word-order nulls."""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
import math

DEFAULT_LAGS = (1, 2, 4, 8, 16, 32)
Number = float | Fraction


@dataclass(frozen=True)
class LagResult:
    opportunities: int
    observed: int
    counts_only: Number
    fixed_first: Number


@dataclass(frozen=True)
class WordOrderResult:
    n: int
    types: int
    log2_counts: float
    log2_fixed: float
    lags: dict[int, LagResult]
    orders_counts: int | None
    orders_fixed: int | None


def _inventory(words: Sequence[Hashable]) -> dict[Hashable, tuple[int, int]]:
    """Collect counts and first positions in order of debut."""
    inventory: dict[Hashable, tuple[int, int]] = {}
    for position, word in enumerate(words):
        count, first = inventory.get(word, (0, position))
        inventory[word] = count + 1, first
    return inventory


def _log_choose(n: int, k: int) -> float:
    k = min(k, n - k)
    if k == 0:
        return 0.0
    if k <= 32:
        return math.fsum(math.log1p((n - k) / i) for i in range(1, k + 1)) / math.log(2)
    return (math.lgamma(n + 1) - math.lgamma(n - k + 1) - math.lgamma(k + 1)) / math.log(2)


def _placements(inventory: dict[Hashable, tuple[int, int]], available: int, *, fixed: bool):
    for count, first in reversed(inventory.values()):
        yield (available - first - 1, count - 1) if fixed else (available, count)
        available -= count


def _order_counts(
    inventory: dict[Hashable, tuple[int, int]], n: int, exact: bool,
) -> tuple[float, float, int | None, int | None]:
    """Place later-debuting types first for the fixed-first binomial product."""
    count_choices = _placements(inventory, n, fixed=False)
    fixed_choices = _placements(inventory, n, fixed=True)
    if exact:
        counts = math.prod(math.comb(*choice) for choice in count_choices)
        fixed = math.prod(math.comb(*choice) for choice in fixed_choices)
        return math.log2(counts), math.log2(fixed), counts, fixed
    counts_log = math.fsum(_log_choose(*choice) for choice in count_choices)
    fixed_log = math.fsum(_log_choose(*choice) for choice in fixed_choices)
    return counts_log, fixed_log, None, None


def _divide(numerator: int | Number, denominator: int, exact: bool) -> Number:
    return Fraction(numerator, denominator) if exact else numerator / denominator


def _events(
    words: Sequence[Hashable], inventory: dict[Hashable, tuple[int, int]], exact: bool,
) -> Iterator[tuple[int, Number, Number]]:
    """Yield pool before each free draw, outgoing pair mass, and survival."""
    pool = 0
    ordered_pairs = Fraction(0) if exact else 0.0
    for position, word in enumerate(words):
        count, first = inventory[word]
        if position == first:
            released = count - 1
            pool += released
            ordered_pairs += released * (released - 1)
            yield 0, released, 1
            continue
        mass = _divide(ordered_pairs, pool, exact)
        survival = _divide(pool - 1, pool, exact)
        yield pool, mass, survival
        ordered_pairs = mass * max(0, pool - 2)
        pool -= 1


def _pair_probabilities(
    words: Sequence[Hashable], inventory: dict[Hashable, tuple[int, int]], lags: tuple[int, ...], exact: bool,
) -> Iterator[tuple[int, list[Number]]]:
    """Track a finite history of outgoing masses after survival at intervening slots."""
    zero = Fraction(0) if exact else 0.0
    max_lag = lags[-1]
    history: list[Number] = []
    for position, (pool, mass, survival) in enumerate(_events(words, inventory, exact)):
        probabilities = []
        for lag in lags:
            if lag > position:
                break
            probabilities.append(_divide(history[lag - 1], pool, exact) if pool else zero)
        yield pool, probabilities
        previous = history[:max_lag - 1]
        history = [mass, *([value * survival for value in previous] if pool else previous)]


def adjacent_expectations(words: Sequence[Hashable], *, exact: bool = False) -> Iterator[Number]:
    """Yield M1 match probabilities for each adjacent pair in document order."""
    if len(words) < 2:
        return
    inventory = _inventory(words)
    for _, probabilities in _pair_probabilities(words, inventory, (1,), exact):
        if probabilities:
            yield probabilities[0]


def analyze(
    words: Sequence[Hashable], lags: Iterable[int] = DEFAULT_LAGS, *, exact: bool = False,
) -> WordOrderResult:
    """Return observed and expected equal-pair counts at each requested lag."""
    requested = tuple(lags)
    if any(type(lag) is not int or lag <= 0 for lag in requested):
        raise ValueError("Lags must be positive integers.")
    if len(requested) != len(set(requested)):
        raise ValueError("Lags must be unique.")
    n = len(words)
    inventory = _inventory(words)
    types = len(inventory)
    log_counts, log_fixed, orders_counts, orders_fixed = _order_counts(inventory, n, exact)
    zero = Fraction(0) if exact else 0.0
    results = dict.fromkeys(requested, LagResult(0, 0, zero, zero))
    active = tuple(sorted(lag for lag in requested if lag < n))
    fixed_expected = [zero] * len(active)
    observed = [0] * len(active)
    if active:
        pools = _sum_pairs(words, inventory, active, exact, fixed_expected, observed)
    elif exact:
        pools = math.prod(pool for pool, _, _ in _events(words, inventory, exact) if pool)
    else:
        pools = None
    if exact:
        duplicates = math.prod(math.factorial(count - 1) for count, _ in inventory.values())
        quotient, remainder = divmod(pools, duplicates)
        if remainder or quotient != orders_fixed:
            raise ArithmeticError("Fixed-first pool and binomial order counts disagree.")
    ordered_equal = sum(count * (count - 1) for count, _ in inventory.values())
    for lag, match_count, fixed_count in zip(active, observed, fixed_expected, strict=True):
        opportunities = n - lag
        expected = _divide(opportunities * ordered_equal, n * (n - 1), exact)
        results[lag] = LagResult(opportunities, match_count, expected, fixed_count)
    return WordOrderResult(n, types, log_counts, log_fixed, results, orders_counts, orders_fixed)


def _sum_pairs(words, inventory, lags, exact, fixed_expected, observed) -> int | None:
    pools = 1 if exact else None
    for position, (pool, probabilities) in enumerate(_pair_probabilities(words, inventory, lags, exact)):
        if exact and pool:
            pools *= pool
        word = words[position]
        for j, probability in enumerate(probabilities):
            fixed_expected[j] += probability
            partner = words[position - lags[j]]
            observed[j] += partner is word or partner == word
    return pools
