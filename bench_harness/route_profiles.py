"""Build compact validation profiles from an existing router dossier."""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import median

from .route import _LIMIT, _SCHEMA, _STATUSES, _invalid_constant, _json_object, _loss, _read_json
from .route_policy import _finite, choose, probe, structure, validate_rules


_FAMILIES = {
    "Polynomial & sparse": {"linear": "Linear", "quadratic": "Quadratic", "sparse": "Sparse library"},
    "Transformed response": {"power": "Power law", "exponential": "Exponential", "reciprocal": "Reciprocal"},
    "Symbolic search": {"pysr": "PySR", "operon": "Operon", "aifeynman": "AI Feynman 2.0"},
}
_METHODS = {method: (label, family) for family, labels in _FAMILIES.items() for method, label in labels.items()}
_KINDS = ("Observed", "Planted", "Local")
_SITE = Path(__file__).resolve().parents[1] / "site"


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _list(value: object, label: str) -> list:
    _check(isinstance(value, list), f"Expected a list for {label}.")
    return value


def _object(value: object, label: str) -> dict:
    _check(isinstance(value, dict), f"Expected an object for {label}.")
    return value


def _document(path: Path) -> dict:
    document = _object(_read_json(path), path.name)
    _check(type(document.get("schema_version")) is int and document["schema_version"] == _SCHEMA,
           f"Unsupported schema in {path.name}.")
    return document


def _number(value: object, label: str) -> float:
    result = _finite(value, label)
    _check(result >= 0, f"{label} must be nonnegative.")
    return result


def _optional_number(value: object, label: str) -> float | None:
    return None if value is None else _number(value, label)


def _ids(value: object, label: str) -> set[int]:
    sequence = _list(value, label)
    _check(bool(sequence) and all(type(key) is int and key >= 0 for key in sequence),
           f"{label} must contain nonnegative integer IDs.")
    _check(len(set(sequence)) == len(sequence), f"Duplicate ID in {label}.")
    return set(sequence)


def _index(records: object, key: str, expected: set, label: str) -> dict:
    indexed = {}
    for raw in _list(records, label):
        record = _object(raw, label)
        value = record.get(key)
        _check(type(value) in (int, str) and value in expected and value not in indexed,
               f"Unexpected or duplicate {key} in {label}.")
        indexed[value] = record
    _check(indexed.keys() == expected, f"Missing {key} in {label}.")
    return indexed


@dataclass(frozen=True)
class Membership:
    rows: dict[int, int]
    development: set[int]
    holdout: set[int]
    folds: list[set[int]]

    def count(self, groups: set[int]) -> int:
        return sum(self.rows[group] for group in groups)


def _membership(split: dict) -> Membership:
    _check(type(split.get("row_index_origin")) is int and split["row_index_origin"] == 0,
           "Expected zero-based row membership.")
    groups = _list(split.get("groups"), "groups")
    indexed = _index(groups, "id", set(range(len(groups))), "groups")
    rows = {group: _ids(record.get("rows"), "group rows") for group, record in indexed.items()}
    used_rows = set().union(*rows.values())
    _check(len(used_rows) == sum(map(len, rows.values())) and used_rows == set(range(len(used_rows))),
           "Group row membership overlaps or is not contiguous.")
    holdout = _ids(split.get("holdout_group_ids"), "holdout groups")
    folds = [_ids(fold, "validation fold") for fold in _list(split.get("validation_group_ids"), "folds")]
    dev = set().union(*folds)
    _check(len(folds) >= 2 and len(dev) == sum(map(len, folds)) and dev.isdisjoint(holdout)
           and dev | holdout == indexed.keys() and all(len(dev - fold) >= 2 for fold in folds),
           "Validation and holdout groups must partition all groups without overlap.")
    return Membership({group: len(members) for group, members in rows.items()}, dev, holdout, folds)


def _group_mses(raw: object, groups: set[int], label: str) -> dict[int, float]:
    values = _object(raw, label)
    _check(values.keys() == {str(group) for group in groups}, f"Group losses do not match {label}.")
    return {int(group): _number(mse, label) for group, mse in values.items()}


def _same_metrics(document: dict, expected: dict, label: str) -> None:
    for key, value in expected.items():
        actual = document.get(key)
        if type(value) in (float, int):
            _check(_finite(actual, key) == value, f"{label} disagrees with dossier evidence for {key}.")
        else:
            _check(key in document and actual == value, f"{label} disagrees with dossier evidence for {key}.")


def _baseline(decision: dict, groups: Membership, variance: float) -> tuple[dict[int, float], float]:
    records = _index(decision.get("baseline_folds"), "fold", set(range(len(groups.folds))), "baseline folds")
    mses = {}
    for fold, members in enumerate(groups.folds):
        record = records[fold]
        _finite(record.get("prediction"), "Baseline prediction")
        mses.update(_group_mses(record.get("validation_group_mse"), members, f"baseline fold {fold}"))
    baseline, se = _loss(mses, variance)
    _same_metrics(decision, {"baseline": baseline, "baseline_se": se}, "Baseline summary")
    return mses, baseline


