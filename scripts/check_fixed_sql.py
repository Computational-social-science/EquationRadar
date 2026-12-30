"""Verify a fixed-cohort summary against independently reconstructed SQL counts."""

import argparse
from collections import Counter
from fractions import Fraction
import json
from math import fsum, isclose
from pathlib import Path
from random import Random
import sqlite3

from check_srbench_sql import DATA, KEY, check, read_rows


SOURCE = (
    "https://media.githubusercontent.com/media/cavalab/srbench/"
    "e5ded4715ed5721703353d3500a2fdb99004faf1/results/ground-truth_results.feather"
)
DOMAIN = "Feynman"
METHODS = ("AIFeynman", "Operon")
LEVELS = (0.0, 0.001, 0.01, 0.1)
PLANNED_TASKS, PLANNED_SEEDS = 116, 10
DRAW_COUNT, CONFIDENCE, RANDOM_SEED = 20_000, 0.95, 20261230
CATEGORIES = ("both", "symbolic_only", "fit_only", "neither")
METRICS = {"symbolic": "symbolic_only", "fit": "fit_only"}

COHORT = """
WITH required(arm, noise) AS (
    VALUES ('AIFeynman', 0.0), ('AIFeynman', 0.001),
           ('AIFeynman', 0.01), ('AIFeynman', 0.1),
           ('Operon', 0.0), ('Operon', 0.001),
           ('Operon', 0.01), ('Operon', 0.1)
),
scoped AS (
    SELECT task, seed, arm, noise, recorded, sym, fit
    FROM v JOIN required USING (arm, noise)
    WHERE domain = 'Feynman'
),
candidates AS (SELECT DISTINCT task, seed FROM scoped),
cohort AS (
    SELECT c.task, c.seed FROM candidates c
    WHERE NOT EXISTS (
        SELECT r.arm, r.noise FROM required r
        EXCEPT
        SELECT s.arm, s.noise FROM scoped s
        WHERE s.task = c.task AND s.seed = c.seed
    )
)
"""


def sql_counts(db):
    """Return common keys and SQL four-cell tables by noise, equation and arm."""
    invalid = db.execute(COHORT + """
        SELECT EXISTS (
            SELECT 1 FROM scoped GROUP BY task, seed, arm, noise HAVING count(*) > 1
        ), EXISTS (
            SELECT 1 FROM scoped
            WHERE task IS NULL OR typeof(seed) != 'integer'
                OR sym IS NULL OR sym NOT IN (0, 1) OR sym IS NOT recorded
                OR fit IS NULL OR fit NOT IN (0, 1)
        )
    """).fetchone()
    check(not invalid[0], "duplicate equation/seed/arm/noise key")
    check(not invalid[1], "invalid trial key or primitive flags")

    seeds = {}
    for task, seed in db.execute(COHORT + "SELECT * FROM cohort ORDER BY task, seed"):
        seeds.setdefault(task, []).append(seed)
    check(seeds, "empty fixed cohort")
    check(
        len(seeds) <= PLANNED_TASKS
        and all(len(values) <= PLANNED_SEEDS for values in seeds.values()),
        "retained cohort exceeds planned coverage",
    )

    by_noise = {noise: {} for noise in LEVELS}
    rows = db.execute(COHORT + """
        SELECT noise, task, arm,
            sum(sym = 1 AND fit = 1),
            sum(sym = 1 AND fit = 0),
            sum(sym = 0 AND fit = 1),
            sum(sym = 0 AND fit = 0)
        FROM scoped JOIN cohort USING (task, seed)
        GROUP BY noise, task, arm
        ORDER BY noise, task, arm
    """)
    for noise, task, arm, *counts in rows:
        check(sum(counts) == len(seeds[task]), "four-cell count does not conserve keys")
        by_noise[noise].setdefault(task, {})[arm] = dict(zip(CATEGORIES, counts))
    return seeds, by_noise


def percentile(ordered, probability):
    rank = (len(ordered) - 1) * probability
    low = int(rank)
    span = rank - low
    return ordered[low] + span * (ordered[min(low + 1, len(ordered) - 1)] - ordered[low])


def bootstrap(series):
    """Apply each resampled equation-index vector to all paired contrasts."""
    size = len(series[0])
    if size < 2:
        return [None] * len(series)
    rng = Random(RANDOM_SEED)
    indices = range(size)
    samples = [[] for _ in series]
    paired_rates = [[float(rate * 100) for rate in rates] for rates in series]

    for _ in range(DRAW_COUNT):
        draw = [rng.choice(indices) for _ in indices]
        for rates, estimates in zip(paired_rates, samples):
            estimates.append(fsum(rates[index] for index in draw) / size)

    for estimates in samples:
        estimates.sort()
    return [[percentile(values, p) for p in (0.025, 0.975)] for values in samples]


