"""Aggregate matched recording-level contrasts without releasing recording rows."""

from __future__ import annotations

from hashlib import sha256
import math

import numpy as np

from scripts.boundary_ranges import report_set, signed_ranges
from scripts.boundary_tables import CATEGORIES, EPS, combine, residual
from scripts.measure_speech import render, require
from scripts.speaker_pairs import RULES
from scripts.verify_boundary_extrema import verify_extrema


def public_cells(d):
    """Remove the expectation-field convention of the internal M1 envelope helper."""
    if not isinstance(d, dict):
        return d
    return {("m2_expected_count" if k == "m1_expected_count" else k): public_cells(v)
            for k, v in d.items()}


def bounds_for(baseline, report):
    n = baseline["lags"]["1"]["opportunities"]
    within, same, change = (residual(baseline["lag_one_partitions"][k]) for k in CATEGORIES)

    def point(x):
        return [10_000 * x / n] * 2

    return {
        "tier": {"within_unit": point(within), "across_units_same_speaker": point(same),
                 "across_speakers": point(change), "across": point(same + change)},
        "segment": {k: list(v) for k, v in signed_ranges(report, baseline).items()},
    }


def decision(ranges, n, supported):
    """Classify both signs under both rules. Use the tolerance in count units."""
    if not supported:
        return "insufficient_variation"
    tolerance = EPS * 10_000 / n
    cells = [(ranges[r]["within_unit"], ranges[r]["across"]) for r in RULES]
    for pair in cells:
        for lo, hi in pair:
            require(math.isfinite(lo) and math.isfinite(hi) and lo <= hi, "Invalid bounds.")
    if all(w[1] < -tolerance and a[0] > tolerance for w, a in cells):
        return "both_signs_preserved"
    if all(w[0] > tolerance and a[1] < -tolerance for w, a in cells):
        return "both_signs_reversed"
    if any(w[0] > tolerance or a[1] < -tolerance for w, a in cells):
        return "pattern_contradicted"
    return "unresolved"


def _bootstrap(n, differences, indices):
    sizes = np.asarray(n, dtype=np.int64)
    vector = np.asarray(differences, dtype=float)
    rates = 10_000 * vector[indices].sum(axis=1) / sizes[indices].sum(axis=1)
    limits = np.quantile(rates, [.0125, .9875], method="linear").tolist()
    # Check the endpoint interpolation on the same draws using multiplicities.
    weights = np.stack([np.bincount(v, minlength=len(n)) for v in indices])
    ordered = sorted(10_000 * (weights @ vector) / (weights @ sizes))
    for q, endpoint in zip((.0125, .9875), limits, strict=True):
        at = q * (len(ordered)-1)
        i, j = math.floor(at), math.ceil(at)
        target = ordered[i] + (at-i) * (ordered[j] - ordered[i])
        require(abs(target - endpoint) < EPS, "Bootstrap endpoint did not reproduce.")
    return limits


def paired_totals(measurements, seed, initial):
    before = [combine(m.m1.tier.values()) for m in measurements]
    after = [combine(m.m2.tier.values()) for m in measurements]
    for m, a in zip(before, after, strict=True):
        for k in ("opportunities", "observed_count"):
            require(m[k] == a[k], "The recording denominator or outcome changed.")
    n = [c["opportunities"] for c in before]
    require(min(n) > 0 and len(n) >= 2, "Paired totals require at least two recordings.")
    diff = [c["m1_expected_count"] - d["m1_expected_count"]
            for c, d in zip(before, after, strict=True)]
    rng = np.random.Generator(np.random.PCG64(seed))
    indices = rng.integers(0, len(n), size=(10_000, len(n)))
    first = _bootstrap(n, list(map(residual, before)), indices)
    require(all(abs(u-v) < EPS for u, v in zip(first, initial["bootstrap_interval_per_10000"],
                                                strict=True)), "M1 bootstrap changed.")
    second = _bootstrap(n, list(map(residual, after)), indices)
    change = _bootstrap(n, diff, indices)
    omitted = [10_000 * math.fsum(diff[:i] + diff[i+1:]) / (sum(n) - size)
               for i, size in enumerate(n)]
    return second, {
        "deviation_m2_minus_m1_per_10000": 10_000 * math.fsum(diff) / sum(n),
        "bootstrap_interval_per_10000": change,
        "omission_range_per_10000": [min(omitted), max(omitted)],
    }


