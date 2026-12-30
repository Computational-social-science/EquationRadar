"""Numerical fits in a fresh process with training arrays as the only input."""

from __future__ import annotations

import itertools
import json
import math
import subprocess
import sys
import time
from pathlib import Path

_RANK_TOLERANCE = 64 * sys.float_info.epsilon
_SPARSE_TIE_TOLERANCE = 8 * _RANK_TOLERANCE
_MAX_QUADRATIC_VARIABLES = 5


class UnsupportedFit(ValueError):
    """The input does not support an identifiable fit in this family."""


def _design(terms, n_rows, np, intercept=True):
    columns = [np.ones(n_rows)] if intercept else []
    return np.column_stack([*columns, *[values for _, values in terms]])


def _least_squares(design, response, np):
    if design.shape[0] < design.shape[1] or not np.isfinite(design).all():
        raise UnsupportedFit("Training design has too few rows or non-finite terms.")
    column_scale = np.max(np.abs(design), axis=0)
    if np.any(column_scale == 0):
        raise UnsupportedFit("Training design is rank deficient.")
    response_scale = np.max(np.abs(response)) or 1.0
    normalized = design / column_scale
    scaled_response = response / response_scale
    fit, _, rank, _ = np.linalg.lstsq(normalized, scaled_response, rcond=_RANK_TOLERANCE)
    if rank != design.shape[1]:
        raise UnsupportedFit("Training design is rank deficient.")
    error = float(np.linalg.norm(normalized @ fit - scaled_response) / math.sqrt(len(response)))
    fit[np.abs(fit) <= _RANK_TOLERANCE] = 0
    coefficients = (fit.astype(np.longdouble) * response_scale / column_scale).astype(float)
    if not np.isfinite(coefficients).all() or np.any((fit != 0) & (coefficients == 0)):
        raise UnsupportedFit("Training coefficients exceed the finite representation.")
    return coefficients, error


def _number(number):
    return format(float(number), ".16g")


def _sum_expression(parts):
    # Balanced grouping keeps bounded polynomial expressions within the parser's depth limit.
    if not parts:
        return "0"
    while len(parts) > 1:
        pairs = [f"({a} + {b})" for a, b in zip(parts[::2], parts[1::2])]
        parts = pairs + (parts[-1:] if len(parts) % 2 else [])
    return parts[0]


def _linear_expression(offset, coefficients, names):
    parts = [_number(offset)] if offset else []
    for coefficient, name in zip(coefficients, names):
        if coefficient == 1:
            parts.append(name)
        elif coefficient == -1:
            parts.append(f"(-{name})")
        elif coefficient:
            parts.append(f"({_number(coefficient)}*{name})")
    return _sum_expression(parts)


def _polynomial(method, names, columns, targets, np):
    terms = list(zip(names, columns))
    if method == "quadratic":
        if len(names) > _MAX_QUADRATIC_VARIABLES:
            raise UnsupportedFit("Full quadratic exceeds the five-variable formula budget.")
        for i, j in itertools.combinations_with_replacement(range(len(names)), 2):
            term = f"({names[i]}**2)" if i == j else f"({names[i]}*{names[j]})"
            terms.append((term, columns[i] * columns[j]))
    coefficients, _ = _least_squares(_design(terms, len(targets), np), targets, np)
    return _linear_expression(coefficients[0], coefficients[1:], [name for name, _ in terms])


def _sparse_terms(names, columns, np):
    for name, column in zip(names, columns):
        yield name, column, 1
        yield f"({name}**2)", column**2, 3
        yield f"(1/{name})", 1 / column, 3
        yield f"log({name})", np.log(column), 2
        yield f"sqrt({name})", np.sqrt(column), 2
    for i, j in itertools.combinations(range(len(names)), 2):
        yield f"({names[i]}*{names[j]})", columns[i] * columns[j], 3


