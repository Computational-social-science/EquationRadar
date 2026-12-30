"""Independent arithmetic and score checks for recording-by-position rows."""

from __future__ import annotations

import ast
from collections import Counter
from decimal import Decimal, InvalidOperation
import math
from numbers import Integral, Real
import operator
import re

_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_FUNCTIONS = {
    name: getattr(math, name)
    for name in (
        "acos", "asin", "atan", "cos", "cosh", "exp", "log", "log10",
        "sin", "sinh", "sqrt", "tan", "tanh",
    )
}
_FUNCTIONS["abs"] = abs
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")


def _finite(value: Real) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError("Expected a real number.")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError("Expected a finite number.") from exc
    if not math.isfinite(number):
        raise ValueError("Expected a finite number.")
    return number


def _vector(values) -> list[float]:
    try:
        numbers = [_finite(value) for value in values]
    except TypeError as exc:
        raise ValueError("Expected a nonempty numerical vector.") from exc
    if not numbers:
        raise ValueError("Expected a nonempty numerical vector.")
    return numbers


def _integer(value, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral) or value < minimum:
        raise ValueError(f"Expected an integer of at least {minimum}.")
    return int(value)


def _literal(node: ast.Constant, source: str) -> float:
    literal = ast.get_source_segment(source, node)
    if type(node.value) not in (int, float) or not literal or len(literal) > 128:
        raise ValueError("Expected a bounded decimal literal.")
    try:
        decimal = Decimal(literal.replace("_", ""))
    except InvalidOperation as exc:
        raise ValueError("Expected a bounded decimal literal.") from exc
    if not decimal.is_finite() or abs(decimal.as_tuple().exponent) > 256:
        raise ValueError("Expected a bounded decimal literal.")
    return _finite(float(decimal))


def _power(base: float, exponent: float) -> float:
    if abs(exponent) > 24:
        raise ValueError("Exponent magnitude exceeds 24.")
    return math.pow(base, exponent)


def _step(node: ast.AST, source: str, features: dict) -> tuple[tuple, tuple | None]:
    match node:
        case ast.Constant():
            return (), (0, _literal(node, source))
        case ast.Name(id=name) if name in features:
            return (), (0, name)
        case ast.UnaryOp(op=ast.UAdd(), operand=child):
            return (child,), None
        case ast.UnaryOp(op=ast.USub(), operand=child):
            return (child,), (1, operator.neg)
        case ast.BinOp(left=left, op=ast.Pow(), right=right):
            return (left, right), (2, _power)
        case ast.BinOp(left=left, op=op, right=right) if type(op) in _BINARY:
            return (left, right), (2, _BINARY[type(op)])
        case ast.Call(func=ast.Name(id=name), args=[child], keywords=[]) if name in _FUNCTIONS:
            return (child,), (1, _FUNCTIONS[name])
    raise ValueError(f"Unsupported formula syntax: {type(node).__name__}.")


def _instructions(formula: str, features: dict) -> list[tuple]:
    if not isinstance(formula, str) or len(formula) > 4096 or not formula.isascii():
        raise ValueError("Expected a bounded ASCII formula.")
    if any(char in formula for char in "\r\n#"):
        raise ValueError("Expected a single formula without comments.")
    source = formula.strip().replace("^", "**")
    try:
        root = ast.parse(source, mode="eval").body
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ValueError("Invalid formula.") from exc
    if sum(1 for _ in ast.walk(root)) > 384:
        raise ValueError("Formula exceeds the syntax budget.")

    instructions = []

    def emit(node: ast.AST, depth: int) -> None:
        if depth > 24:
            raise ValueError("Formula exceeds the expression depth limit.")
        children, step = _step(node, source, features)
        for child in children:
            emit(child, depth + 1)
        if step is not None:
            instructions.append(step)

    emit(root, 1)
    if len(instructions) > 128:
        raise ValueError("Formula exceeds the expression size limit.")
    return instructions


def predict(formula: str, features: dict[str, list[float]]) -> list[float]:
    """Interpret a bounded arithmetic formula on aligned, finite feature columns."""
    if not features or any(
        not isinstance(name, str) or not _IDENTIFIER.fullmatch(name) for name in features
    ):
        raise ValueError("Expected named feature columns.")
    columns = {name: _vector(values) for name, values in features.items()}
    lengths = {len(column) for column in columns.values()}
    if len(lengths) != 1:
        raise ValueError("Feature columns have different lengths.")
    instructions = _instructions(formula, columns)
    predictions = []
    for index in range(lengths.pop()):
        stack = []
        try:
            for arity, operand in instructions:
                if arity == 0:
                    value = columns[operand][index] if isinstance(operand, str) else operand
                elif arity == 1:
                    value = operand(stack.pop())
                else:
                    right = stack.pop()
                    value = operand(stack.pop(), right)
                stack.append(_finite(value))
        except (ArithmeticError, ValueError) as exc:
            raise ValueError(f"Undefined formula at row {index}.") from exc
        predictions.append(stack.pop())
    return predictions