def contrast(differences, sizes):
    rates = [Fraction(diff, size) for diff, size in zip(differences, sizes)]
    total = sum(rates)
    size = len(rates)
    deletion = None
    if size > 1:
        deletion = [float((total - rate) * 100 / (size - 1)) for rate in (max(rates), min(rates))]
    return rates, {
        "equal_weight_pp": float(total * 100 / size),
        "pooled_pp": float(Fraction(100 * sum(differences), sum(sizes))),
        "leave_one_out_pp": deletion,
        "wins": sum(diff > 0 for diff in differences),
        "ties": differences.count(0),
        "losses": sum(diff < 0 for diff in differences),
    }


def summarize(seeds, by_noise):
    keys = sum(map(len, seeds.values()))
    histogram = Counter(map(len, seeds.values()))
    tasks = sorted(seeds)
    sizes = [len(seeds[task]) for task in tasks]
    levels, series, contrasts = [], [], []
    for noise, equations in by_noise.items():
        joint = {
            method: {
                name: sum(equations[task][method][name] for task in tasks)
                for name in CATEGORIES
            }
            for method in METHODS
        }
        for cells in joint.values():
            fits = cells["fit_only"] + cells["both"]
            cells["fit_only_fraction"] = cells["fit_only"] / fits if fits else None

        level = {"noise": noise, "counts_by_equation": equations, "joint": joint, "contrasts": {}}
        for metric, marginal in METRICS.items():
            differences = []
            for task in tasks:
                left, right = (equations[task][method] for method in METHODS)
                differences.append(left["both"] + left[marginal] - right["both"] - right[marginal])
            rates, estimate = contrast(differences, sizes)
            level["contrasts"][metric] = estimate
            series.append(rates)
            contrasts.append(estimate)
        levels.append(level)

    for estimate, interval in zip(contrasts, bootstrap(series)):
        estimate["bootstrap_95_pp"] = interval

    return {
        "source": SOURCE,
        "sha256": KEY,
        "domain": DOMAIN,
        "methods": list(METHODS),
        "planned_equations": PLANNED_TASKS,
        "planned_seeds_per_equation": PLANNED_SEEDS,
        "bootstrap": {"draws": DRAW_COUNT, "confidence": CONFIDENCE, "random_seed": RANDOM_SEED},
        "cohort": {
            "equations": len(seeds),
            "keys": keys,
            "excluded_keys": PLANNED_TASKS * PLANNED_SEEDS - keys,
            "seed_count_distribution": {str(size): count for size, count in sorted(histogram.items())},
            "seeds_by_equation": seeds,
        },
        "levels": levels,
        "reversal_preserved": all(
            level["contrasts"]["symbolic"]["equal_weight_pp"] > 0
            and level["contrasts"]["fit"]["equal_weight_pp"] < 0
            for level in levels
        ),
    }


def compare(expected, observed, label="$", tolerance=0.0):
    """Compare JSON structure and exact counts, with tolerance for calculated rates."""
    if isinstance(expected, dict):
        check(isinstance(observed, dict) and expected.keys() == observed.keys(), f"{label}: keys differ")
        for key, value in expected.items():
            limit = 1e-9 if key.endswith("_pp") else 1e-11 if key == "fit_only_fraction" else 0.0
            compare(value, observed[key], f"{label}.{key}", limit)
    elif isinstance(expected, list):
        check(isinstance(observed, list) and len(expected) == len(observed), f"{label}: length differs")
        for i, (value, other) in enumerate(zip(expected, observed)):
            compare(value, other, f"{label}[{i}]", tolerance)
    elif isinstance(expected, float):
        valid = type(observed) in (int, float) and isclose(
            expected, observed, rel_tol=0.0, abs_tol=tolerance
        )
        check(valid, f"{label}: expected {expected!r}, received {observed!r}")
        if label.endswith((".equal_weight_pp", ".pooled_pp")):
            check(
                (expected > 0, expected < 0) == (observed > 0, observed < 0),
                f"{label}: sign differs",
            )
    else:
        check(
            type(expected) is type(observed) and expected == observed,
            f"{label}: expected {expected!r}, received {observed!r}",
        )


def verify(db, observed):
    expected = summarize(*sql_counts(db))
    compare(expected, observed)
    return expected["cohort"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feather", type=Path)
    parser.add_argument("--summary", type=Path, default=DATA / "srbench_2021_fixed.json")
    args = parser.parse_args()
    observed = json.loads(args.summary.read_text(encoding="utf-8"))
    with sqlite3.connect(":memory:") as db:
        read_rows(db, args.feather)
        cohort = verify(db, observed)
    print(
        f"Verified {cohort['equations']} equations and {cohort['keys']} keys "
        "across 4 noise levels and 8 contrasts"
    )


if __name__ == "__main__":
    main()