def _trials(path: Path, methods: set[str], groups: Membership, split: dict) -> tuple[dict, dict | None]:
    attempts = {}
    refit = None
    seeds = _list(split.get("fold_seeds"), "validation seeds")
    seed = split.get("seed")
    _check(type(seed) is int and 0 <= seed < 2**32, "Invalid split seed.")
    expected_seeds = [(seed + fold) % 2**32 for fold in range(len(groups.folds))]
    _check(seeds == expected_seeds and all(type(value) is int for value in seeds)
           and split.get("refit_seed") == (seed + len(seeds)) % 2**32
           and type(split.get("refit_seed")) is int, "Invalid validation or refit seed schedule.")
    timeout = _number(split.get("timeout_s"), "Solver timeout")
    _check(timeout > 0, "Solver timeout must be positive.")
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            row = _object(json.loads(line, object_pairs_hook=_json_object, parse_constant=_invalid_constant),
                          "trial")
            method, fold, stage = row.get("method"), row.get("fold"), row.get("stage")
            _check(isinstance(method, str) and method in methods
                   and row.get("status") in _STATUSES, "Unexpected trial method or status.")
            if stage == "validation":
                _check(type(fold) is int and 0 <= fold < len(seeds) and (method, fold) not in attempts,
                       "Unexpected or duplicate validation trial.")
                attempts[method, fold] = row
                validation, attempt_seed = groups.folds[fold], seeds[fold]
            else:
                _check(stage == "refit" and fold is None and refit is None, "Unexpected or duplicate refit.")
                refit = row
                validation, attempt_seed = set(), split["refit_seed"]
            train = groups.development - validation
            _same_metrics(row, {
                "seed": attempt_seed, "timeout_s": timeout,
                "train_rows": groups.count(train), "train_groups": len(train),
                "validation_rows": groups.count(validation), "validation_groups": len(validation),
            }, "Trial membership")
            _optional_number(row.get("elapsed_s"), "Attempt elapsed seconds")
    _check(len(attempts) == len(methods) * len(seeds), "Missing validation trial.")
    return attempts, refit


def _mechanism(trial: dict, aliases: list[str], rules: dict) -> str:
    recorded = _object(trial.get("mechanism"), "trial mechanism")
    solver = _object(trial.get("solver"), "solver outcome")
    status, solver_status, formula = trial["status"], solver.get("status"), trial.get("formula")
    _check(solver_status in _STATUSES and formula == solver.get("formula")
           and (status == solver_status or (solver_status == "ok" and status == "failed")),
           "Trial disagrees with its solver outcome.")
    expected = probe(formula, aliases, rules) if solver_status == "ok" else {"status": "unassessed", "tests": []}
    _check(recorded == expected, "Trial mechanism disagrees with the declared formula and rules.")
    return expected["status"]


def _auc(errors: list[float]) -> float:
    return math.fsum(max(0.0, 1.0 - error) for error in errors) / len(errors)


def _aggregate(
    method: str, trials: list[dict], groups: Membership, baseline: dict[int, float],
    variance: float, aliases: list[str], rules: dict,
) -> tuple[dict, dict]:
    mses = {}
    mechanisms = []
    formulas = []
    reasons = set()
    for row, validation in zip(trials, groups.folds, strict=True):
        mechanisms.append(_mechanism(row, aliases, rules))
        ok = row["status"] == "ok"
        mses.update(_group_mses(row.get("validation_group_mse"), validation if ok else set(), "validation trial"))
        if ok:
            formulas.append(row["formula"])
        else:
            reasons.add(row["status"])
    aggregate = "failed" if "failed" in mechanisms else "unassessed"
    if set(mechanisms) == {"passed"}:
        aggregate = "passed"
    summary = {
        "method": method, "status": "incomplete", "mechanism": aggregate,
        "folds_completed": len(formulas), "folds_expected": len(trials),
    }
    label, family = _METHODS[method]
    visual = {
        "id": method, "label": label, "family": family, "valid_folds": len(formulas),
        "loss": None, "se": None, "instability": None, "nodes": None, "seconds": None,
        "passes": None, "formulas": formulas, "errors": [], "axes": [None] * 6,
    }
    if len(formulas) == len(trials):
        try:
            loss, se = _loss(mses, variance)
        except (OverflowError, ValueError):
            reasons.add("invalid_validation_loss")
        else:
            complexity = structure(formulas, aliases)
            summary.update(status="complete", loss=loss, se=se, **complexity)
            elapsed = [row.get("elapsed_s") for row in trials]
            seconds = None if None in elapsed else median(elapsed)
            errors = sorted(math.sqrt(mse / variance) for mse in mses.values())
            passes = None if aggregate == "unassessed" else mechanisms.count("passed")
            time_left = None if seconds is None else max(
                0.0, 1.0 - math.log1p(seconds) / math.log1p(trials[0]["timeout_s"]),
            )
            visual.update(loss=loss, se=se, seconds=seconds, passes=passes, errors=errors, **complexity)
            visual["axes"] = [
                _auc(errors),
                sum(mse < baseline[group] for group, mse in mses.items()) / len(mses),
                None if passes is None else passes / len(trials),
                1.0 - complexity["instability"], max(0.0, 1.0 - math.log2(complexity["nodes"]) / 7),
                time_left,
            ]
    visual.update(status=summary["status"], mechanism=aggregate, reasons=sorted(reasons))
    return summary, visual


