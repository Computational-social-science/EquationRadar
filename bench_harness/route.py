"""Route local symbolic-regression methods and score a sealed holdout once."""

from __future__ import annotations

import argparse
import csv
import json
import math
import platform
import sys
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import stdev

from .anonymize import make_trial
from .metrics import evaluate_rows, parse_expression, score_predictions
from .route_data import Group, Table, feature_vectors, groups_for, number, read_csv, split_groups
from .route_policy import choose, probe, structure, validate_rules
from .route_solvers import METHODS, run_fit


_SCHEMA = 1
_STATUSES = {"ok", "unavailable", "timeout", "failed", "unsupported"}
_LIMIT = "Mechanism probes screen a finite grid in the declared domain."
FitSolver = Callable[[str, dict[str, list[float]], list[float], int, float], dict]


def _json_object(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON object keys must be unique.")
    return result


def _invalid_constant(token: str) -> None:
    raise ValueError(f"Non-finite JSON constant {token!r}.")


def _read_json(path: Path) -> object:
    return json.loads(
        path.read_text(encoding="utf-8-sig"), object_pairs_hook=_json_object,
        parse_constant=_invalid_constant,
    )


def _write(directory: Path, name: str, content: dict) -> None:
    serialized = json.dumps(content, allow_nan=False, indent=2)
    with (directory / name).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(serialized + "\n")


def _log(directory: Path, record: dict) -> None:
    with (directory / "trials.jsonl").open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, allow_nan=False) + "\n")


def _mean(values: Iterable[float]) -> float:
    items = tuple(values)
    return math.fsum(x / len(items) for x in items)


def _squared_error(a: float, b: float) -> float:
    difference = a - b
    error = difference * difference
    if not math.isfinite(error):
        raise ValueError("Squared error is outside the finite floating-point range.")
    return error


def _row_indexes(groups: tuple[Group, ...]) -> tuple[int, ...]:
    return tuple(sorted(row for group in groups for row in group.rows))


def _targets(table: Table, target: str, groups: tuple[Group, ...]) -> dict[int, float]:
    index = table.columns((target,))[0]
    return {row: number(table.rows[row][index], target, row) for row in _row_indexes(groups)}


def _group_mean(targets: dict[int, float], groups: tuple[Group, ...]) -> float:
    return _mean(_mean(targets[row] for row in group.rows) for group in groups)


def _group_mse(
    targets: dict[int, float], predictions: dict[int, float | None], groups: tuple[Group, ...],
) -> dict[int, float]:
    if any(predictions[row] is None for group in groups for row in group.rows):
        raise ValueError("Formula has undefined or out-of-domain predictions on this split.")
    return {
        group.id: _mean(_squared_error(targets[row], predictions[row]) for row in group.rows)
        for group in groups
    }


def _loss(group_mse: dict[int, float], variance: float) -> tuple[float, float]:
    values = [group_mse[key] / variance for key in sorted(group_mse)]
    if not all(map(math.isfinite, values)):
        raise ValueError("Normalized validation group error is non-finite.")
    loss, se = _mean(values), stdev(values) / math.sqrt(len(values))
    if not math.isfinite(loss) or not math.isfinite(se):
        raise ValueError("Validation loss or standard error is non-finite.")
    return loss, se


def _in_domain(row: dict[str, float], rules: dict) -> bool:
    return all(lo <= row[alias] <= hi for alias, (lo, hi) in rules.get("domain", {}).items())


def _predictions(
    formula: str, aliases: list[str], vectors: Iterable[tuple[float, ...]], rules: dict,
) -> tuple[float | None, ...]:
    expression = parse_expression(formula, aliases)
    rows = [dict(zip(aliases, vector)) for vector in vectors]
    values = evaluate_rows(expression, rows)
    return tuple(value if _in_domain(row, rules) else None for row, value in zip(rows, values))


@dataclass(frozen=True)
class Development:
    features: tuple[str, ...]
    aliases: list[str]
    vectors: dict[int, tuple[float, ...]]
    targets: dict[int, float]
    rules: dict
    variance: float

    def train(self, rows: tuple[int, ...]) -> tuple[dict[str, list[float]], list[float]]:
        masked = make_trial("C", {
            feature: [self.vectors[row][i] for row in rows]
            for i, feature in enumerate(self.features)
        })
        return {name: list(values) for name, values in masked.columns}, [self.targets[row] for row in rows]

    def predict(self, formula: str, rows: tuple[int, ...]) -> dict[int, float | None]:
        result = _predictions(formula, self.aliases, (self.vectors[row] for row in rows), self.rules)
        return dict(zip(rows, result))


