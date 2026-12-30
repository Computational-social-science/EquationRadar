"""A direct finite oracle. Run from the repository root with python -m scripts.verify_word_order."""

from __future__ import annotations

import argparse
from collections import defaultdict
from fractions import Fraction
from itertools import product
import json
import math
from pathlib import Path

from bench_harness.word_order import adjacent_expectations, analyze

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "data/phase1/order_controls.json"
ALPHABET = (0, 1, 2)
TOLERANCE = 1e-10
Sequence = tuple[int, ...]


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ArithmeticError(message)


def observations(s: Sequence) -> tuple[tuple, tuple, tuple]:
    counts = tuple(s.count(symbol) for symbol in ALPHABET)
    growth = tuple(len(set(s[:k])) for k in range(1, len(s) + 1))
    first = tuple(s.index(i) if i in s else None for i in ALPHABET)
    return counts, (counts, growth), (counts, first)


def direct(s: Sequence) -> tuple[int, ...]:
    return tuple(sum(x == y for x, y in zip(s, s[h:])) for h in range(1, len(s) + 1))


def expectation(rows: list[tuple[int, ...]]) -> tuple[Fraction, ...]:
    return tuple(Fraction(sum(col), len(rows)) for col in zip(*rows, strict=True))


def risk(classes, scores: dict) -> dict:
    """Average exact squared loss and ambiguity under equal string weights."""
    total = Fraction()
    varying = 0
    for group in classes.values():
        y = [scores[s][0] for s in group]
        avg = Fraction(sum(y), len(y))
        loss = sum(t * t for t in y) - len(y) * avg * avg
        require(loss == sum((t - avg) ** 2 for t in y), "centering disagrees")
        if max(y) != min(y):
            varying += len(group)
        total += loss
    return {
        "groups": len(classes),
        "ambiguous_strings": varying,
        "risk_fraction": str(total / len(scores)),
    }


def check_length(n: int) -> dict:
    if n not in range(1, 9):
        raise ValueError("The finite oracle covers lengths one through eight.")
    scores = {}
    inventory, path, labelled = (defaultdict(list) for _ in range(3))
    for s in product(ALPHABET, repeat=n):
        scores[s] = direct(s)
        counts, growth, first = observations(s)
        inventory[counts].append(s)
        path[growth].append(s)
        labelled[first].append(s)

    means = {c: expectation([scores[s] for s in group]) for c, group in inventory.items()}
    wrong = 0
    max_error = 0.0
    for (counts, _), group in labelled.items():
        given_counts = means[counts]
        given_first = expectation([scores[s] for s in group])
        adjacent = expectation([tuple(int(x == y) for x, y in zip(s, s[1:])) for s in group])
        wrong += int(given_counts != given_first)
        for s in group:
            rational = analyze(s, range(1, n + 1), exact=True)
            numeric = analyze(s, range(1, n + 1))
            require(rational.orders_fixed == len(group), "fixed-first order count")
            require(rational.orders_counts == len(inventory[counts]), "multinomial order count")
            max_error = max(
                max_error,
                abs(numeric.log2_counts - math.log2(len(inventory[counts]))),
                abs(numeric.log2_fixed - math.log2(len(group))),
            )
            require(tuple(adjacent_expectations(s, exact=True)) == adjacent, "adjacent positions")
            for x, y in zip(adjacent_expectations(s), adjacent, strict=True):
                max_error = max(max_error, abs(x - float(y)))
            for j, truth in enumerate(scores[s]):
                check = rational.lags[j + 1]
                approx = numeric.lags[j + 1]
                require(check.opportunities == approx.opportunities == n - j - 1, "lag denominator")
                require(check.observed == approx.observed == truth, "observed pair count")
                require(check.fixed_first == given_first[j], "fixed-first expectation")
                require(check.counts_only == given_counts[j], "counts-only expectation")
                max_error = max(
                    max_error,
                    abs(approx.fixed_first - float(given_first[j])),
                    abs(approx.counts_only - float(given_counts[j])),
                )
    require(math.isfinite(max_error) and max_error < TOLERANCE, "floating deviation")
    row = {
        "length": n,
        "strings": len(scores),
        "distinct_counts": len(inventory),
        "distinct_first_and_counts": len(labelled),
        "positive_lag_checks": len(scores) * (n - 1),
        "missing_lag_checks": len(scores),
        "counts_substitution_detected_in_groups": wrong,
        "all_absolute_errors_below_1e_minus_10": True,
    }
    if n == 8:
        risks = {k: risk(v, scores) for k, v in (
            ("counts", inventory), ("counts_growth", path), ("counts_first", labelled)
        )}
        losses = [Fraction(r["risk_fraction"]) for r in risks.values()]
        require(losses[0] >= losses[1] >= losses[2] >= 0, "refined risk increased")
        row["adjacent_loss"] = risks
    return row


def check_controls(stage: str = "all") -> dict:
    if stage not in {"development", "all"}:
        raise ValueError("Unknown control series.")
    witness = (0, 0, 1, 0, 1, 1)
    other = (0, 0, 1, 1, 1, 0)
    require(observations(witness) == observations(other), "non-identical witness")
    require((direct(witness)[0], direct(other)[0]) == (2, 3), "undetected repeat difference")
    renamed = tuple((2, 0, 1)[x] for x in witness)
    require(analyze(renamed, exact=True) == analyze(witness, exact=True), "alphabet dependence")
    results = {"development": [check_length(n) for n in range(1, 8)]}
    if stage == "all":
        results["reserved"] = [check_length(8)]
    for rows in results.values():
        require(sum(r["counts_substitution_detected_in_groups"] for r in rows) > 0,
                "deliberately wrong counts-only substitution went undetected")
    return {
        "alphabet_size": len(ALPHABET),
        "weight": "uniform over strings within each length",
        "target": "number of identical adjacent pairs",
        "scope": "finite mathematical controls only",
        "stages": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--development", action="store_true")
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = check_controls("development" if args.development else "all")
    body = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.check:
        require(RESULT.read_text(encoding="utf-8") == body, "finite oracle differs from record")
        print("Verified all 9,840 finite strings against the saved record.")
    elif args.write:
        with RESULT.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(body)
        print(json.dumps(result["stages"]["reserved"], indent=2))
    else:
        print(json.dumps(result["stages"]["development"][-1], indent=2))


if __name__ == "__main__":
    main()
