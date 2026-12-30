"""Run an optional, pinned native symbolic regressor on one anonymous fold."""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Iterable
from contextlib import chdir
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from importlib import metadata
from importlib.util import find_spec
import json
import math
import os
from pathlib import Path
import random
import re
import statistics
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench_harness.metrics import (
    EvaluationError, ExpressionError, ast_complexity, evaluate, parse_expression,
)

PY_SR = {
    "niterations": 24, "ncycles_per_iteration": 80, "populations": 3,
    "population_size": 36, "maxsize": 15, "precision": 64,
    "parallelism": "serial", "deterministic": True,
    "binary_operators": ["+", "-", "*", "/"], "unary_operators": ["exp", "log", "sqrt"],
    "should_optimize_constants": True, "warm_start": False, "update": False,
    "progress": False, "verbosity": 0, "input_stream": "devnull",
    "temp_equation_file": True, "delete_tempfiles": True,
}
OPERON = {
    "allowed_symbols": "add,sub,mul,div,exp,log,sqrt,constant,variable",
    "objectives": ["r2", "length"], "population_size": 128, "pool_size": 128,
    "generations": 60, "max_evaluations": 60_000, "max_length": 15, "optimizer": "lm",
    "optimizer_iterations": 4, "n_threads": 1, "warm_start": False,
    "model_selection_criterion": "mean_squared_error",
}
FEYNMAN = {
    "BF_try_time": 5, "BF_ops_file_type": "14ops.txt", "polyfit_deg": 3,
    "NN_epochs": 30, "test_percentage": 0,
}
FEYNMAN_COMMIT = "a05bc4a5be23d6eb3e1d0b2f7eb1ab5b78a920ad"
FEYNMAN_SOURCE = {
    "S_NN_train.py": "0bb62c88c9c9f904f841fc8dd7f806dac58475b7fdf585e42b9f0face0b2a3f2",
    "S_run_aifeynman.py": "8c6b6f386c93315088b99aeb32f9b7fced6e6d25b0fb9c7b8599e49964406367",
}
FEYNMAN_CONSTANTS = {"pi": repr(math.pi), "E": repr(math.e)}
THREAD_KEYS = (
    "BLIS_NUM_THREADS", "JULIA_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
)
EXPORT_TOLERANCES = {"pysr": (1e-8, 1e-10), "operon": (5e-5, 2e-6)}


class NativeUnavailable(RuntimeError):
    """The prepared native runtime is absent or differs from the pins."""


class NativeFailure(RuntimeError):
    """The native engine did not produce an auditable result."""


@dataclass(frozen=True)
class Candidate:
    formula: str
    native_predictions: Callable[[], Iterable[float]] | None = None


@dataclass(frozen=True)
class RankedCandidate:
    formula: str
    mse: float
    complexity: int
    export_error: float | None


def _finite_column(values: object) -> list[float]:
    if not isinstance(values, list) or len(values) < 2:
        raise ValueError("Expected a training column with at least two rows.")
    numbers = []
    for value in values:
        if type(value) not in (int, float):
            raise ValueError("Training data must contain finite real numbers.")
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("Training data must contain finite real numbers.")
        numbers.append(number)
    return numbers


def _training(payload: dict) -> tuple[dict[str, list[float]], list[float], int]:
    if set(payload) != {"method", "features", "targets", "seed"}:
        raise ValueError("Expected method, features, targets and seed.")
    features = payload["features"]
    if not isinstance(features, dict) or not 1 <= len(features) <= 16:
        raise ValueError("Expected 1 to 16 anonymous feature columns.")
    names = tuple(f"x{i}" for i in range(len(features)))
    if set(features) != set(names):
        raise ValueError("Expected contiguous anonymous feature names beginning at x0.")
    columns = {name: _finite_column(features[name]) for name in names}
    targets = _finite_column(payload["targets"])
    if any(len(values) != len(targets) for values in columns.values()):
        raise ValueError("Training feature and target row counts must match.")
    seed = payload["seed"]
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Expected a 32-bit unsigned random seed.")
    return columns, targets, seed


def _require_versions(expected: dict[str, str]) -> dict[str, str]:
    actual = {name: metadata.version(name) for name in expected}
    if actual != expected:
        raise NativeUnavailable("Installed native distribution versions differ from the pins.")
    return actual


def _pysr(matrix, targets, names, seed):
    if (os.environ.get("JULIA_PKG_OFFLINE") != "true"
            or os.environ.get("PYTHON_JULIAPKG_OFFLINE") != "yes"):
        raise NativeUnavailable("PySR requires the prepared offline Julia environment.")
    runtime = _require_versions({"pysr": "1.5.9"})
    from pysr import PySRRegressor
    from pysr.julia_import import jl

    runtime.update(
        julia=str(jl.VERSION),
        symbolic_regression=str(jl.seval("string(pkgversion(SymbolicRegression))")),
        julia_threads=int(jl.seval("Threads.nthreads()")),
    )
    if (runtime["julia"], runtime["symbolic_regression"], runtime["julia_threads"]) != (
        "1.11.9", "1.11.3", 1,
    ):
        raise NativeUnavailable("Julia, SymbolicRegression.jl or its thread count differs from the pins.")
    model = PySRRegressor(random_state=seed, **PY_SR)
    model.fit(matrix, targets, variable_names=list(names))
    offers = [
        Candidate(str(row.equation), partial(model.predict, matrix, index=index))
        for index, row in enumerate(model.equations_.itertuples())
    ]
    return offers, runtime