def _solver_attempt(
    solver: FitSolver, method: str, features: dict[str, list[float]], targets: list[float],
    seed: int, timeout: float,
) -> dict:
    try:
        response = solver(method, features, targets, seed, timeout)
        if not isinstance(response, dict) or response.get("status") not in _STATUSES:
            raise ValueError("Solver returned an invalid status.")
        json.dumps(response, allow_nan=False)
        return response
    except TimeoutError as exc:
        return {"status": "timeout", "reason": str(exc) or "TimeoutError"}
    except Exception as exc:
        return {"status": "failed", "reason": f"{type(exc).__name__}: {exc}"}


def _attempt(
    directory: Path, development: Development, solver: FitSolver, method: str, seed: int,
    timeout: float, training: tuple[Group, ...], validation: tuple[Group, ...], fold: int | None,
) -> dict:
    start = time.perf_counter()
    train_rows, validation_rows = _row_indexes(training), _row_indexes(validation)
    features, targets = development.train(train_rows)
    response = _solver_attempt(solver, method, features, targets, seed, timeout)
    formula = response.get("formula")
    record = {
        "stage": "validation" if fold is not None else "refit",
        "method": method, "fold": fold, "seed": seed, "timeout_s": timeout,
        "train_rows": len(train_rows), "train_groups": len(training),
        "validation_rows": len(validation_rows), "validation_groups": len(validation),
        "status": response["status"], "formula": formula,
        "reason": response.get("reason"), "solver": response,
        "validation_group_mse": {}, "mechanism": {"status": "unassessed", "tests": []},
    }
    if record["status"] == "ok":
        record["mechanism"] = probe(formula, development.aliases, development.rules)
        try:
            predictions = development.predict(formula, validation_rows or train_rows)
            if validation:
                group_mse = _group_mse(development.targets, predictions, validation)
                if not all(math.isfinite(mse / development.variance) for mse in group_mse.values()):
                    raise ValueError("Normalized validation group error is non-finite.")
                record["validation_group_mse"] = group_mse
            elif None in predictions.values() or record["mechanism"]["status"] == "failed":
                raise ValueError("Refit failed the mechanism or finite development prediction check.")
        except ValueError as exc:
            record.update(status="failed", reason=str(exc))
    record["elapsed_s"] = time.perf_counter() - start
    _log(directory, record)
    return record


def _method_summary(method: str, trials: list[dict], development: Development) -> dict:
    mechanisms = {trial["mechanism"]["status"] for trial in trials}
    mechanism = "unassessed"
    if "failed" in mechanisms:
        mechanism = "failed"
    elif mechanisms == {"passed"}:
        mechanism = "passed"
    successful = [trial for trial in trials if trial["status"] == "ok"]
    summary = {
        "method": method, "status": "incomplete", "mechanism": mechanism,
        "folds_completed": len(successful), "folds_expected": len(trials),
    }
    if len(successful) != len(trials):
        return summary
    group_mse = {key: mse for trial in trials for key, mse in trial["validation_group_mse"].items()}
    try:
        loss, se = _loss(group_mse, development.variance)
    except (ValueError, OverflowError) as exc:
        return {**summary, "reason": str(exc)}
    formulas = [trial["formula"] for trial in trials]
    return {
        **summary, "status": "complete", "loss": loss, "se": se,
        **structure(formulas, development.aliases),
    }


def _baseline(
    development: Development, splits: list[tuple[tuple[Group, ...], tuple[Group, ...]]],
) -> tuple[float, float, list[dict]]:
    group_mse = {}
    records = []
    for fold, (training, validation) in enumerate(splits):
        average = _group_mean(development.targets, training)
        scores = _group_mse(
            development.targets, dict.fromkeys(_row_indexes(validation), average), validation,
        )
        group_mse.update(scores)
        records.append({"fold": fold, "prediction": average, "validation_group_mse": scores})
    loss, se = _loss(group_mse, development.variance)
    return loss, se, records


def _score_dict(targets: Iterable[float], predictions: Iterable[float | None]) -> dict:
    scores = asdict(score_predictions(targets, predictions))
    for key in ("pointwise_acc", "all_points_acc"):
        scores[key] = {str(tolerance): value for tolerance, value in scores[key].items()}
    return scores


def _holdout(
    table: Table, target: str, vectors: tuple[tuple[float, ...], ...], groups: tuple[Group, ...],
    aliases: list[str], formula: str, rules: dict, average: float,
) -> dict:
    targets = _targets(table, target, groups)
    values = _predictions(formula, aliases, (vectors[row] for row in targets), rules)
    baseline = dict.fromkeys(targets, average)
    result = {
        "rows": len(targets), "groups": len(groups),
        "scores": _score_dict(targets.values(), values),
        "baseline_scores": _score_dict(targets.values(), baseline.values()),
        "baseline_prediction": average,
        "group_balanced_rmse": None, "baseline_group_balanced_rmse": None,
        "beats_baseline": None,
    }
    try:
        result["baseline_group_balanced_rmse"] = math.sqrt(_mean(_group_mse(targets, baseline, groups).values()))
        predictions = dict(zip(targets, values))
        result["group_balanced_rmse"] = math.sqrt(_mean(_group_mse(targets, predictions, groups).values()))
        result["beats_baseline"] = result["group_balanced_rmse"] < result["baseline_group_balanced_rmse"]
    except (ValueError, OverflowError) as exc:
        result["reason"] = str(exc)
    return result


