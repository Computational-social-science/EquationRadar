"""Preserve the original word pairs and bound contributions from an uncertain recording."""

from __future__ import annotations

from dataclasses import dataclass
import math

if __package__:
    from .boundary_tables import ATOMS, CATEGORIES, EPS, check_equal, combine, residual, views
else:
    from boundary_tables import ATOMS, CATEGORIES, EPS, check_equal, combine, residual, views


@dataclass(frozen=True)
class Record:
    tier: dict
    lower: float
    upper: float
    exact: dict | None


def valid_record(cells):
    tier = views(cells)["tier"]
    inside = residual(cells["inside"])
    return Record(tier, inside, inside, cells)


def uncertain_record(cells):
    if set(cells) != {"miss", "hit", "same", "change"}:
        raise ValueError("Unexpected cells in an uncertain recording.")
    miss, hit = cells["miss"], cells["hit"]
    if miss["observed_count"] or hit["opportunities"] != hit["observed_count"]:
        raise ValueError("Hit and miss groups overlap.")
    tier = dict(zip(CATEGORIES, (combine((miss, hit)), cells["same"], cells["change"]), strict=True))
    combine(tier.values())
    # Min attained by keeping all nonmatches. Max attained by keeping all matches.
    return Record(tier, residual(miss), residual(hit), None)


def decision(old, lower, upper, *, informative):
    if not all(math.isfinite(x) for x in (old, lower, upper)) or lower > upper:
        raise ValueError("Invalid bound.")
    if not informative or old >= -EPS:
        return "unresolved"
    if upper < -EPS:
        return "deficit_preserved"
    return "sign_reversal" if lower > EPS else "unresolved"


def _tier(rows):
    return {key: combine(r.tier[key] for r in rows) for key in CATEGORIES}


def _endpoints(rows):
    return math.fsum(r.lower for r in rows), math.fsum(r.upper for r in rows)


def _informative(rows):
    return all(any(r.exact and r.exact[k]["opportunities"] for r in rows)
               for k in ("inside", "moved"))


def _omission(rows):
    tier = _tier(rows)
    total = combine(tier.values())
    n = total["opportunities"]
    if not n or not _informative(rows):
        return None
    old = residual(tier["within_unit"])
    t = residual(total)
    lo, hi = _endpoints(rows)
    return {
        "tier": {"within": (old, old), "across": (t-old, t-old)},
        "segment": {"within": (lo, hi), "across": (t-hi, t-lo)},
        "n": n,
    }


def influence(rows):
    """Take the union's extrema after deleting each recording, with a new denominator."""
    cases = [_omission(rows[:i] + rows[i+1:]) for i in range(len(rows))]
    if not cases or any(item is None for item in cases):
        return None

    def limits(rule, side):
        return [select(10_000 * item[rule][side][i] / item["n"] for item in cases)
                for i, select in enumerate((min, max))]

    return {rule: {side: limits(rule, side) for side in ("within", "across")}
            for rule in ("tier", "segment")}


def report_set(rows, baseline, audit):
    if len(rows) != baseline["recording_count"] or not rows:
        raise ValueError("Changed recording population.")
    tier = _tier(rows)
    for key, cell in tier.items():
        check_equal(cell, baseline["lag_one_partitions"][key])
    check_equal(combine(tier.values()), baseline["lags"]["1"])
    lo, hi = _endpoints(rows)
    complete = all(r.exact is not None for r in rows)
    if sum(r.exact is None for r in rows) != audit["affected_recordings"]:
        raise ValueError("Defect count disagrees with the recording inventory.")
    return {
        "recording_count": len(rows),
        "audit": audit,
        "status": "exact" if complete else "bounded",
        "within_residual_bounds": [lo, hi],
        "informative": _informative(rows),
        "within_decision": decision(residual(tier["within_unit"]), lo, hi,
                                    informative=_informative(rows)),
        "atoms": {k: combine(r.exact[k] for r in rows) for k in ATOMS} if complete else None,
        "leave_one_out_per_10000": influence(rows),
    }


def signed_ranges(group, baseline):
    """All pair contributions in per-10,000 units. Opposite endpoints are coupled."""
    n = baseline["lags"]["1"]["opportunities"]
    if not n:
        raise ValueError("Missing recording-set denominator.")
    total = residual(baseline["lags"]["1"])
    change = residual(baseline["lag_one_partitions"]["across_speakers"])
    lo, hi = group["within_residual_bounds"]

    def scaled(a, b):
        return (10_000 * a / n, 10_000 * b / n)

    return {
        "within_unit": scaled(lo, hi),
        "across_units_same_speaker": scaled(total-change-hi, total-change-lo),
        "across_speakers": scaled(change, change),
        "across": scaled(total-hi, total-lo),
    }
