"""Compute the frozen SRBench common-cohort comparison or replay its summary."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench_harness.summary import paired_bootstrap_interval
from scripts.audit_srbench import DATA, DIGEST, GROUPS, NOISE, SOURCE, index, read, require


DOMAIN = "Feynman"
METHODS = ("AIFeynman", "Operon")
PLANNED_EQUATIONS = GROUPS[DOMAIN]
PLANNED_SEEDS = 10
BOOTSTRAP = dict(draws=20_000, confidence=0.95, random_seed=20261230)
OUTCOMES = {
    (True, True): "both",
    (True, False): "symbolic_only",
    (False, True): "fit_only",
    (False, False): "neither",
}
OUTCOME_NAMES = OUTCOMES.values()
OUTPUT = DATA / "srbench_2021_fixed.json"


def common_seeds(cells):
    """Select only equation and seed identifiers available in every arm."""
    common = set.intersection(*(set(cells.get((DOMAIN, noise, method), ()))
                                for noise in NOISE for method in METHODS))
    require(common, "empty_common_cohort")
    by_equation = defaultdict(list)
    for equation, seed in sorted(common):
        by_equation[equation].append(seed)
    return dict(by_equation)


def trial_counts(arm, equation, seeds):
    observed = Counter(OUTCOMES[tuple(arm[equation, seed][:2])] for seed in seeds)
    return {outcome: observed[outcome] for outcome in OUTCOME_NAMES}


def from_cells(cells):
    """Aggregate only on the keys common to all eight cells."""
    seeds_by_equation = common_seeds(cells)
    levels = []
    for noise in NOISE:
        counts = {
            equation: {
                method: trial_counts(cells[DOMAIN, noise, method], equation, seeds)
                for method in METHODS
            }
            for equation, seeds in seeds_by_equation.items()
        }
        levels.append({"noise": noise, "counts_by_equation": counts})
    return summarize(seeds_by_equation, levels)


def cohort_record(seeds_by_equation):
    require(0 < len(seeds_by_equation) <= PLANNED_EQUATIONS, "wrong_equation_count")
    for equation, seeds in seeds_by_equation.items():
        require(isinstance(equation, str) and equation, "invalid_equation")
        require(isinstance(seeds, list) and 0 < len(seeds) <= PLANNED_SEEDS
                and all(type(seed) is int for seed in seeds)
                and seeds == sorted(set(seeds)), "invalid_common_seeds")
    require(len({seed for seeds in seeds_by_equation.values() for seed in seeds})
            <= PLANNED_SEEDS, "wrong_seed_universe")
    distribution = Counter(map(len, seeds_by_equation.values()))
    keys = sum(map(len, seeds_by_equation.values()))
    return {
        "equations": len(seeds_by_equation),
        "keys": keys,
        "excluded_keys": PLANNED_EQUATIONS * PLANNED_SEEDS - keys,
        "seed_count_distribution": {str(n): distribution[n] for n in sorted(distribution)},
        "seeds_by_equation": seeds_by_equation,
    }


def validate_counts(counts_by_equation, seeds_by_equation):
    require(counts_by_equation.keys() == seeds_by_equation.keys(), "wrong_common_equations")
    for equation, arms in counts_by_equation.items():
        require(arms.keys() == set(METHODS), "wrong_methods")
        for counts in arms.values():
            require(counts.keys() == set(OUTCOME_NAMES), "wrong_outcome_categories")
            require(all(type(count) is int and count >= 0 for count in counts.values()),
                    "invalid_outcome_counts")
            require(sum(counts.values()) == len(seeds_by_equation[equation]),
                    "wrong_common_seed_count")


def joint_counts(counts_by_equation, method):
    joint = {outcome: sum(arms[method][outcome] for arms in counts_by_equation.values())
             for outcome in OUTCOME_NAMES}
    high_fits = joint["both"] + joint["fit_only"]
    joint["fit_only_fraction"] = joint["fit_only"] / high_fits if high_fits else None
    return joint


def hit_difference(arms, category):
    left, right = (arms[method] for method in METHODS)
    return left["both"] + left[category] - right["both"] - right[category]


def leave_one_out(differences):
    if len(differences) < 2:
        return None
    total = sum(differences.values())
    scale = Fraction(100, len(differences) - 1)
    return [float((total - extreme(differences.values())) * scale) for extreme in (max, min)]


def contrast(counts_by_equation, seeds_by_equation, category):
    differences = {equation: hit_difference(counts_by_equation[equation], category)
                   for equation in sorted(seeds_by_equation)}
    fractions = {equation: Fraction(gap, len(seeds_by_equation[equation]))
                 for equation, gap in differences.items()}
    # Each contrast supplies the same sorted equation IDs and resets the same RNG.
    sample = {equation: float(gap) for equation, gap in fractions.items()}
    interval = paired_bootstrap_interval(sample, dict.fromkeys(sample, 0.0), **BOOTSTRAP)
    return {
        "equal_weight_pp": float(100 * sum(fractions.values()) / len(fractions)),
        "pooled_pp": float(Fraction(100 * sum(differences.values()),
                                    sum(map(len, seeds_by_equation.values())))),
        "bootstrap_95_pp": ([100 * interval.lower, 100 * interval.upper]
                            if interval.lower is not None else None),
        "leave_one_out_pp": leave_one_out(fractions),
        "wins": sum(gap > 0 for gap in differences.values()),
        "ties": sum(gap == 0 for gap in differences.values()),
        "losses": sum(gap < 0 for gap in differences.values()),
    }


def summarize_level(noise, counts, seeds_by_equation):
    validate_counts(counts, seeds_by_equation)
    return {
        "noise": noise,
        "counts_by_equation": counts,
        "joint": {method: joint_counts(counts, method) for method in METHODS},
        "contrasts": {
            "symbolic": contrast(counts, seeds_by_equation, "symbolic_only"),
            "fit": contrast(counts, seeds_by_equation, "fit_only"),
        },
    }


def summarize(seeds_by_equation, raw_levels):
    cohort = cohort_record(seeds_by_equation)
    require([level["noise"] for level in raw_levels] == list(NOISE), "wrong_noise_levels")
    levels = [summarize_level(noise, raw["counts_by_equation"], seeds_by_equation)
              for noise, raw in zip(NOISE, raw_levels, strict=True)]
    return {
        "source": SOURCE,
        "sha256": DIGEST,
        "domain": DOMAIN,
        "methods": list(METHODS),
        "planned_equations": PLANNED_EQUATIONS,
        "planned_seeds_per_equation": PLANNED_SEEDS,
        "bootstrap": BOOTSTRAP,
        "cohort": cohort,
        "levels": levels,
        "reversal_preserved": all(level["contrasts"]["symbolic"]["equal_weight_pp"] > 0
                                  and level["contrasts"]["fit"]["equal_weight_pp"] < 0
                                  for level in levels),
    }


def encode(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False,
                       ensure_ascii=False) + "\n").encode("utf-8")


def verify(raw):
    """Recompute all estimates and validate all frozen metadata from embedded counts."""
    record = json.loads(raw)
    rebuilt = summarize(record["cohort"]["seeds_by_equation"], record["levels"])
    require(encode(rebuilt) == raw, "fixed_cohort_summary_drift")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feather", type=Path, nargs="?")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write and args.feather is None:
        parser.error("--write requires the pinned Feather archive.")
    if args.feather is not None:
        raw = encode(from_cells(index(read(args.feather))))
        if args.write:
            OUTPUT.write_bytes(raw)
        require(OUTPUT.read_bytes() == raw, "fixed_cohort_archive_drift")
    else:
        raw = OUTPUT.read_bytes()
        verify(raw)
    print(OUTPUT.name, sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