def _distinct(names: tuple[str, ...]) -> None:
    if any(not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
        raise ValueError("Target, features and group must be distinct, nonempty column names.")


def _validate_options(
    features: tuple[str, ...], holdout_high: str | None, methods: tuple[str, ...],
    folds: int, seed: int, timeout: float,
) -> None:
    if not features or (holdout_high is not None and holdout_high not in features):
        raise ValueError("Choose explicit feature columns and an optional high-holdout axis among them.")
    if not methods or len(set(methods)) != len(methods) or set(methods) - set(METHODS):
        raise ValueError("Select distinct registered method IDs.")
    if type(folds) is not int or folds < 2 or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Use at least two folds and a positive finite solver timeout.")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Seed must be an unsigned 32-bit integer.")


def _freeze_and_score(
    directory: Path, result: dict, model: dict, score_holdout: Callable[[str], dict],
) -> None:
    _write(directory, "model.json", model)
    result.update(status="holdout_failed", formula=model["formula"], reason=None)
    try:
        evidence = score_holdout(model["formula"])
    except (ValueError, OverflowError) as exc:
        result["reason"] = str(exc)
        return
    result["holdout"] = evidence
    result["reason"] = evidence.get("reason")
    if result["reason"] is None:
        result["status"] = "scored"


def fit(
    data: Path | str, *, target: str, features: Iterable[str], out: Path | str,
    group: str | None = None, holdout_high: str | None = None, rules: dict | None = None,
    methods: Iterable[str] = METHODS, folds: int = 3, seed: int = 20261230,
    timeout: float = 180, solver: FitSolver | None = None,
) -> dict:
    """Run a fresh portfolio and return its persisted result object."""
    features, methods = tuple(features), tuple(methods)
    _distinct((target, *features, *((group,) if group is not None else ())))
    _validate_options(features, holdout_high, methods, folds, seed, timeout)
    aliases = [f"x{i}" for i in range(len(features))]
    rules = {} if rules is None else rules
    validate_rules(rules, aliases)
    path, directory = Path(data), Path(out)
    if directory.exists():
        raise FileExistsError(f"Run output already exists: {directory}")
    table = read_csv(path)
    vectors = feature_vectors(table, features)
    groups = groups_for(table, vectors, group)
    axis = features.index(holdout_high) if holdout_high is not None else None
    split = split_groups(groups, vectors, axis, folds, seed)
    dev_groups = split.development
    training_splits = [(split.training(fold), validation) for fold, validation in enumerate(split.validation)]
    targets = _targets(table, target, dev_groups)
    dev_vectors = {row: vectors[row] for row in targets}
    average = _group_mean(targets, dev_groups)
    variance = _mean(
        _mean(_squared_error(targets[row], average) for row in group.rows) for group in dev_groups
    )
    if not math.isfinite(variance) or variance <= 0:
        raise ValueError("Development targets require positive finite group-balanced variance.")
    development = Development(features, aliases, dev_vectors, targets, rules, variance)
    baseline, baseline_se, baseline_folds = _baseline(development, training_splits)
    mapping = dict(zip(aliases, features))
    fold_seeds = [(seed + fold) % 2**32 for fold in range(folds)]
    refit_seed = (seed + folds) % 2**32
    directory.mkdir()
    _write(directory, "split.json", {
        "schema_version": _SCHEMA, "input": str(path.resolve()), "input_sha256": table.sha256,
        "row_index_origin": 0, "target": target, "feature_map": mapping, "group_column": group,
        "holdout": "highest_unique_values" if axis is not None else "seeded_group_shuffle",
        "holdout_high": holdout_high, "seed": seed, "fold_seeds": fold_seeds, "refit_seed": refit_seed,
        "timeout_s": timeout, "methods": methods, "rules": rules,
        "python": sys.version, "platform": platform.platform(),
        "groups": [asdict(item) for item in groups],
        "holdout_group_ids": [item.id for item in split.holdout],
        "validation_group_ids": [[item.id for item in fold] for fold in split.validation],
    })
    (directory / "trials.jsonl").open("x").close()
    solver = run_fit if solver is None else solver
    summaries = [
        _method_summary(method, [
            _attempt(directory, development, solver, method, fold_seeds[fold], timeout, training, validation, fold)
            for fold, (training, validation) in enumerate(training_splits)
        ], development)
        for method in methods
    ]
    decision = choose(summaries, baseline)
    _write(directory, "decision.json", {
        "schema_version": _SCHEMA, **decision, "rows": summaries, "baseline": baseline,
        "baseline_se": baseline_se, "baseline_folds": baseline_folds,
        "development_variance": variance, "rules": rules,
    })

    method = decision["method"]
    result = {
        "schema_version": _SCHEMA, "status": "abstain", "decision_status": decision["status"],
        "method": method, "formula": None, "feature_map": mapping, "holdout": None,
        "mechanism_limit": _LIMIT,
    }
    if method is not None:
        refit = _attempt(directory, development, solver, method, refit_seed, timeout, dev_groups, (), None)
        result.update(status="refit_failed", reason=refit["reason"], mechanism=refit["mechanism"])
        if refit["status"] == "ok":
            model = {
                "schema_version": _SCHEMA, "method": method, "formula": refit["formula"], "target": target,
                "feature_map": mapping, "rules": rules, "mechanism": refit["mechanism"], "refit_seed": refit_seed,
            }

            def score_holdout(formula: str) -> dict:
                return _holdout(table, target, vectors, split.holdout, aliases, formula, rules, average)

            _freeze_and_score(directory, result, model, score_holdout)
    _write(directory, "result.json", result)
    return result


