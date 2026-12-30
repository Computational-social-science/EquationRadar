"""Score the immutable solver ledger against complete ordered recordings."""

from __future__ import annotations

import argparse
from collections import Counter
from itertools import combinations
import json
import math
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from bench_harness.metrics import EvaluationError, evaluate, parse_expression
from bench_harness.position_scores import paired, score, summary
from scripts import fit_positions as plan
from scripts.measure_speech import render, require, sha, write_new
from scripts.position_reference import predict, reference_paired, reference_score

COMPARATORS = ("mean", "m1", "m2")
SETS = ("first", "reserved")
METHODS = plan.SIMPLE + plan.NATIVE


def close(a, b, *, loss=False):
    if isinstance(a, dict):
        require(isinstance(b, dict) and a.keys() == b.keys(), "Score fields disagree.")
        for key in a:
            close(a[key], b[key], loss=key == "losses")
    elif isinstance(a, (list, tuple)):
        for s, t in zip(a, b, strict=True):
            close(s, t, loss=loss)
    else:
        require(math.isfinite(a) and math.isfinite(b)
                and math.isclose(a, b, abs_tol=1e-8, rel_tol=1e-10 if loss else 0),
                "Independent score mismatch.")


def predictions(fit, rows):
    formula = fit["fit"]["formula"]
    columns = plan.features(fit, rows)
    tree = parse_expression(formula, tuple(columns))
    try:
        independent = predict(formula, columns)
    except ValueError:
        independent = None
    try:
        result = [evaluate(tree, dict(zip(columns, values, strict=True)))
                  for values in zip(*columns.values(), strict=True)]
    except EvaluationError:
        require(independent is None, "Only one interpreter rejected the formula.")
        return None
    require(independent is not None, "Independent formula interpreter failed.")
    close(result, independent)
    return result


def checked_score(rows, estimates):
    observed = [r["y"] for r in rows]
    result = score(observed, estimates)
    close(result, reference_score(observed, estimates))
    # Score the displayed group means separately from the underlying rows.
    # The second path uses all unordered pairs of recordings at each position.
    errors = (np.asarray(observed) - np.asarray(estimates)).reshape(-1, 10)
    centre = np.mean(errors, axis=0)
    curve = float(np.sqrt(np.mean(centre ** 2)))
    scatter = float(np.sqrt(np.mean((errors - centre) ** 2)))
    n = len(observed) // 10
    signed = [x-y for x, y in zip(observed, estimates, strict=True)]
    direct = math.sqrt(math.fsum((math.fsum(signed[k::10]) / n) ** 2 for k in range(10)) / 10)
    distinct = math.fsum((u-v)**2 for k in range(10) for u, v in combinations(signed[k::10], 2))
    close(curve, direct)
    close(scatter, math.sqrt(distinct / (10 * n * n)))
    close(result["rmse"]**2, curve**2 + scatter**2, loss=True)
    result.update(curve_rmse=curve, between_recording_rmse=scatter)
    return result


def checked_pair(left, right):
    values = paired(left, right)
    close(values, reference_paired(left, right))
    lo, hi = values["interval_95"]
    a, b = values["omission_range"]
    if hi < 0 and b < 0:
        direction = "lower"
    elif lo > 0 and a > 0:
        direction = "higher"
    else:
        direction = "unresolved"
    return {**values, "direction": direction}


def score_one(fit, matrices):
    status = fit["fit"]["status"]
    body = {"record": fit, "status": status, "metrics": {}}
    if status != "ok":
        return body, None
    losses = None
    for label in SETS:
        rows = matrices[label]
        estimated = predictions(fit, rows)
        if estimated is None:
            require(label != "first", "A training formula became undefined.")
            body["status"] = "undefined_on_comparison"
            return body, None
        result = checked_score(rows, estimated)
        losses = result.pop("losses")
        if label == "first":
            recorded = fit["fit"].get("diagnostics", {}).get("training_mse")
            if recorded is not None:
                close(result["rmse"] ** 2, recorded, loss=True)
        body["metrics"][label] = result
    return body, losses


def fixed_controls(matrices, mean):
    controls, losses = {}, {}
    for key in COMPARATORS:
        controls[key] = {}
        for label, rows in matrices.items():
            field = {"m1": "m1", "m2": "x1"}.get(key)
            values = [r[field] if field else mean for r in rows]
            result = checked_score(rows, values)
            loss = result.pop("losses")
            controls[key][label] = result
            if label == "reserved":
                losses[key] = [loss]
    return controls, losses


def profile(trials, method):
    expected = 5 if method in plan.NATIVE else 1
    ids = [t["record"]["seed"] for t in trials]
    require(ids == list(plan.SEEDS[:expected]), "A method's seed schedule changed.")
    valid = [t for t in trials if t["status"] == "ok"]
    stats = {
        "planned": expected, "scored": len(valid),
        "status_counts": dict(Counter(t["status"] for t in trials)),
        "wall_sec_all_attempts": summary([t["record"]["fit"]["elapsed_s"] for t in trials]),
        "scored_predictions": 140 * len(valid),
        "outside": sum(t["metrics"]["reserved"]["outside"] for t in valid),
        "outside_training": sum(t["metrics"]["first"]["outside"] for t in valid),
        "rmse": None, "mae": None, "ast_nodes": None, "contrasts": {},
        "curve_rmse": None, "between_recording_rmse": None,
    }
    if len(valid) == expected:
        for metric in ("rmse", "mae", "curve_rmse", "between_recording_rmse"):
            stats[metric] = summary([t["metrics"]["reserved"][metric] for t in valid])
        stats["ast_nodes"] = summary([t["record"]["ast_nodes"] for t in valid])
    return stats