def _within_rows(fractions: dict, tolerance: str, rows: int) -> int | None:
    fraction = _optional_number(fractions.get(tolerance), f"Holdout pointwise accuracy at {tolerance}")
    if fraction is None:
        return None
    _check(fraction <= 1, f"Holdout pointwise accuracy at {tolerance} exceeds one.")
    count = round(fraction * rows)
    _check(count / rows == fraction, f"Holdout pointwise accuracy at {tolerance} disagrees with its row count.")
    return count


def _row_scores(record: dict, rows: int) -> dict:
    raw_scores = record.get("scores")
    scores = {} if raw_scores is None else _object(raw_scores, "holdout row scores")
    total = scores.get("total")
    _check(total is None or (type(total) is int and total == rows), "Holdout score total disagrees with its row count.")
    raw_fractions = scores.get("pointwise_acc")
    fractions = {} if raw_fractions is None else _object(raw_fractions, "holdout pointwise accuracy")
    within_10pct = _within_rows(fractions, "0.1", rows)
    within_1pct = _within_rows(fractions, "0.01", rows)
    _check(within_10pct is None or within_1pct is None or within_1pct <= within_10pct,
           "Holdout row counts disagree across tolerances.")
    return {
        "row_nmse": _optional_number(scores.get("nmse"), "Holdout row NMSE"),
        "within_10pct": within_10pct, "within_1pct": within_1pct,
    }


def _holdout(result: dict, groups: Membership, run_status: str) -> dict | None:
    raw = result.get("holdout")
    if raw is None:
        _check(run_status != "scored", "Scored run is missing holdout evidence.")
        return None
    record = _object(raw, "holdout scores")
    _check(run_status in ("scored", "holdout_failed"), "Unexpected holdout evidence.")
    rows, group_count = groups.count(groups.holdout), len(groups.holdout)
    _same_metrics(record, {"rows": rows, "groups": group_count}, "Holdout membership")
    rmse = _optional_number(record.get("group_balanced_rmse"), "Holdout RMSE")
    baseline = _optional_number(record.get("baseline_group_balanced_rmse"), "Holdout baseline RMSE")
    beaten = None if rmse is None or baseline is None else rmse < baseline
    _check(record.get("beats_baseline") is beaten and (run_status == "scored") == (beaten is not None),
           "Holdout status disagrees with its scores.")
    _check(record.get("reason") == result.get("reason"), "Holdout failure reasons disagree.")
    return {
        "rows": rows, "groups": group_count, "rmse": rmse, "baseline_rmse": baseline,
        "beats_baseline": beaten, **_row_scores(record, rows),
    }


def _final(
    run: Path, result: dict, expected: dict, refit: dict | None,
    groups: Membership, split: dict, feature_map: dict[str, str],
) -> dict:
    method = expected["method"]
    status = result.get("status")
    formula = None
    model_path = run / "model.json"
    _same_metrics(result, {
        "method": method, "decision_status": expected["status"], "feature_map": feature_map, "mechanism_limit": _LIMIT,
    }, "Run result")
    if method is None:
        _check(status == "abstain" and refit is None, "Abstention cannot include a refit.")
    else:
        _check(refit is not None and refit["method"] == method, "Selected method is missing its matching refit.")
        _group_mses(refit.get("validation_group_mse"), set(), "refit")
        mechanism = _mechanism(refit, list(feature_map), split["rules"])
        _check(result.get("mechanism") == refit["mechanism"], "Result mechanism disagrees with refit.")
        if refit["status"] == "ok":
            _check(status in ("scored", "holdout_failed") and mechanism == (
                "passed" if expected["status"] == "constrained" else "unassessed"
            ), "Run status or mechanism disagrees with successful refit.")
            formula = refit["formula"]
            model = _document(model_path)
            _same_metrics(model, {
                "method": method, "formula": formula, "target": split["target"], "feature_map": feature_map,
                "rules": split["rules"], "mechanism": refit["mechanism"], "refit_seed": split["refit_seed"],
            }, "Frozen model")
        else:
            _check(status == "refit_failed" and result.get("reason") == refit.get("reason"),
                   "Run result disagrees with failed refit.")
    _check(model_path.exists() == (formula is not None), "Frozen model presence disagrees with the refit.")
    _same_metrics(result, {"formula": formula}, "Run result")
    return {"run_status": status, "formula": formula, "holdout": _holdout(result, groups, status)}