def _sparse(names, columns, targets, np):
    coefficients, error = _least_squares(_design([], len(targets), np), targets, np)
    candidates = [(error, 1, _number(coefficients[0]))]
    for name, values, complexity in _sparse_terms(names, columns, np):
        if not np.isfinite(values).all():
            continue
        for intercept in (False, True):
            try:
                design = _design([(name, values)], len(targets), np, intercept=intercept)
                coefficients, error = _least_squares(design, targets, np)
            except UnsupportedFit:
                continue
            coefficient = coefficients[-1]
            if coefficient == 0:
                continue
            # Snap validated roundoff near +/-1 to the simpler exact multiplier.
            if abs(abs(coefficient) - 1) <= _RANK_TOLERANCE:
                snapped = math.copysign(1, coefficient)
                scale = np.max(np.abs(targets)) or 1.0
                if abs(coefficient - snapped) * np.max(np.abs(values)) / scale <= _RANK_TOLERANCE:
                    coefficient = snapped
            offset = coefficients[0] if intercept else 0
            cost = complexity + (2 if offset else 0)
            cost += 0 if coefficient == 1 else (1 if coefficient == -1 else 2)
            candidates.append((error, cost, _linear_expression(offset, [coefficient], [name])))
    best_error = min(item[0] for item in candidates)
    equivalent = [item for item in candidates if item[0] <= best_error + _SPARSE_TIE_TOLERANCE]
    return min(equivalent, key=lambda item: (item[1], item[0], item[2]))[2]


def _transformed(method, names, columns, targets, np):
    if method in ("power", "exponential") and np.any(targets <= 0):
        raise UnsupportedFit("Log-response fit requires positive training targets.")
    if method == "power":
        if any(np.any(column <= 0) for column in columns):
            raise UnsupportedFit("Power law requires positive training features.")
        columns = np.log(columns)
    if method == "reciprocal" and np.any(targets == 0):
        raise UnsupportedFit("Reciprocal-response fit requires nonzero training targets.")
    response = 1 / targets if method == "reciprocal" else np.log(targets)
    if not np.isfinite(response).all():
        raise UnsupportedFit("Response transform is not finite.")
    coefficients, _ = _least_squares(_design(list(zip(names, columns)), len(targets), np), response, np)
    intercept, slopes = coefficients[0], coefficients[1:]
    if method == "power":
        scale = math.exp(intercept)
        if not math.isfinite(scale) or not scale or np.any(np.abs(slopes) > 24):
            raise UnsupportedFit("Power-law parameters exceed the formula representation.")
        factors = [_number(scale)]
        factors.extend(f"({name}**({_number(power)}))" for name, power in zip(names, slopes) if power)
        return "*".join(factors)
    affine = _linear_expression(intercept, slopes, names)
    return f"1/({affine})" if method == "reciprocal" else f"exp({affine})"


def fit(payload):
    try:
        import numpy as np
    except ImportError:
        return {"status": "unavailable", "reason": "NumPy could not be imported."}

    method = payload["method"]
    features = payload["features"]
    names = list(features)
    columns = [np.asarray(values, dtype=float) for values in features.values()]
    targets = np.asarray(payload["targets"], dtype=float)
    diagnostics = {
        "implementation": "numpy.linalg.lstsq",
        "version": np.__version__,
        "settings": {
            "rank_rcond": _RANK_TOLERANCE,
            "algorithm": method,
            "numerical_threads": 1,
        },
    }
    if method == "sparse":
        diagnostics["settings"]["tie_tolerance_normalized_rmse"] = _SPARSE_TIE_TOLERANCE
    try:
        with np.errstate(over="ignore", under="ignore", divide="ignore", invalid="ignore"):
            if method in ("linear", "quadratic"):
                formula = _polynomial(method, names, columns, targets, np)
            elif method == "sparse":
                formula = _sparse(names, columns, targets, np)
            else:
                formula = _transformed(method, names, columns, targets, np)
    except UnsupportedFit as exc:
        return {"status": "unsupported", "reason": str(exc), **diagnostics}
    except (np.linalg.LinAlgError, OverflowError, FloatingPointError):
        return {"status": "failed", "reason": "Numerical fit could not be represented.", **diagnostics}
    return {"status": "ok", "formula": formula, **diagnostics}


def main(argv):
    # On Windows the controller releases input after assigning the process to its job.
    source, output = map(Path, argv[:2])
    deadline = time.monotonic() + 30
    while not source.is_file():
        if time.monotonic() >= deadline:
            return 1
        time.sleep(0.005)
    if len(argv) > 2:
        return subprocess.call(argv[2:], stdin=subprocess.DEVNULL)
    result = fit(json.loads(source.read_text(encoding="utf-8")))
    output.write_text(json.dumps(result, allow_nan=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