def eligibility(stats):
    if stats["scored"] != stats["planned"]:
        return "incomplete"
    if stats["outside"] or stats["outside_training"]:
        return "invalid_rate"
    if not all(k in stats["contrasts"] for k in ("mean", "m2", "linear")):
        return "missing_comparator"
    if all(stats["contrasts"][k]["direction"] == "lower" for k in ("mean", "m2", "linear")):
        return "independent_follow_up"
    return "no_consistent_gain"


def comparisons(profiles, pools, references):
    for arm, methods in profiles.items():
        for method, stats in methods.items():
            left = pools.get((arm, method))
            if left:
                for key in ("mean", "m2", "linear"):
                    if key == method:
                        continue
                    right = references.get(key) or pools.get((arm, key))
                    if right:
                        stats["contrasts"][key] = checked_pair(left, right)
                if method == "linear" and (arm, "linear_no_position") in pools:
                    stats["contrasts"]["linear_no_position"] = checked_pair(
                        left, pools[arm, "linear_no_position"])
            if method in plan.NATIVE:
                stats["follow_up"] = eligibility(stats)
    return {method: checked_pair(pools["crossings", method], pools["position", method])
            if all((arm, method) in pools for arm in plan.ARMS) else None
            for method in METHODS}


def assess(fits, matrices, seal):
    # The caller also checks this before opening the comparison matrix.
    require(plan.commitment(fits, matrices["first"], seal["commit_sha"]) == seal,
            "Sealed training ledger changed.")
    controls, references = fixed_controls(matrices, seal["mean"])
    rows, raw_losses = zip(*(score_one(fit, matrices) for fit in fits), strict=True)
    profiles, pools = {}, {}
    for arm in plan.ARMS:
        profiles[arm] = {}
        for method in METHODS:
            subset = [(r, l) for r, l in zip(rows, raw_losses, strict=True)
                      if r["record"]["arm"] == arm and r["record"]["method"] == method]
            stats = profile([r for r, _ in subset], method)
            profiles[arm][method] = stats
            if stats["scored"] == stats["planned"]:
                pools[arm, method] = [losses for _, losses in subset]
    shifts = comparisons(profiles, pools, references)
    return list(rows), {
        "study": plan.STUDY, "scope": "exploratory", "controls": controls,
        "arms": profiles, "crossings_minus_position": shifts,
        "total_attempts": len(rows), "total_scored": sum(r["status"] == "ok" for r in rows),
        "wall_sec_all_fits": math.fsum(r["record"]["fit"]["elapsed_s"] for r in rows),
        "matrix_sha256": {k: plan.digest(matrices[k]) for k in SETS},
    }



def encode(rows):
    return "".join(json.dumps(row, allow_nan=False, ensure_ascii=False, separators=(",", ":")) + "\n"
                   for row in rows).encode("utf-8")


def run(*, check):
    plan.speech.original.strict._check_runtime()
    plan.check_design()
    seal = json.loads(plan.SEAL.read_bytes())
    train = plan.read_matrix("first")
    if check:
        fits = [json.loads(row)["record"] for row in plan.TRIALS.read_bytes().splitlines()]
    else:
        require(not plan.TRIALS.exists() and not plan.SUMMARY.exists(), "Use --check to replay.")
        fits = [json.loads((plan.JOBS / (j["run_id"] + ".json")).read_bytes()) for j in plan.jobs()]
    require(plan.commitment(fits, train, seal["commit_sha"]) == seal, "Unsealed training results.")
    matrices = {"first": train, "reserved": plan.read_matrix("reserved")}
    rows, report = assess(fits, matrices, seal)
    lines = encode(rows)
    if check:
        require(plan.TRIALS.read_bytes() == lines, "Trial replay differs.")
    else:
        with plan.TRIALS.open("xb") as f:
            f.write(lines)
    report.update(
        design_sha256=sha(plan.DESIGN), ledger_sha256=sha(plan.SEAL),
        trials_sha256=sha(plan.TRIALS), speech_sha256=sha(plan.speech.OUTPUT),
    )
    if check:
        require(plan.SUMMARY.read_bytes() == render(report).encode("utf-8"), "Score replay differs.")
    else:
        write_new(plan.SUMMARY, report)
    print("Position trials", report["total_scored"], "/", len(rows), sha(plan.TRIALS))
    print("Position report SHA-256", sha(plan.SUMMARY))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--write", action="store_true")
    operation.add_argument("--check", action="store_true")
    args = parser.parse_args()
    run(check=args.check)


if __name__ == "__main__":
    main()
