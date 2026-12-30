"""Replay R1 membership and scores offline from the CSV and saved formulas.

Only the bounded expression parser/evaluator is shared with the router.
Mechanism probe outcomes and structure scores are taken from the dossier.
The replay checks the resulting decisions, not the original solver work.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

# Permit direct invocation from any working directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench_harness.metrics import evaluate_rows, parse_expression  # noqa: E402


REL_TOL = 1e-9
ABS_TOL = 1e-12
FIT_FAILURES = {"failed", "timeout", "unsupported", "unavailable"}
MECHANISMS = {"failed", "passed", "unassessed"}


def require(condition: bool, label: str) -> None:
    if not condition:
        raise ValueError(label)


def check(actual, expected, label: str) -> None:
    """Compare records strictly, with tolerance only for finite real metrics."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        require(actual.keys() == expected.keys(), f"{label}: keys differ")
        for key, value in expected.items():
            check(actual[key], value, f"{label}.{key}")
    elif isinstance(expected, list) and isinstance(actual, list):
        require(len(actual) == len(expected), f"{label}: lengths differ")
        for index, (a, e) in enumerate(zip(actual, expected)):
            check(a, e, f"{label}[{index}]")
    elif type(expected) is float:
        require(
            type(actual) in (int, float) and math.isfinite(actual) and math.isfinite(expected)
            and math.isclose(actual, expected, rel_tol=REL_TOL, abs_tol=ABS_TOL),
            f"{label}: expected {expected!r}, found {actual!r}",
        )
    else:
        require(type(actual) is type(expected) and actual == expected, f"{label}: value differs")


def fields(record: dict, expected: dict, label: str) -> None:
    check({key: record[key] for key in expected}, expected, label)


def json_object(pairs: list[tuple]) -> dict:
    result = dict(pairs)
    require(len(result) == len(pairs), "JSON object has duplicate keys")
    return result


def reject_constant(token: str) -> None:
    raise ValueError(f"Non-finite JSON token {token}")


def parse_record(text: str) -> dict:
    result = json.loads(text, object_pairs_hook=json_object, parse_constant=reject_constant)
    require(isinstance(result, dict), "Expected a JSON object")
    return result


def load(directory: Path, name: str) -> dict:
    record = parse_record((directory / name).read_text(encoding="utf-8"))
    check(record["schema_version"], 1, name + " schema_version")
    return record


def finite(value) -> float:
    result = float(value)
    require(math.isfinite(result), "Expected finite arithmetic")
    return result


def intake(data: Path, split: dict) -> tuple:
    raw = data.read_bytes()
    check(split["input_sha256"], hashlib.sha256(raw).hexdigest(), "input SHA-256")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    require(header and len(header) == len(set(header)) and all(h.strip() for h in header), "Invalid CSV header")
    rows = list(reader)
    require(rows and all(len(row) == len(header) for row in rows), "Invalid CSV records")

    mapping = split["feature_map"]
    aliases = [f"x{i}" for i in range(len(mapping))]
    require(aliases and mapping.keys() == set(aliases), "Invalid feature aliases")
    features = [mapping[alias] for alias in aliases]
    explicit = split["group_column"]
    columns = [split["target"], *features, *([] if explicit is None else [explicit])]
    require(len(set(columns)) == len(columns) and set(columns) <= set(header), "Invalid CSV column mapping")
    positions = [header.index(feature) for feature in features]
    target_column = header.index(split["target"])
    vectors = [tuple(finite(row[position]) for position in positions) for row in rows]
    keys = vectors if explicit is None else [row[header.index(explicit)] for row in rows]
    groups = defaultdict(list)
    vector_keys = {}
    for index, (key, vector) in enumerate(zip(keys, vectors)):
        require(not isinstance(key, str) or bool(key.strip()), "Empty explicit group label")
        require(vector_keys.setdefault(vector, key) == key, "Repeated feature vector crosses explicit groups")
        groups[key].append(index)
    ordered = sorted(groups)
    membership = [groups[key] for key in ordered]
    expected = [
        {"id": index, "key": list(key) if isinstance(key, tuple) else key, "rows": membership[index]}
        for index, key in enumerate(ordered)
    ]
    fields(split, {"groups": expected, "row_index_origin": 0}, "group membership")
    return aliases, vectors, membership, [row[target_column] for row in rows]