def _operon(matrix, targets, names, seed):
    runtime = _require_versions({"pyoperon": "0.6.2"})
    import pyoperon
    from pyoperon.sklearn import SymbolicRegressor

    model = SymbolicRegressor(random_state=seed, **OPERON)
    model.fit(matrix, targets)
    labels = dict(zip(model.variables_, names, strict=True))
    offers = []
    for entry in model.pareto_front_:
        tree = entry["tree"]
        formula = pyoperon.InfixFormatter.Format(tree, labels, 17)
        offers.append(Candidate(formula, partial(model.evaluate_model, tree, matrix)))
    return offers, runtime


def _feynman_engine(seed):
    if sys.platform != "linux":
        raise NativeUnavailable("AI Feynman requires the prepared Linux CPU runtime.")
    runtime = _require_versions({
        "aifeynman": "2.0.7", "numpy": "1.23.5", "sympy": "1.13.1", "torch": "2.5.1+cpu",
    })
    spec = find_spec("aifeynman")
    if spec is None or spec.origin is None:
        raise NativeUnavailable("AI Feynman package source is missing.")
    directory = Path(spec.origin).parent
    hashes = {name: sha256((directory / name).read_bytes()).hexdigest() for name in FEYNMAN_SOURCE}
    extensions = sorted(path.name for path in directory.glob("*.so"))
    if hashes != FEYNMAN_SOURCE or len(extensions) != 7:
        raise NativeUnavailable("AI Feynman source hashes or native extensions differ from the pins.")

    import numpy as np
    import sympy
    import torch

    for name in ("numbers", "symbol"):
        historical = getattr(sympy.core, name)
        if not hasattr(sympy, name):
            setattr(sympy, name, historical)
        if getattr(sympy, name) is not historical:
            raise NativeUnavailable("The installed SymPy compatibility aliases differ from the pins.")

    import aifeynman

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(seed)
    np.random.seed(seed)
    random.seed(seed)
    runtime.update(
        commit=FEYNMAN_COMMIT, source_sha256=hashes, extensions=extensions,
        module_version=aifeynman.__version__, sympy_core_aliases=["numbers", "symbol"],
    )
    return aifeynman, runtime


def _feynman_frontier(path: Path) -> Iterable[Candidate]:
    if not path.is_file() or path.stat().st_size > 4 * 1024**2:
        raise NativeFailure("AI Feynman did not emit a bounded frontier file.")
    for line in path.read_text(encoding="utf-8").splitlines():
        columns = line.split(maxsplit=5)
        yield Candidate(columns[-1] if len(columns) == 6 else "")


def _feynman(matrix, targets, _names, seed):
    import numpy as np

    engine, runtime = _feynman_engine(seed)
    # The native wrapper's internal test file contains a copy of the training rows
    # when test_percentage is zero. Its reported scores are not used here.
    np.savetxt("fold.txt", np.column_stack((matrix, targets)))
    engine.run_aifeynman("./", "fold.txt", **FEYNMAN)
    return _feynman_frontier(Path("results/solution_fold.txt")), runtime


_METHODS = {
    "pysr": ("PySR / SymbolicRegression.jl", "1.5.9 / Julia 1.11.9 / SymbolicRegression 1.11.3", PY_SR, _pysr),
    "operon": ("Operon (pyoperon)", "0.6.2", OPERON, _operon),
    "aifeynman": ("AI Feynman 2.0 (SJ001)", "2.0.7", FEYNMAN, _feynman),
}


def _formula(method: str, raw: str) -> str:
    # The shared parser applies the same arithmetic vocabulary and limits as the scorer.
    text = raw.strip().replace("^", "**")
    if method == "aifeynman":
        text = re.sub(r"\b(?:pi|E)\b", lambda match: FEYNMAN_CONSTANTS[match.group()], text)
    return text


def _export_discrepancy(predict, values, tolerances):
    native = tuple(float(value) for value in predict())
    if len(native) != len(values) or not all(map(math.isfinite, native)):
        raise ValueError("Invalid native prediction vector.")
    rtol, atol = tolerances
    errors = tuple(abs(a - b) for a, b in zip(values, native, strict=True))
    error = max(errors)
    matches = all(delta <= atol + rtol * abs(value) for delta, value in zip(errors, native))
    return matches, error if math.isfinite(error) else None


