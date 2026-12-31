"""Train bounded native symbolic regressors on numeric acoustic aggregates."""

import argparse
import csv
from hashlib import sha256
from importlib import import_module
import inspect
from io import StringIO
import json
import math
import os
from pathlib import Path
from statistics import fmean
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench_harness import native_fit, route_solvers
from bench_harness.metrics import EvaluationError, ast_complexity, evaluate, parse_expression

FEATURES = ("d", "t", "f")
ALIASES = ("x0", "x1", "x2")
METHODS = ("pysr", "operon", "aifeynman")
SEEDS = (301211, 301212, 301213)
DEFAULT_TIMEOUT = 45
BUDGETS = {
    "pysr": {"niterations": 8, "ncycles_per_iteration": 30, "population_size": 24},
    "operon": {"population_size": 48, "pool_size": 48, "generations": 20, "max_evaluations": 8000},
    "aifeynman": {"BF_try_time": 1, "polyfit_deg": 2, "NN_epochs": 4},
}


def digest(content):
    return sha256(content).hexdigest()


def read_columns(path, training):
    raw = path.read_bytes()
    names = FEATURES + (("y",) if training else ())
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != list(names):
        raise ValueError("Expected ordered CSV columns " + ",".join(names))
    values = {name: [] for name in names}
    for row in reader:
        if None in row or any(row[name] is None for name in names):
            raise ValueError("CSV row has the wrong number of fields.")
        d, t, f, *y = (float(row[name]) for name in names)
        if not all(map(math.isfinite, (d, t, f, *y))) or not (
            -3 <= d <= 3 and t >= 0 and 0 <= f <= 1 and all(0 <= v <= 1 for v in y)
        ):
            raise ValueError("Invalid acoustic aggregate values.")
        for name, val in zip(names, (d, t, f, *y), strict=True):
            values[name].append(val)
    if len(values["d"]) < (2 if training else 1) or len(values["d"]) > 100_000:
        raise ValueError("CSV row count is outside the supported range.")
    return dict(zip(ALIASES, (values[name] for name in FEATURES), strict=True)), values.get("y"), digest(raw)


def _with_integer_epochs(engine, runtime):
    # The verified upstream caller uses NN_epochs / 2 in its recursive pretrained arm.
    # Adapt the boundary at the trainer without changing the installed package on disk.
    caller = import_module("aifeynman.S_run_aifeynman")
    train = caller.NN_train
    signature = inspect.signature(train)

    def adapt(*args, **kwargs):
        bound = signature.bind(*args, **kwargs)
        epochs = bound.arguments.get("epochs")
        if type(epochs) is float and epochs.is_integer() and epochs >= 1:
            bound.arguments["epochs"] = int(epochs)
            runtime["integer_epoch_conversions"] += 1
        return train(*bound.args, **bound.kwargs)

    caller.NN_train = adapt
    runtime["integer_epoch_conversions"] = 0
    return engine, runtime


def native_worker():
    pinned_engine = native_fit._feynman_engine

    def configured_engine(seed):
        return _with_integer_epochs(*pinned_engine(seed))

    for method in METHODS:
        native_fit._METHODS[method][2].update(BUDGETS[method])
    native_fit._feynman_engine = configured_engine
    native_fit.main()


def fit(path, timeout, method=None, seed=None):
    columns, targets, checksum = read_columns(path, True)
    methods = METHODS if method is None else (method,)
    seeds = SEEDS if seed is None else (seed,)
    records = []
    if method is None:
        baselines = {
            "mean": {"status": "ok", "formula": repr(fmean(targets)), "elapsed_s": 0.0},
            "linear": route_solvers.run_fit("linear", columns, targets, seeds[0], timeout),
        }
        records.extend({"method": key, "seed": seeds[0], "fit": value}
                       for key, value in baselines.items())
    previous = route_solvers._NATIVE_WORKER
    route_solvers._NATIVE_WORKER = Path(__file__).resolve()
    try:
        for rseed in seeds:
            for mode in methods:
                experiment = route_solvers.run_fit(mode, columns, targets, rseed, timeout)
                records.append({"method": mode, "seed": rseed, "fit": experiment})
                print(mode, rseed, experiment["status"], f'{experiment["elapsed_s"]:.3f}s', flush=True)
    finally:
        route_solvers._NATIVE_WORKER = previous
    for record in records:
        outcome = record["fit"]
        if outcome["status"] == "ok":
            record["ast_nodes"] = ast_complexity(parse_expression(outcome["formula"], ALIASES))
    config = os.environ.get("EQUATIONRADAR_RUNTIMES")
    config_path = Path(config) if config else None
    return {"feature_names": list(FEATURES), "formula_aliases": list(ALIASES),
            "train_sha256": checksum, "train_rows": len(targets), "timeout_sec": timeout,
            "budget_overrides": BUDGETS, "records": records,
            "runtime_config_sha256": digest(config_path.read_bytes())
            if config_path and config_path.is_file() else None}


def predict(fits, path):
    if fits["feature_names"] != list(FEATURES) or fits["formula_aliases"] != list(ALIASES):
        raise ValueError("Ledger feature map differs.")
    columns, _, checksum = read_columns(path, False)
    rows = [dict(zip(ALIASES, row, strict=True)) for row in zip(*columns.values(), strict=True)]
    results = []
    for record in fits["records"]:
        outcome = record["fit"]
        pred = {"method": record["method"], "seed": record["seed"], "status": outcome["status"]}
        if outcome["status"] == "ok":
            expression = parse_expression(outcome["formula"], ALIASES)
            try:
                pred["values"] = [evaluate(expression, row) for row in rows]
            except EvaluationError:
                pred.update(status="invalid_prediction", reason="Non-finite or undefined prediction.")
        elif "reason" in outcome:
            pred["reason"] = outcome["reason"]
        results.append(pred)
    return {"rows": len(rows), "features_sha256": checksum, "records": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    train = commands.add_parser("train")
    train.add_argument("input", type=Path)
    train.add_argument("output", type=Path)
    train.add_argument("--method", choices=METHODS)
    train.add_argument("--seed", type=int, choices=SEEDS)
    train.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    apply = commands.add_parser("predict")
    apply.add_argument("fit_ledger", type=Path)
    apply.add_argument("input", type=Path)
    apply.add_argument("output", type=Path)
    args = parser.parse_args()

    if args.output.exists():
        raise FileExistsError(args.output)
    if args.action == "train":
        if not 0 < args.timeout <= 300:
            parser.error("Timeout must be positive and at most 300 seconds.")
        result = fit(args.input, args.timeout, args.method, args.seed)
    else:
        raw = args.fit_ledger.read_bytes()
        result = predict(json.loads(raw), args.input)
        result["fits_sha256"] = digest(raw)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] not in ("train", "predict"):
        native_worker()
    else:
        main()