def reference_score(observed, predicted, *, bins: int = 10) -> dict:
    """Compute scores for complete recording-major vectors in prediction units."""
    bins = _integer(bins, minimum=1)
    truth, predictions = _vector(observed), _vector(predicted)
    size = len(truth)
    if len(predictions) != size or size % bins:
        raise ValueError("Expected parallel vectors with complete recordings.")
    if any(not 0 <= target <= 10_000 for target in truth):
        raise ValueError("Observations must be within [0, 10000].")
    error = [abs(guess - target) for guess, target in zip(predictions, truth)]
    recordings = size // bins
    try:
        losses = [
            math.fsum(error[row] ** 2 for row in range(start, start + bins)) / bins
            for start in range(0, size, bins)
        ]
        rmse = math.sqrt(math.fsum(losses) / recordings)
        mae = math.fsum(error) / size
        by_bin = [
            math.fsum(predictions[position::bins]) / recordings
            for position in range(bins)
        ]
    except OverflowError as exc:
        raise ValueError("Score metrics must be finite.") from exc
    return {
        "rmse": rmse,
        "mae": mae,
        "outside": sum(not 0 <= guess <= 10_000 for guess in predictions),
        "by_bin": by_bin,
        "losses": losses,
    }


def _loss_rows(matrix) -> list[list[float]]:
    try:
        rows = [_vector(row) for row in matrix]
    except TypeError as exc:
        raise ValueError("Expected a rectangular matrix of run losses.") from exc
    if not rows or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("Expected a rectangular matrix of run losses.")
    if any(loss < 0 for row in rows for loss in row):
        raise ValueError("Losses must be nonnegative.")
    return rows


def _rmse(totals: list[float], counts: dict[int, int], runs: int) -> float:
    denominator = runs * sum(counts.values())
    # Weight complete recording totals by their draw multiplicities.
    result = math.fsum(totals[index] * count for index, count in counts.items())
    return math.sqrt(_finite(result) / denominator)


def _percentile(ordered: list[float], probability: float) -> float:
    rank = probability * (len(ordered) - 1)
    lower, upper = math.floor(rank), math.ceil(rank)
    return ordered[lower] + (rank - lower) * (ordered[upper] - ordered[lower])


def reference_paired(left, right, *, seed: int = 301229, draws: int = 10_000) -> dict:
    """Compare fixed run pools using shared recording draws from PCG64."""
    seed = _integer(seed, minimum=0)
    draws = _integer(draws, minimum=1)
    left_rows, right_rows = _loss_rows(left), _loss_rows(right)
    recordings = len(left_rows[0])
    if recordings < 2 or len(right_rows[0]) != recordings:
        raise ValueError("Both pools must cover the same two or more recordings.")
    # NumPy supplies the frozen random stream. All reductions are scalar.
    from numpy.random import Generator, PCG64

    rng = Generator(PCG64(seed))
    indices = range(recordings)
    try:
        left_totals = [math.fsum(column) for column in zip(*left_rows)]
        right_totals = [math.fsum(column) for column in zip(*right_rows)]
        left_runs, right_runs = len(left_rows), len(right_rows)

        def difference(counts: dict[int, int]) -> float:
            return _rmse(left_totals, counts, left_runs) - _rmse(right_totals, counts, right_runs)

        complete = dict.fromkeys(indices, 1)
        left_rmse = _rmse(left_totals, complete, left_runs)
        right_rmse = _rmse(right_totals, complete, right_runs)
        resampled = sorted(
            difference(Counter(map(int, rng.integers(recordings, size=recordings))))
            for _ in range(draws)
        )
        omissions = [
            difference({index: 1 for index in indices if index != omitted})
            for omitted in indices
        ]
    except OverflowError as exc:
        raise ValueError("Paired metrics must be finite.") from exc
    return {
        "left_rmse": left_rmse,
        "right_rmse": right_rmse,
        "difference": left_rmse - right_rmse,
        "interval_95": [_percentile(resampled, probability) for probability in (0.025, 0.975)],
        "omission_range": [min(omissions), max(omissions)],
        "recordings": recordings,
        "draws": draws,
        "seed": seed,
    }