def _candidate_score(method, offer, features, rows, targets):
    formula = _formula(method, offer.formula)
    try:
        expression = parse_expression(formula, tuple(features))
        values = tuple(evaluate(expression, row) for row in rows)
        mse = statistics.fmean((value - target) ** 2 for value, target in zip(values, targets))
    except ExpressionError:
        return None, "unsupported_formula", None
    except (EvaluationError, ArithmeticError):
        return None, "invalid_training_prediction", None
    if not math.isfinite(mse):
        return None, "invalid_training_prediction", None

    error = None
    if method in EXPORT_TOLERANCES:
        if offer.native_predictions is None:
            return None, "missing_native_prediction", None
        try:
            matches, error = _export_discrepancy(
                offer.native_predictions, values, EXPORT_TOLERANCES[method],
            )
        except (ArithmeticError, ValueError, TypeError, RuntimeError):
            return None, "invalid_native_prediction", None
        if not matches:
            return None, "native_export_mismatch", error
    return RankedCandidate(formula, mse, ast_complexity(expression), error), None, error


def _select(method, candidates, features, targets, diagnostics):
    rows = [dict(zip(features, row)) for row in zip(*features.values(), strict=True)]
    accepted = []
    rejection_reasons = Counter()
    max_error = None
    count = 0
    for offer in candidates:
        count += 1
        candidate, reason, error = _candidate_score(method, offer, features, rows, targets)
        if reason is not None:
            rejection_reasons[reason] += 1
        else:
            accepted.append(candidate)
        if error is not None:
            max_error = error if max_error is None else max(max_error, error)
    diagnostics.update(
        frontier_count=count, rejected_count=sum(rejection_reasons.values()),
        rejection_reasons=dict(rejection_reasons), max_numeric_export_abs_error=max_error,
    )
    if not accepted:
        raise NativeFailure("No frontier expression passed training and export checks.")
    best_loss = min(item.mse for item in accepted)
    tolerance = max(statistics.pvariance(targets) * 1e-12, 1e-30)
    best = min(
        (item for item in accepted if item.mse - best_loss <= tolerance),
        key=lambda item: (item.complexity, item.formula),
    )
    diagnostics.update(training_mse=best.mse, selected_numeric_export_abs_error=best.export_error)
    return best.formula


def _fit(payload: object) -> dict:
    if not isinstance(payload, dict) or not isinstance(payload.get("method"), str):
        return {"status": "unsupported", "reason": "Expected a native method and training data."}
    method = payload["method"]
    if method not in _METHODS:
        return {"status": "unsupported", "reason": "Unknown native method."}
    implementation, version, settings, worker = _METHODS[method]
    diagnostics = {
        "frontier_count": 0, "rejected_count": 0, "max_numeric_export_abs_error": None,
        "selected_numeric_export_abs_error": None,
    }
    result = {
        "implementation": implementation, "version": version,
        "settings": {**settings, "training_loss": "unweighted MSE", "threads": 1},
        "diagnostics": diagnostics,
    }
    if method in EXPORT_TOLERANCES:
        rtol, atol = EXPORT_TOLERANCES[method]
        result["settings"]["export_tolerances"] = {"rtol": rtol, "atol": atol}
    try:
        features, targets, seed = _training(payload)
    except (ValueError, OverflowError) as exc:
        return {**result, "status": "unsupported", "reason": str(exc)}

    try:
        import numpy as np

        matrix = np.asarray(list(features.values()), dtype=np.float64).T.copy()
        candidates, runtime = worker(matrix, np.asarray(targets), tuple(features), seed)
        diagnostics["runtime"] = {**runtime, "python": sys.version.split()[0], "numpy": np.__version__}
        formula = _select(method, candidates, features, targets, diagnostics)
    except NativeUnavailable as exc:
        return {**result, "status": "unavailable", "reason": str(exc)}
    except ImportError:
        return {**result, "status": "unavailable", "reason": "A required native module is missing."}
    except NativeFailure as exc:
        return {**result, "status": "failed", "reason": str(exc)}
    except (Exception, SystemExit) as exc:
        # Native exception text can contain local paths or training values.
        return {**result, "status": "failed", "reason": f"Native fit raised {type(exc).__name__}."}
    return {**result, "status": "ok", "formula": formula}


def _deny_network(event: str, _arguments: tuple) -> None:
    if event in ("socket.connect", "socket.getaddrinfo"):
        raise RuntimeError("Native fit requires an offline runtime.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("training", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    output = args.output.absolute()
    if output.exists():
        raise FileExistsError(output)
    try:
        payload = json.loads(args.training.read_text(encoding="utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        payload = None

    os.environ.update(dict.fromkeys(THREAD_KEYS, "1"))
    os.environ.update(
        CUDA_VISIBLE_DEVICES="", MPLBACKEND="Agg", TORCH_FORCE_WEIGHTS_ONLY_LOAD="1",
    )
    python_bin = str(Path(sys.executable).absolute().parent)
    os.environ["PATH"] = os.pathsep.join((python_bin, os.environ.get("PATH", os.defpath)))
    sys.addaudithook(_deny_network)
    temp_root = "/tmp" if sys.platform == "linux" else None
    with tempfile.TemporaryDirectory(prefix="equationradar-native-", dir=temp_root) as scratch, chdir(scratch):
        result = _fit(payload)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
