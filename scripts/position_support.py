"""Account for squared residuals using the observed training ranges.

This post hoc diagnostic uses every scheduled comparison cell of each complete
method. It is descriptive and supplies no new scores for ranking or causal
inference.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math

from bench_harness.position_scores import summary
from scripts import fit_positions as plan
from scripts.measure_speech import require
from scripts.position_reference import reference_score
from scripts.score_positions import COMPARATORS, METHODS, SETS, close, predictions

SUMMARY_SHA256 = "1898577ef0025305cd3fac96f8568b1f6a7fb5b12c821a85f26455d1d3ebc332"
BINS = 10
COMPARISON_CELLS = 140


def verified_bytes(path, expected):
    content = path.read_bytes()
    require(sha256(content).hexdigest() == expected, f"Frozen digest mismatch for {path.name}.")
    return content


def load_inputs():
    report = json.loads(verified_bytes(plan.SUMMARY, SUMMARY_SHA256))
    raw_trials = verified_bytes(plan.TRIALS, report["trials_sha256"])
    trials = [json.loads(line) for line in raw_trials.splitlines()]
    for trial, job in zip(trials, plan.jobs(), strict=True):
        require(all(trial["record"][key] == value for key, value in job.items()),
                "Published trial schedule mismatch.")
    require(len(trials) == report["total_attempts"]
            and sum(t["status"] == "ok" for t in trials) == report["total_scored"],
            "Published trial counts mismatch.")
    matrices = {label: plan.read_matrix(label) for label in SETS}
    for label, rows in matrices.items():
        require(plan.digest(rows) == report["matrix_sha256"][label],
                f"Published {label} matrix digest mismatch.")
    require(len(matrices["reserved"]) == COMPARISON_CELLS, "Comparison size changed.")
    return report, trials, matrices


def training_exterior(first, reserved):
    counts, masks = {}, {}
    for feature in ("x0", "x1", "x2"):
        training = [row[feature] for row in first]
        low, high = min(training), max(training)
        mask = [not low <= row[feature] <= high for row in reserved]
        counts[feature] = {
            "cells": sum(mask),
            "recordings": sum(any(mask[start:start + BINS]) for start in range(0, len(mask), BINS)),
        }
        masks[feature] = mask
    return counts, masks["x1"]


def checked_rmse(rows, estimates, expected):
    require(estimates is not None, "Published score has undefined predictions.")
    rmse = reference_score([row["y"] for row in rows], estimates, bins=BINS)["rmse"]
    close(rmse, expected["rmse"])
    return rmse


def comparison_parts(rows, estimates, mask, rmse):
    terms = [(value - row["y"]) ** 2 for row, value in zip(rows, estimates, strict=True)]
    outside = math.fsum(term for term, masked in zip(terms, mask, strict=True) if masked)
    inside = math.fsum(term for term, masked in zip(terms, mask, strict=True) if not masked)
    close((outside + inside) / len(rows), rmse ** 2, loss=True)
    return outside, inside, rmse


def trial_parts(trial, matrices, mask):
    record, status, metrics = trial["record"], trial["status"], trial["metrics"]
    if record["fit"]["status"] != "ok":
        require(status == record["fit"]["status"] and not metrics, "Published fit status mismatch.")
        return None
    for label in SETS:
        rows = matrices[label]
        estimates = predictions(record, rows)
        if label == "reserved" and estimates is None:
            require(status == "undefined_on_comparison" and set(metrics) == {"first"},
                    "Published undefined score mismatch.")
            return None
        rmse = checked_rmse(rows, estimates, metrics[label])
    require(status == "ok" and set(metrics) == set(SETS), "Published score status mismatch.")
    return comparison_parts(rows, estimates, mask, rmse)


def control_parts(report, matrices, mask):
    mean = math.fsum(row["y"] for row in matrices["first"]) / len(matrices["first"])
    for key in COMPARATORS:
        field = {"m1": "m1", "m2": "x1"}.get(key)
        for label in SETS:
            rows = matrices[label]
            estimates = [mean] * len(rows) if field is None else [row[field] for row in rows]
            rmse = checked_rmse(rows, estimates, report["controls"][key][label])
        yield key, comparison_parts(rows, estimates, mask, rmse)


def pooled(parts, planned, cells):
    """Weight each comparison cell in each scheduled run equally."""
    runs = len(parts)
    result = {
        "planned_runs": planned,
        "scored_runs": runs,
        "scored_comparison_cells": cells * runs,
        "pooled_mse": None,
        "x1_exterior_sse_share": None,
    }
    if runs == 0 or runs != planned:
        return result, None
    denominator = cells * runs
    outside = math.fsum(p[0] for p in parts)
    inside = math.fsum(p[1] for p in parts)
    mse = (outside + inside) / denominator
    close(mse, math.fsum(p[2] ** 2 for p in parts) / runs, loss=True)
    result["pooled_mse"] = mse
    if outside + inside > 0:
        result["x1_exterior_sse_share"] = outside / (outside + inside)
    return result, (outside / denominator, inside / denominator)


def mse_change(position, crossings, expected):
    """Subtract contributions that each use their whole arm's denominator."""
    if position is None or crossings is None:
        require(expected is None, "Published contrast has an incomplete arm.")
        return None
    outside = crossings[0] - position[0]
    inside = crossings[1] - position[1]
    total = outside + inside
    left = expected["left_rmse"]
    right = expected["right_rmse"]
    close(math.sqrt(sum(crossings)), left)
    close(math.sqrt(sum(position)), right)
    close(left - right, expected["difference"])
    close(total, left ** 2 - right ** 2, loss=True)
    return {"x1_exterior": outside, "x1_complement": inside, "total": total}


def account(report, trials, matrices):
    first, reserved = (matrices[label] for label in SETS)
    exterior, mask = training_exterior(first, reserved)
    cells = len(reserved)
    parts_by_group = defaultdict(list)
    for trial in trials:
        record = trial["record"]
        parts_by_group[record["arm"], record["method"]].append(trial_parts(trial, matrices, mask))
    controls = {key: pooled([parts], 1, cells)[0]
                for key, parts in control_parts(report, matrices, mask)}
    arms, pools = {}, {}
    for arm in plan.ARMS:
        arms[arm] = {}
        for method in METHODS:
            attempts = parts_by_group[arm, method]
            stats = report["arms"][arm][method]
            parts = [part for part in attempts if part is not None]
            require(len(attempts) == stats["planned"] and len(parts) == stats["scored"]
                    and cells * len(parts) == stats["scored_predictions"],
                    "Published method counts mismatch.")
            arms[arm][method], pools[arm, method] = pooled(parts, len(attempts), cells)
            if pools[arm, method] is not None:
                close(summary([p[2] for p in parts]), stats["rmse"])
            else:
                require(stats["rmse"] is None, "Published RMSE has an incomplete arm.")
    return {
        "scope": "Post hoc residual accounting over fixed predictions. Descriptive only.",
        "comparison_cells": cells,
        "comparison_recordings": cells // BINS,
        "strictly_outside_training_range": exterior,
        "controls": controls,
        "arms": arms,
        "crossings_minus_position_pooled_mse": {
            method: mse_change(pools["position", method], pools["crossings", method],
                               report["crossings_minus_position"][method])
            for method in METHODS
        },
    }


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    result = account(*load_inputs())
    print(json.dumps(result, allow_nan=False, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