def position_summary(rows):
    require(rows and len(rows) % 10 == 0, "Expected ten bins per recording.")
    result = []
    for i in range(10):
        entries = rows[i::10]
        require(all(x["x0"] == (i + .5) / 10 for x in entries), "Position labels differ.")
        result.append({
            "bin": i+1, "recordings": len(entries), "pairs": sum(x["pairs"] for x in entries),
            "matches": sum(x["matches"] for x in entries),
            **{name: math.fsum(x[key] for x in entries) / len(entries)
               for name, key in (("observed", "y"), ("m1", "m1"), ("m2", "x1"),
                                 ("tier_crossing_fraction", "x2"))},
        })
    return result


def summarize(measurements, initial, audit, sealed_bounds, support, seed):
    m1 = [m.m1 for m in measurements]
    m2 = [m.m2 for m in measurements]
    require(report_set(m1, initial, audit) == sealed_bounds, "M1 envelope failed to replay.")
    partitions = {k: combine(r.tier[k] for r in m2) for k in CATEGORIES}
    total = combine(partitions.values())
    n = total["opportunities"]
    for field in ("opportunities", "observed_count"):
        for k in CATEGORIES:
            require(partitions[k][field] == initial["lag_one_partitions"][k][field],
                    "M1 and M2 use different pairs.")
    basis = {"recording_count": len(m2), "lag_one_partitions": partitions, "lags": {"1": total}}
    report = report_set(m2, basis, audit)
    # Only the joint, support-aware decision below applies to M2.
    report.pop("within_decision")
    gap, omission = verify_extrema([m.vector for m in measurements], report)
    second, diff = paired_totals(measurements, seed, initial["lags"]["1"])
    deviation = 10_000 * residual(total) / n
    require(abs(deviation - initial["lags"]["1"]["deviation_vs_m1_per_10000"]
                - diff["deviation_m2_minus_m1_per_10000"]) < EPS, "Paired shift changed.")
    ranges = bounds_for(basis, report)
    decision_label = decision(ranges, n, support["sufficient"] and report["informative"])
    omitted = report["leave_one_out_per_10000"]
    smallest_threshold = 10_000 * EPS / (n - max(m.vector.pairs for m in measurements))
    robust = (decision_label == "both_signs_preserved" and omitted is not None
              and all(omitted[r]["within"][1] < -smallest_threshold
                      and omitted[r]["across"][0] > smallest_threshold for r in RULES))
    words = n + len(m2)
    require(words == initial["word_count"] and
            abs(math.fsum(m.log1 for m in measurements) / words
                - initial["log2_orders_per_word"]["m1"]) < EPS, "M1 support changed.")
    rows = [row for m in measurements for row in m.bins]
    position = position_summary(rows)
    require(sum(c["pairs"] for c in position) == n
            and sum(c["matches"] for c in position) == total["observed_count"],
            "Position totals changed.")
    checks = {k: max(m.checks[k] for m in measurements) for k in measurements[0].checks}
    checks.update(max_bound_gap=gap, max_omission_gap_per_10000=omission)
    result = {
        "recording_count": len(m2), "word_count": words,
        "log2_orders_per_word": {"m1": initial["log2_orders_per_word"]["m1"],
                                 "m2": math.fsum(m.log2 for m in measurements) / words},
        "lags": {"1": {**public_cells(total), "deviation_vs_m2_per_10000": deviation,
                       "bootstrap_interval_per_10000": second}},
        "paired_shift": diff, "lag_one_partitions": public_cells(partitions),
        "boundaries": public_cells(report), "contributions_per_10000": ranges,
        "decision": decision_label, "preserved_after_each_omission": robust,
        "position_bins": position, "matrix_sha256": sha256(render(rows).encode("utf-8")).hexdigest(),
        "checks": checks,
    }
    return result, rows
