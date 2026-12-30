"""Aggregate the frozen Z1-H comparisons for one set of SBC recordings."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
import math

import numpy as np

from .sbc_words import SBCRecording, _AUDIT_FIELDS
from .word_order import DEFAULT_LAGS, LagResult, adjacent_expectations, analyze


_PARTITIONS = ("within_unit", "across_units_same_speaker", "across_speakers")
_BOOTSTRAP_DRAWS = 10_000
_QUANTILES = (0.0125, 0.9875)
_LOG_TOLERANCE = 1e-8


def _pool_logs(words: tuple[str, ...], counts: Counter[str]) -> Iterable[float]:
    """Record the sizes of the deterministic pools in forward order."""
    debuted: set[str] = set()
    pool = 0
    for word in words:
        if word not in debuted:
            debuted.add(word)
            pool += counts[word] - 1
        else:
            if pool <= 0:
                raise ArithmeticError("Fixed-first order requires a positive draw pool.")
            yield math.log2(pool)
            pool -= 1
    if pool != 0:
        raise ArithmeticError("Fixed-first order must consume every released copy.")


def _verify_order_logs(words: tuple[str, ...], m0: float, m1: float) -> None:
    # Compare the descending binomial method against factorial and pool formulas.
    counts = Counter(words)
    log_two = math.log(2)
    m0_direct = (math.lgamma(len(words) + 1)
                 - math.fsum(math.lgamma(count + 1) for count in counts.values())) / log_two
    m1_direct = (math.fsum(_pool_logs(words, counts))
                 - math.fsum(math.lgamma(count) for count in counts.values()) / log_two)
    if not (math.isclose(m0, m0_direct, rel_tol=0, abs_tol=_LOG_TOLERANCE)
            and math.isclose(m1, m1_direct, rel_tol=0, abs_tol=_LOG_TOLERANCE)
            and 0 <= m1 <= m0 + _LOG_TOLERANCE):
        raise ArithmeticError("Factorial or pool order counts disagree with binomial counts.")


def _check_lag(result: LagResult, opportunities: int) -> None:
    if (result.opportunities != opportunities or type(result.observed) is not int
            or not 0 <= result.observed <= opportunities):
        raise ArithmeticError("Lag opportunity or observed count is inconsistent.")
    for expected in (result.counts_only, result.fixed_first):
        if not math.isfinite(expected) or expected < 0 or (
            expected > opportunities
            and not math.isclose(expected, opportunities, rel_tol=1e-12)
        ):
            raise ArithmeticError("Lag expectation is outside its opportunity bounds.")


def _partition(record: SBCRecording) -> list[tuple[int, int, float]]:
    """Count classified adjacent pairs using the original fixed-first null."""
    words, speakers, units = record.words, record.speakers, record.units
    if len(words) != len(speakers) or len(words) != len(units):
        return [(0, 0, 0.0) for _ in _PARTITIONS]

    opportunities = [0] * len(_PARTITIONS)
    observed = [0] * len(_PARTITIONS)
    probabilities: list[list[float]] = [[] for _ in _PARTITIONS]
    pairs = zip(words[:-1], words[1:], speakers[:-1], speakers[1:], units[:-1], units[1:],
                adjacent_expectations(words), strict=True)
    for left, right, speaker, next_speaker, unit, next_unit, expected in pairs:
        if any(type(index) is not int or index < 0
               for index in (speaker, next_speaker, unit, next_unit)):
            continue
        if unit == next_unit:
            if speaker != next_speaker:
                raise ArithmeticError("A transcription unit contains inconsistent speaker indices.")
            category = 0
        else:
            category = 1 if speaker == next_speaker else 2
        opportunities[category] += 1
        observed[category] += int(left == right)
        probabilities[category].append(float(expected))
    return [(n, o, math.fsum(values))
            for n, o, values in zip(opportunities, observed, probabilities, strict=True)]


def _sum_lags(records: list[LagResult]) -> LagResult:
    return LagResult(
        sum(item.opportunities for item in records),
        sum(item.observed for item in records),
        math.fsum(item.counts_only for item in records),
        math.fsum(item.fixed_first for item in records),
    )


def _rate(count: float, opportunities: int) -> float | None:
    return 10_000 * count / opportunities if opportunities else None


def _deviation(result: LagResult) -> float | None:
    return _rate(result.observed - float(result.fixed_first), result.opportunities)


def _lag_summary(result: LagResult) -> dict:
    n = result.opportunities
    return {
        "opportunities": n,
        "observed_count": result.observed,
        "m0_expected_count": result.counts_only,
        "m1_expected_count": result.fixed_first,
        "observed_rate_per_10000": _rate(result.observed, n),
        "m0_rate_per_10000": _rate(float(result.counts_only), n),
        "m1_rate_per_10000": _rate(float(result.fixed_first), n),
        "deviation_vs_m1_per_10000": _deviation(result),
    }


def _bootstrap(records: list[LagResult], seed: int) -> list[float] | None:
    if not any(record.opportunities for record in records):
        return None
    opportunities = np.array([record.opportunities for record in records])
    differences = np.array([record.observed - float(record.fixed_first) for record in records])
    rng = np.random.Generator(np.random.PCG64(seed))
    indices = rng.integers(0, len(records), size=(_BOOTSTRAP_DRAWS, len(records)))
    totals = opportunities[indices].sum(axis=1)
    if np.any(totals == 0):
        return None
    ratios = 10_000 * differences[indices].sum(axis=1) / totals
    return np.quantile(ratios, _QUANTILES, method="linear").tolist()


def _direction(deviation: float | None, interval: list[float] | None) -> str:
    if interval is None or deviation is None:
        return "unresolved"
    if interval[1] < 0 and deviation < 0:
        return "supports"
    if interval[0] > 0:
        return "contradicts"
    return "unresolved"


def _sensitivity(records: list[LagResult]) -> dict:
    eligible = [value for record in records if (value := _deviation(record)) is not None]
    leave_out = [
        _deviation(_sum_lags(records[:index] + records[index + 1:]))
        for index in range(len(records))
    ]
    leave_out_range = None
    if leave_out and all(value is not None for value in leave_out):
        leave_out_range = [min(leave_out), max(leave_out)]
    return {
        "equal_recording_deviation_per_10000": math.fsum(eligible) / len(eligible) if eligible else None,
        "equal_recording_eligible_count": len(eligible),
        "leave_one_out_deviation_range_per_10000": leave_out_range,
    }


def _partition_summary(parts: list[list[tuple[int, int, float]]], lag_one: LagResult) -> dict:
    totals = [(sum(row[0] for row in column), sum(row[1] for row in column),
               math.fsum(row[2] for row in column)) for column in parts]
    expected_pairs = lag_one.opportunities
    classified_pairs = sum(n for n, _, _ in totals)
    if classified_pairs > expected_pairs:
        raise ArithmeticError("More adjacent pairs were classified than were eligible.")
    complete = classified_pairs == expected_pairs
    if complete and (sum(observed for _, observed, _ in totals) != lag_one.observed
                     or not math.isclose(math.fsum(expected for _, _, expected in totals),
                                         lag_one.fixed_first, rel_tol=1e-12, abs_tol=1e-9)):
        raise ArithmeticError("Adjacent partition counts do not sum to their recording-level totals.")
    coverage = {
        "status": "complete" if complete and expected_pairs else "unavailable",
        "opportunities": expected_pairs,
        "classified_opportunities": classified_pairs,
        "fraction": 1.0 if complete and expected_pairs else None,
    }
    categories = {name: None for name in _PARTITIONS}
    if complete:
        for name, (n, observed, expected) in zip(_PARTITIONS, totals, strict=True):
            categories[name] = {
                "opportunities": n,
                "observed_count": observed,
                "m1_expected_count": expected,
                "observed_mean": observed / n if n else None,
                "m1_expected_mean": expected / n if n else None,
            }
    return {"coverage": coverage, **categories}


def summarize_recordings(records: Iterable[SBCRecording], seed: int) -> dict:
    """Summarize one prespecified set, retaining only anonymous aggregates.

    Each lag uses the matched pair as the unit. Only lag one receives a
    whole-recording interval. An undefined rate or interval is JSON null.
    """
    seen: set[str] = set()
    audit = dict.fromkeys(_AUDIT_FIELDS, 0)
    words = 0
    m0, m1 = [], []
    lags: dict[int, list[LagResult]] = {lag: [] for lag in DEFAULT_LAGS}
    partitions: list[list[tuple[int, int, float]]] = [[] for _ in _PARTITIONS]
    for record in records:
        if record.recording in seen:
            raise ValueError("Duplicate SBC recording in one summary.")
        seen.add(record.recording)
        result = analyze(record.words)
        if result.n != len(record.words) or result.lags.keys() != lags.keys():
            raise ArithmeticError("Recording length or requested lag accounting is inconsistent.")
        _verify_order_logs(record.words, result.log2_counts, result.log2_fixed)
        words += result.n
        m0.append(result.log2_counts)
        m1.append(result.log2_fixed)
        for field, value in record.audit.items():
            if field not in audit or type(value) is not int or value < 0:
                raise ValueError("Invalid SBC reader audit field or count.")
            audit[field] += value
        for lag, item in result.lags.items():
            _check_lag(item, max(0, result.n - lag))
            lags[lag].append(item)
        for bucket, partition in zip(partitions, _partition(record), strict=True):
            bucket.append(partition)

    pooled = {lag: _sum_lags(per_record) for lag, per_record in lags.items()}
    lag_summaries = {str(lag): _lag_summary(item) for lag, item in pooled.items()}
    interval = _bootstrap(lags[1], seed)
    lag_summaries["1"]["bootstrap_interval_per_10000"] = interval
    return {
        "recording_count": len(seen),
        "word_count": words,
        "reader_audit_totals": audit,
        "log2_orders_per_word": {
            "m0": math.fsum(m0) / words if words else None,
            "m1": math.fsum(m1) / words if words else None,
        },
        "lags": lag_summaries,
        "direction": _direction(_deviation(pooled[1]), interval),
        "lag_one_sensitivity": _sensitivity(lags[1]),
        "lag_one_partitions": _partition_summary(partitions, pooled[1]),
    }