def predict(data: Path | str, *, model: Path | str, out: Path | str) -> int:
    """Append a prediction column to an input CSV using a frozen model."""
    output = Path(out)
    if output.exists():
        raise FileExistsError(f"Prediction output already exists: {output}")
    document = _read_json(Path(model))
    if not isinstance(document, dict) or document.get("schema_version") != _SCHEMA:
        raise ValueError("Expected a supported model schema.")
    mapping = document.get("feature_map")
    if not isinstance(mapping, dict) or not mapping or set(mapping) != {f"x{i}" for i in range(len(mapping))}:
        raise ValueError("Expected a contiguous alias-to-feature map.")
    aliases = [f"x{i}" for i in range(len(mapping))]
    features = tuple(mapping[alias] for alias in aliases)
    _distinct(features)
    rules = document.get("rules")
    validate_rules(rules, aliases)
    table = read_csv(Path(data))
    if "prediction" in table.header:
        raise ValueError("Input already contains a prediction column.")
    values = _predictions(document.get("formula"), aliases, feature_vectors(table, features), rules)
    if None in values:
        first = values.index(None) + 1
        raise ValueError(f"Undefined or out-of-domain prediction at data record {first}.")
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow((*table.header, "prediction"))
        writer.writerows((*row, value) for row, value in zip(table.rows, values))
    return len(values)


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit_parser = commands.add_parser("fit", help="Run and record a fresh routing portfolio.")
    fit_parser.add_argument("data", type=Path)
    fit_parser.add_argument("--target", required=True)
    fit_parser.add_argument("--features", required=True)
    fit_parser.add_argument("--group")
    fit_parser.add_argument("--holdout-high")
    fit_parser.add_argument("--rules", type=Path)
    fit_parser.add_argument("--methods", default=",".join(METHODS))
    fit_parser.add_argument("--folds", type=int, default=3)
    fit_parser.add_argument("--seed", type=int, default=20261230)
    fit_parser.add_argument("--timeout", type=float, default=180)
    fit_parser.add_argument("--out", type=Path, required=True)
    pred_parser = commands.add_parser("predict", help="Apply a frozen equation to a new CSV.")
    pred_parser.add_argument("data", type=Path)
    pred_parser.add_argument("--model", type=Path, required=True)
    pred_parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "predict":
            count = predict(args.data, model=args.model, out=args.out)
            print(json.dumps({"predictions": count, "out": str(args.out)}))
            return 0
        rules = {} if args.rules is None else _read_json(args.rules)
        if not isinstance(rules, dict):
            raise ValueError("Rules must be a JSON object.")
        result = fit(
            args.data, target=args.target, features=args.features.split(","), out=args.out,
            group=args.group, holdout_high=args.holdout_high, rules=rules, methods=args.methods.split(","),
            folds=args.folds, seed=args.seed, timeout=args.timeout,
        )
        from .route_profiles import write_report

        try:
            write_report(args.out)
        except (OSError, ValueError, TypeError, KeyError, ArithmeticError) as exc:
            parser.exit(2, f"{parser.prog}: fit evidence saved to {args.out}; report generation failed: {exc}\n")
        print(json.dumps(result, allow_nan=False))
        return 0 if result["status"] in {"scored", "abstain"} else 1
    except (ValueError, ArithmeticError, OSError, csv.Error) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    return 2


if __name__ == "__main__":
    sys.exit(_main())