def partition(split: dict, membership: list[list[int]], vectors: list[tuple]) -> tuple:
    seed, high = split["seed"], split["holdout_high"]
    require(type(seed) is int and 0 <= seed < 2**32, "Invalid split seed")
    count = len(split["validation_group_ids"])
    require(count >= 2, "Expected multiple validation folds")
    ids = list(range(len(membership)))
    if high is None:
        check(split["holdout"], "seeded_group_shuffle", "holdout type")
        shuffled = ids.copy()
        random.Random(seed).shuffle(shuffled)
        holdout = sorted(shuffled[: (len(ids) + 4) // 5])
    else:
        check(split["holdout"], "highest_unique_values", "holdout type")
        features = [split["feature_map"][f"x{i}"] for i in range(len(split["feature_map"]))]
        axis = features.index(high)
        levels_by_group = [{vectors[row][axis] for row in members} for members in membership]
        require(all(len(levels) == 1 for levels in levels_by_group), "High holdout axis varies within a group")
        levels = sorted(set().union(*levels_by_group))
        upper = set(levels[len(levels) - (len(levels) + 4) // 5 :])
        holdout = [group for group in ids if levels_by_group[group] & upper]
    development = sorted(set(ids) - set(holdout))
    shuffled = development.copy()
    random.Random(seed).shuffle(shuffled)
    validation = [shuffled[offset::count] for offset in range(count)]
    require(all(fold and len(development) - len(fold) >= 2 for fold in validation), "Insufficient groups per fold")
    fields(split, {
        "holdout_group_ids": holdout, "validation_group_ids": validation,
        "fold_seeds": [(seed + fold) % 2**32 for fold in range(count)],
        "refit_seed": (seed + count) % 2**32,
    }, "split membership")
    return holdout, development, validation


class Replay:
    """Replay equal-group losses using independently reconstituted row sets."""

    def __init__(self, data: Path, split: dict):
        self.aliases, self.vectors, self.groups, self.raw_targets = intake(data, split)
        self.holdout, self.development, self.validation = partition(split, self.groups, self.vectors)
        self.rules = split["rules"]
        self.training = [sorted(set(self.development) - set(fold)) for fold in self.validation]
        self.targets = {row: finite(self.raw_targets[row]) for row in self.rows(self.development)}
        self.group_means = {group: mean(self.targets[row] for row in self.groups[group]) for group in self.development}
        self.development_mean = self.baseline(self.development)
        self.variance = mean(self.errors(self.development, self.targets, self.development_mean).values())
        require(math.isfinite(self.variance) and self.variance > 0, "Undefined development variance")

    def rows(self, groups: list[int]) -> list[int]:
        return sorted(row for group in groups for row in self.groups[group])

    def baseline(self, groups: list[int]) -> float:
        return mean(self.group_means[group] for group in groups)

    def predict(self, formula: str, groups: list[int]) -> dict:
        expression = parse_expression(formula, self.aliases)
        indices = self.rows(groups)
        inputs = [dict(zip(self.aliases, self.vectors[row])) for row in indices]
        domain = self.rules.get("domain", {})
        return {
            row: value if all(bounds[0] <= inputs[i][alias] <= bounds[1] for alias, bounds in domain.items()) else None
            for i, (row, value) in enumerate(zip(indices, evaluate_rows(expression, inputs)))
        }

    def errors(self, groups: list[int], targets: dict, predictions: dict | float) -> dict[str, float]:
        def squared(row: int) -> float:
            value = predictions[row] if isinstance(predictions, dict) else predictions
            require(value is not None, "Undefined group prediction")
            difference = targets[row] - value
            return finite(difference * difference)

        return {str(group): mean(squared(row) for row in self.groups[group]) for group in groups}

    def moments(self, errors: dict[str, float]) -> tuple[float, float]:
        normal = [finite(error / self.variance) for error in errors.values()]
        return finite(mean(normal)), finite(stdev(normal) / math.sqrt(len(normal)))

    def baselines(self, decision: dict) -> float:
        folds, pooled = [], {}
        for fold, (training, validation) in enumerate(zip(self.training, self.validation)):
            average = self.baseline(training)
            errors = self.errors(validation, self.targets, average)
            pooled.update(errors)
            folds.append({"fold": fold, "prediction": average, "validation_group_mse": errors})
        loss, se = self.moments(pooled)
        fields(decision, {
            "baseline_folds": folds, "baseline": loss, "baseline_se": se,
            "development_variance": self.variance, "rules": self.rules,
        }, "development baseline")
        return loss

    def attempt(self, trial: dict, split: dict, method: str, fold: int | None) -> dict:
        refit = fold is None
        training = self.development if refit else self.training[fold]
        validation = [] if refit else self.validation[fold]
        fields(trial, {
            "stage": "refit" if refit else "validation", "method": method, "fold": fold,
            "seed": split["refit_seed"] if refit else split["fold_seeds"][fold],
            "timeout_s": split["timeout_s"], "train_rows": len(self.rows(training)),
            "train_groups": len(training), "validation_rows": len(self.rows(validation)),
            "validation_groups": len(validation), "formula": trial["solver"].get("formula"),
        }, "attempt")
        mechanism = trial["mechanism"]["status"]
        require(mechanism in MECHANISMS, "Invalid attempt mechanism status")
        status, errors = trial["solver"]["status"], {}
        if status == "ok":
            try:
                predictions = self.predict(trial["formula"], training if refit else validation)
                require(None not in predictions.values(), "Undefined trial prediction")
                if refit:
                    require(mechanism != "failed", "Refit mechanism failed")
                else:
                    scores = self.errors(validation, self.targets, predictions)
                    require(all(math.isfinite(score / self.variance) for score in scores.values()), "Non-finite loss")
                    errors = scores
            except (ValueError, ArithmeticError):
                status = "failed"
        else:
            require(status in FIT_FAILURES, "Invalid solver status")
            check(mechanism, "unassessed", "failed solver mechanism")
        fields(trial, {"validation_group_mse": errors, "status": status}, f"{method} fold {fold}")
        return errors

    def holdout_score(self, result: dict, formula: str) -> None:
        try:
            targets = {row: finite(self.raw_targets[row]) for row in self.rows(self.holdout)}
            predictions = self.predict(formula, self.holdout)
        except (ValueError, ArithmeticError):
            fields(result, {"status": "holdout_failed", "holdout": None}, "unscorable holdout")
            return
        actual = result["holdout"]
        fields(actual, {
            "rows": len(targets), "groups": len(self.holdout), "baseline_prediction": self.development_mean,
        }, "holdout")
        fields(actual["scores"], {
            "total": len(targets), "predicted": sum(value is not None for value in predictions.values()),
        }, "holdout coverage")
        fields(actual["baseline_scores"], {"total": len(targets), "predicted": len(targets)}, "baseline coverage")
        baseline = predicted = beats = None
        try:
            baseline = math.sqrt(mean(self.errors(self.holdout, targets, self.development_mean).values()))
            predicted = math.sqrt(mean(self.errors(self.holdout, targets, predictions).values()))
            beats = predicted < baseline
        except (ValueError, ArithmeticError):
            pass
        fields(actual, {
            "group_balanced_rmse": predicted, "baseline_group_balanced_rmse": baseline, "beats_baseline": beats,
        }, "holdout group scores")
        check(result["status"], "scored" if beats is not None else "holdout_failed", "holdout status")


def candidate(replay: Replay, split: dict, row: dict, trials: list[dict]) -> dict:
    method, pooled = row["method"], {}
    for fold, trial in enumerate(trials):
        pooled.update(replay.attempt(trial, split, method, fold))
    completed = sum(trial["status"] == "ok" for trial in trials)
    mechanisms = {trial["mechanism"]["status"] for trial in trials}
    mechanism = "failed" if "failed" in mechanisms else (
        "passed" if mechanisms == {"passed"} else "unassessed"
    )
    summary = {"folds_completed": completed, "folds_expected": len(trials), "mechanism": mechanism}
    if completed != len(trials):
        fields(row, {**summary, "status": "incomplete"}, method)
        return {"method": method, "status": "incomplete"}
    loss, se = replay.moments(pooled)
    fields(row, {**summary, "status": "complete", "loss": loss, "se": se}, method)
    instability, nodes = row["instability"], row["nodes"]
    require(type(instability) in (int, float) and 0 <= instability <= 1, "Invalid recorded instability")
    require(type(nodes) in (int, float) and math.isfinite(nodes) and nodes >= 1, "Invalid recorded node count")
    return {"method": method, "loss": loss, "se": se, "mechanism": mechanism, "rank": (instability, nodes)}


def selection(candidates: list[dict], baseline: float) -> dict:
    complete = sorted(
        (item for item in candidates if "loss" in item), key=lambda item: (item["loss"], item["method"]),
    )
    reasons = {item["method"]: ["incomplete"] for item in candidates}
    answer = {"status": "abstain", "method": None, "best_predictor": None, "limit": None, "eligible": [], "reasons": reasons}
    if not complete:
        return answer
    anchor = complete[0]
    ceiling = anchor["loss"] + max(anchor["se"], 1e-12)
    constrained = any(item["mechanism"] != "unassessed" for item in complete)
    for item in complete:
        reasons[item["method"]] = [reason for failed, reason in (
            (item["loss"] > ceiling, "above_accuracy_limit"),
            (item["loss"] >= baseline, "does_not_beat_baseline"),
            (item["mechanism"] == "failed", "mechanism_failed"),
            (constrained and item["mechanism"] == "unassessed", "mechanism_unassessed"),
        ) if failed]
    eligible = sorted(
        (item for item in complete if not reasons[item["method"]]),
        key=lambda item: (*item["rank"], item["loss"], item["method"]),
    )
    answer.update(best_predictor=anchor["method"], limit=ceiling, eligible=[item["method"] for item in eligible])
    if eligible:
        answer.update(method=eligible[0]["method"], status="constrained" if constrained else "provisional")
    return answer


def verify_result(directory: Path, result: dict, replay: Replay, split: dict, chosen: dict, refits: list[dict]) -> None:
    method = chosen["method"]
    fields(result, {
        "method": method, "decision_status": chosen["status"], "feature_map": split["feature_map"],
    }, "result")
    require(len(refits) == int(method is not None), "Unexpected refit attempt count")
    if refits:
        refit = refits[0]
        replay.attempt(refit, split, method, None)
        check(result["mechanism"], refit["mechanism"], "refit mechanism agreement")
        if refit["status"] == "ok":
            model = load(directory, "model.json")
            fields(model, {
                "method": method, "formula": refit["formula"], "target": split["target"],
                "feature_map": split["feature_map"], "rules": split["rules"],
                "refit_seed": split["refit_seed"], "mechanism": refit["mechanism"],
            }, "frozen model")
            check(result["formula"], model["formula"], "result formula")
            replay.holdout_score(result, model["formula"])
            return
    require(not (directory / "model.json").exists(), "Unexpected frozen model")
    fields(result, {
        "status": "refit_failed" if refits else "abstain", "formula": None, "holdout": None,
    }, "result without successful refit")


def verify(data: Path, directory: Path) -> dict:
    split = load(directory, "split.json")
    decision = load(directory, "decision.json")
    result = load(directory, "result.json")
    replay = Replay(data, split)
    baseline = replay.baselines(decision)
    with (directory / "trials.jsonl").open(encoding="utf-8") as stream:
        trials = [parse_record(line) for line in stream]
    methods = split["methods"]
    require(methods and len(methods) == len(set(methods)), "Invalid recorded methods")
    rows = decision["rows"]
    check([row["method"] for row in rows], methods, "method summary membership")
    count = len(replay.validation)
    attempts = count * len(methods)
    require(len(trials) >= attempts, "Missing validation attempts")
    candidates = [
        candidate(replay, split, row, trials[i * count : (i + 1) * count])
        for i, row in enumerate(rows)
    ]
    chosen = selection(candidates, baseline)
    fields(decision, chosen, "decision")
    verify_result(directory, result, replay, split, chosen, trials[attempts:])
    return {
        "verification": "passed", "result_status": result["status"], "chosen_method": chosen["method"],
        "groups": len(replay.groups), "development_groups": len(replay.development),
        "holdout_groups": len(replay.holdout), "validation_attempts": attempts,
        "validation_group_mse_records": sum(len(trial["validation_group_mse"]) for trial in trials[:attempts]),
        "relative_tolerance": REL_TOL, "absolute_tolerance": ABS_TOL,
        "expression_primitives": "bench_harness.metrics", "mechanism_and_structure": "recorded",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args(argv)
    try:
        report = verify(args.data, args.run_dir)
    except (ValueError, TypeError, AttributeError, KeyError, ArithmeticError, RecursionError, OSError, csv.Error) as exc:
        parser.exit(1, f"Replay failed: {exc}\n")
    print(json.dumps(report, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