def profile(run: Path, *, name: str, title: str, kind: str, caption: str) -> dict:
    """Read one completed dossier without opening its source data or running a method."""
    _check(kind in _KINDS and bool(name.strip()) and bool(title.strip()), "Invalid profile identity or kind.")
    split, decision, result = (_document(run / filename) for filename in ("split.json", "decision.json", "result.json"))
    groups = _membership(split)
    feature_map = _object(split.get("feature_map"), "feature map")
    aliases = list(feature_map)
    features = list(feature_map.values())
    _check(bool(aliases) and all(isinstance(feature, str) and feature.strip() for feature in features)
           and len(set(features)) == len(features), "Invalid feature map.")
    rules = _object(split.get("rules"), "split rules")
    validate_rules(rules, aliases)
    _same_metrics(decision, {"rules": rules}, "Decision")
    methods = _list(split.get("methods"), "split methods")
    _check(bool(methods) and all(isinstance(method, str) and method in _METHODS for method in methods)
           and len(set(methods)) == len(methods), "Expected distinct registered methods.")
    summaries = _index(decision.get("rows"), "method", set(methods), "decision rows")
    variance = _number(decision.get("development_variance"), "Development variance")
    _check(variance > 0, "Development variance must be positive.")
    mses, baseline = _baseline(decision, groups, variance)
    attempts, refit = _trials(run / "trials.jsonl", set(methods), groups, split)
    rebuilt = []
    display = []
    for method in _METHODS:
        if method in summaries:
            trials = [attempts[method, fold] for fold in range(len(groups.folds))]
            summary, visual = _aggregate(method, trials, groups, mses, variance, aliases, rules)
            _same_metrics(summaries[method], summary, f"{method} summary")
            rebuilt.append(summary)
            display.append(visual)
    expected = choose(rebuilt, baseline)
    _same_metrics(decision, expected, "Decision")
    for visual in display:
        visual["reasons"] = expected["reasons"][visual["id"]] + visual["reasons"]
    final = _final(run, result, expected, refit, groups, split, feature_map)
    return {
        "id": name, "title": title, "kind": kind, "caption": caption, "feature_map": feature_map,
        "development_groups": len(groups.development), "holdout_groups": len(groups.holdout),
        "observations": sum(groups.rows.values()), "folds": len(groups.folds), "baseline": baseline,
        "limit": expected["limit"], "decision": expected["status"], "method": expected["method"],
        "best_predictor": expected["best_predictor"], "methods": display, **final,
    }


def _script_data(data: dict) -> str:
    """Keep all dossier and label text inside the inert JSON script element."""
    serialized = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return serialized.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")


def _report(data: dict) -> str:
    fragment, style, script = (
        (_SITE / f"profiles.{suffix}").read_text(encoding="utf-8") for suffix in ("html", "css", "js")
    )
    return (
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        "script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; "
        'base-uri \'none\'; form-action \'none\'">\n'
        '<title>EquationRadar method profiles</title>\n'
        '<style>body { width: 92%; max-width: 1320px; margin-inline: auto; '
        'font-family: Arial, Helvetica, sans-serif; }</style>\n'
        f"<style>{style}</style></head><body>\n{fragment}\n"
        f'<script type="application/json" id="profile-data">{_script_data(data)}</script>\n'
        f"<script>{script}</script>\n</body></html>\n"
    )


def write_report(
    run: Path, *, name: str = "local", title: str = "Local router run", kind: str = "Local", caption: str = "",
) -> Path:
    """Build a self-contained report from saved evidence and create it exclusively."""
    dataset = profile(run, name=name, title=title, kind=kind, caption=caption)
    report = _report({"datasets": [dataset]})
    output = run / "report.html"
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(report)
    return output


def main(argv: list[str] | None = None) -> int:
    """Write a self-contained report beside its source dossier."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Existing completed router dossier")
    parser.add_argument("--name", default="local", help="Profile ID")
    parser.add_argument("--title", default="Local router run")
    parser.add_argument("--kind", choices=_KINDS, default="Local")
    parser.add_argument("--caption", default="")
    args = parser.parse_args(argv)
    try:
        output = write_report(args.run, name=args.name, title=args.title, kind=args.kind, caption=args.caption)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        print(f"route_profiles: {exc}", file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
