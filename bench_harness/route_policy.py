"""Deterministic mechanism probes and an out-of-fold routing policy."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator
from itertools import combinations
from statistics import median

from .metrics import (
    EvaluationError, ExpressionError, ast_complexity, evaluate, parse_expression, tree_edit_distance,
)

_RULE_FIELDS = {"domain", "positive", "monotone", "swap", "zero_when", "required"}
_MECHANISMS = ("passed", "failed", "unassessed")
_GRID_STEPS = 16
_ANCHORS = (4, 8, 12)

Point = tuple[float, ...]
Reading = tuple[Point, float | None]


def _finite(value: object, label: str) -> float:
    if type(value) in (int, float):
        try:
            number = float(value)
        except OverflowError:
            pass
        else:
            if math.isfinite(number):
                return number
    raise ValueError(f"{label} must be a finite number.")


def _validate_aliases(variables: list[str]) -> None:
    if (not isinstance(variables, list)
            or any(not isinstance(name, str) for name in variables)
            or set(variables) != {f"x{i}" for i in range(len(variables))}):
        raise ValueError("Variables must be distinct contiguous anonymous aliases such as x0 and x1.")


def _interval(bounds: object, alias: str) -> tuple[float, float]:
    if not isinstance(bounds, list) or len(bounds) != 2:
        raise ValueError(f"Domain for {alias} requires a [lo, hi] pair.")
    lo, hi = (_finite(value, f"Domain endpoint for {alias}") for value in bounds)
    if lo >= hi:
        raise ValueError(f"Domain for {alias} requires lo < hi.")
    return lo, hi


def _alias_list(value: object, domain: dict, rule: str) -> list[str]:
    if (not isinstance(value, list)
            or any(not isinstance(alias, str) or alias not in domain for alias in value)
            or len(set(value)) != len(value)):
        raise ValueError(f"{rule} must be a list of distinct declared aliases.")
    return value


def _validate_swaps(swaps: object, domain: dict) -> None:
    if not isinstance(swaps, list):
        raise ValueError("swap must be a list of alias pairs.")
    seen = set()
    for pair in swaps:
        aliases = _alias_list(pair, domain, "swap pair")
        if len(aliases) != 2:
            raise ValueError("Each swap requires two distinct declared aliases.")
        a, b = sorted(aliases)
        if (a, b) in seen or domain[a] != domain[b]:
            raise ValueError("Swaps must be unique and have equal domain intervals.")
        seen.add((a, b))


def validate_rules(rules: dict, variables: list[str]) -> None:
    """Reject ambiguous aliases, malformed rule declarations and incompatible domains."""
    _validate_aliases(variables)
    if not isinstance(rules, dict) or rules.keys() - _RULE_FIELDS:
        raise ValueError("Expected a mechanism rule object with supported fields.")
    if not rules:
        return
    domain = rules.get("domain")
    if not isinstance(domain, dict) or not domain or domain.keys() != set(variables):
        raise ValueError("Domain keys must exactly match the declared aliases.")
    intervals = {alias: _interval(bounds, alias) for alias, bounds in domain.items()}
    if not isinstance(rules.get("positive", False), bool):
        raise ValueError("positive must be a boolean.")
    monotone = rules.get("monotone", {})
    if not isinstance(monotone, dict) or any(
        alias not in domain or direction not in ("increasing", "decreasing")
        for alias, direction in monotone.items()
    ):
        raise ValueError("monotone must map declared aliases to increasing or decreasing.")
    _validate_swaps(rules.get("swap", []), domain)
    _alias_list(rules.get("required", []), domain, "required")
    for alias in _alias_list(rules.get("zero_when", []), domain, "zero_when"):
        lo, hi = intervals[alias]
        if not lo <= 0 <= hi:
            raise ValueError(f"zero_when requires zero in the domain of {alias}.")


def _grid_value(lo: float, hi: float, step: int) -> float:
    """Interpolate without subtracting opposite-sign extreme endpoints."""
    f = step / _GRID_STEPS
    return min(hi, max(lo, (1 - f) * lo + f * hi))


def _axis_grid(lo: float, hi: float) -> list[float]:
    points = {_grid_value(lo, hi, step) for step in range(_GRID_STEPS + 1)}
    if lo <= 0 <= hi:
        points.add(0.0)
    return sorted(points)


def _replace(point: Point, axis: int, value: float) -> Point:
    return (*point[:axis], value, *point[axis + 1:])


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def _check(
    rule: str,
    samples: Iterable[tuple[Reading, ...]],
    predicate: Callable[..., bool],
    variables: list[str],
    *,
    axes: tuple[str, ...] = (),
    any_match: bool = False,
) -> dict:
    first_failure = None
    matches = count = 0
    for count, readings in enumerate(samples, 1):
        values = tuple(value for _, value in readings)
        defined = None not in values
        if defined and predicate(*values):
            matches += 1
        elif first_failure is None:
            first_failure = {
                "kind": "violation" if defined else "undefined",
                "inputs": [dict(zip(variables, point)) for point, _ in readings],
                "outputs": list(values),
            }
    passed = matches > 0 if any_match else matches == count and count > 0
    result = {"rule": rule, "passed": passed, "checks": count}
    if axes:
        result["variables"] = list(axes)
    if not passed and first_failure is not None:
        result["counterexample"] = first_failure
    return result


def _extrema(curves: list[list[Reading]]) -> Iterator[tuple[Reading, ...]]:
    for curve in curves:
        finite = [(point, value) for point, value in curve if value is not None]
        if len(finite) < len(curve):
            yield (next(reading for reading in curve if reading[1] is None),)
        else:
            yield (min(finite, key=lambda item: item[1]),
                   max(reversed(finite), key=lambda item: item[1]))


def _axis_tests(
    rules: dict, variables: list[str], curves: dict[str, list[list[Reading]]],
) -> Iterator[dict]:
    for alias, direction in sorted(rules.get("monotone", {}).items()):
        pairs = (pair for curve in curves[alias] for pair in combinations(curve, 2))
        yield _check(
            "monotone", pairs,
            lambda a, b, direction=direction: _close(a, b) or (
                a <= b if direction == "increasing" else a >= b
            ),
            variables, axes=(alias,),
        )
    for alias in sorted(rules.get("required", [])):
        yield _check(
            "required", _extrema(curves[alias]), lambda a, b: not _close(a, b),
            variables, axes=(alias,), any_match=True,
        )


def _transformed_tests(
    rules: dict, variables: list[str], points: tuple[Point, ...], read: Callable[[Point], Reading],
) -> Iterator[dict]:
    for a, b in sorted(sorted(pair) for pair in rules.get("swap", [])):
        i, j = variables.index(a), variables.index(b)
        pairs = ((read(p), read(_replace(_replace(p, i, p[j]), j, p[i]))) for p in points)
        yield _check("swap", pairs, _close, variables, axes=(a, b))
    for alias in sorted(rules.get("zero_when", [])):
        axis = variables.index(alias)
        zero_points = dict.fromkeys(_replace(p, axis, 0.0) for p in points)
        samples = ((read(p),) for p in zero_points)
        yield _check("zero_when", samples, lambda value: _close(value, 0.0), variables, axes=(alias,))


def probe(formula: str, variables: list[str], rules: dict) -> dict:
    """Screen a formula on frozen axis curves and transformed probes in the declared box."""
    validate_rules(rules, variables)
    try:
        expression = parse_expression(formula, variables)
    except ExpressionError as exc:
        return {"status": "failed", "tests": [
            {"rule": "syntax", "passed": False, "checks": 1, "error": str(exc)},
        ]}
    if not rules:
        return {"status": "unassessed", "tests": []}

    bounds = [_interval(rules["domain"][alias], alias) for alias in variables]
    anchors = [tuple(_grid_value(lo, hi, step) for lo, hi in bounds) for step in _ANCHORS]
    readings: dict[Point, Reading] = {}

    def read(point: Point) -> Reading:
        if point not in readings:
            try:
                value = evaluate(expression, dict(zip(variables, point)))
            except EvaluationError:
                value = None
            readings[point] = point, value
        return readings[point]

    curves = {
        alias: [[read(_replace(anchor, axis, x)) for x in _axis_grid(*bounds[axis])]
                for anchor in anchors]
        for axis, alias in enumerate(variables)
    }
    points = tuple(readings)
    semantic = list(_axis_tests(rules, variables, curves))
    semantic.extend(_transformed_tests(rules, variables, points, read))
    samples = [(reading,) for reading in readings.values()]
    if rules.get("positive", False):
        semantic.append(_check("positive", samples, lambda value: value > 0, variables))
    tests = [_check("domain", samples, lambda _: True, variables), *semantic]
    if any(not test["passed"] for test in tests):
        status = "failed"
    else:
        status = "passed" if semantic else "unassessed"
    return {"status": status, "tests": tests}


def structure(formulas: list[str], variables: list[str]) -> dict:
    """Measure fold-to-fold structure dispersion and median tree size."""
    _validate_aliases(variables)
    if not isinstance(formulas, list) or not formulas:
        raise ValueError("Expected at least one fold formula.")
    trees = [parse_expression(formula, variables) for formula in formulas]
    sizes = [ast_complexity(tree) for tree in trees]
    distances = [
        tree_edit_distance(a, b) / (na + nb)
        for (a, na), (b, nb) in combinations(zip(trees, sizes), 2)
    ]
    return {
        "instability": math.fsum(distances) / len(distances) if distances else 0.0,
        "nodes": median(sizes),
    }


def _metric(row: dict, key: str) -> float:
    value = _finite(row.get(key), key)
    if value < 0 or (key == "instability" and value > 1) or (key == "nodes" and value < 1):
        raise ValueError(f"{key} is outside its valid range.")
    return value


def _validated_rows(rows: list[dict]) -> dict[str, dict]:
    if not isinstance(rows, list):
        raise ValueError("Expected a list of method rows.")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected a method row object.")
        method, status = row.get("method"), row.get("status")
        if not isinstance(method, str) or not method.strip() or method in indexed:
            raise ValueError("Expected a unique, nonempty method ID for each row.")
        if not isinstance(status, str) or not status.strip():
            raise ValueError("Expected a nonempty method status.")
        complete = status == "complete"
        metrics = {
            key: _metric(row, key)
            for key in ("loss", "se", "instability", "nodes")
            if complete or row.get(key) is not None
        }
        mechanism = row.get("mechanism")
        if (complete or mechanism is not None) and mechanism not in _MECHANISMS:
            raise ValueError("Invalid mechanism status.")
        indexed[method] = {"method": method, "status": status, "mechanism": mechanism, **metrics}
    return indexed


def _exclusions(row: dict, limit: float, baseline: float, assessed: bool) -> list[str]:
    if row["status"] != "complete":
        return ["incomplete"]
    reasons = []
    if row["loss"] > limit:
        reasons.append("above_accuracy_limit")
    if row["loss"] >= baseline:
        reasons.append("does_not_beat_baseline")
    if row["mechanism"] == "failed":
        reasons.append("mechanism_failed")
    if assessed and row["mechanism"] == "unassessed":
        reasons.append("mechanism_unassessed")
    return reasons


def choose(rows: list[dict], baseline: float) -> dict:
    """Anchor on predictive loss, filter by feasibility, then rank by structure."""
    baseline = _metric({"loss": baseline}, "loss")
    indexed = _validated_rows(rows)
    complete = [row for row in indexed.values() if row["status"] == "complete"]
    if not complete:
        return {
            "status": "abstain", "method": None, "best_predictor": None, "limit": None,
            "eligible": [], "reasons": {method: ["incomplete"] for method in sorted(indexed)},
        }

    anchor = min(complete, key=lambda row: (row["loss"], row["method"]))
    limit = _finite(anchor["loss"] + max(anchor["se"], 1e-12), "Accuracy limit")
    assessed = any(row["mechanism"] != "unassessed" for row in complete)
    reasons = {
        method: _exclusions(indexed[method], limit, baseline, assessed)
        for method in sorted(indexed)
    }
    eligible = sorted(
        (method for method, exclusion in reasons.items() if not exclusion),
        key=lambda method: (
            indexed[method]["instability"], indexed[method]["nodes"], indexed[method]["loss"], method,
        ),
    )
    status = "abstain"
    if eligible:
        status = "constrained" if assessed else "provisional"
    return {
        "status": status, "method": eligible[0] if eligible else None,
        "best_predictor": anchor["method"], "limit": limit, "eligible": eligible, "reasons": reasons,
    }
