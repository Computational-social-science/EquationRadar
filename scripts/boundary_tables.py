"""Additive accounting for the two fixed descriptions of the same adjacent pairs."""

from __future__ import annotations

import math

ATOMS = ("inside", "moved", "same", "change")
RULES = ("tier", "segment")
CATEGORIES = ("within_unit", "across_units_same_speaker", "across_speakers")
EPS = 1e-8


def require_cell(cell):
    n, hits, expected = (cell[k] for k in ("opportunities", "observed_count", "m1_expected_count"))
    if (type(n) is not int or type(hits) is not int or not 0 <= hits <= n
            or type(expected) not in (int, float) or not 0 <= expected <= n):
        raise ValueError("Invalid adjacent-pair cell.")


def combine(cells):
    rows = tuple(cells)
    for row in rows:
        require_cell(row)
    return {
        "opportunities": sum(r["opportunities"] for r in rows),
        "observed_count": sum(r["observed_count"] for r in rows),
        "m1_expected_count": math.fsum(r["m1_expected_count"] for r in rows),
    }


def residual(row):
    return row["observed_count"] - row["m1_expected_count"]


def contribution(row, total):
    if not row["opportunities"] or not total:
        return None
    return 10_000 * residual(row) / total


def views(atoms):
    """Reclassifying moved pairs never changes their expected matches."""
    if set(atoms) != set(ATOMS):
        raise ValueError("Unexpected pair partition.")
    for row in atoms.values():
        require_cell(row)
    i, m, s, c = (atoms[k] for k in ATOMS)
    return {
        "tier": dict(zip(CATEGORIES, (combine((i, m)), s, c), strict=True)),
        "segment": dict(zip(CATEGORIES, (i, combine((m, s)), c), strict=True)),
    }


def within_decision(atoms):
    original = residual(views(atoms)["tier"]["within_unit"])
    refined = residual(atoms["inside"])
    if (not atoms["moved"]["opportunities"] or not atoms["inside"]["opportunities"]
            or min(abs(original), abs(refined)) <= EPS):
        return "unresolved"
    if original < 0 and refined < 0:
        return "deficit_preserved"
    if (original < 0) != (refined < 0):
        return "sign_reversal"
    return "no_deficit"


def check_equal(row, expected):
    for cell in (row, expected):
        require_cell(cell)
    if (row["opportunities"] != expected["opportunities"]
            or row["observed_count"] != expected["observed_count"]
            or abs(row["m1_expected_count"] - expected["m1_expected_count"]) >= EPS):
        raise ValueError("A frozen pair count or expectation changed.")


def check_baseline(atoms, baseline):
    versions = views(atoms)
    for key, entry in versions["tier"].items():
        check_equal(entry, baseline["lag_one_partitions"][key])
    for view in versions.values():
        check_equal(combine(view.values()), baseline["lags"]["1"])


def _pool(rows):
    return {k: combine(row[k] for row in rows) for k in ATOMS}


def _influence(rows):
    """Rebuild each ratio of sums after removing one whole recording."""
    values = {rule: {"within": [], "across": []} for rule in RULES}
    for index in range(len(rows)):
        kept = _pool(rows[:index] + rows[index+1:])
        total = combine(kept.values())["opportunities"]
        for rule, cells in views(kept).items():
            within, same, change = (cells[k] for k in CATEGORIES)
            values[rule]["within"].append(contribution(within, total))
            values[rule]["across"].append(contribution(combine((same, change)), total))

    def limits(nums):
        return [min(nums), max(nums)] if nums and None not in nums else None

    return {rule: {k: limits(v) for k, v in pairs.items()} for rule, pairs in values.items()}


def summarize(rows, baseline):
    if len(rows) != baseline["recording_count"] or not rows:
        raise ValueError("Recording count changed.")
    for row in rows:
        views(row)
    atoms = _pool(rows)
    check_baseline(atoms, baseline)
    return {
        "recording_count": len(rows),
        "atoms": atoms,
        "within_decision": within_decision(atoms),
        "leave_one_out_per_10000": _influence(rows),
    }
