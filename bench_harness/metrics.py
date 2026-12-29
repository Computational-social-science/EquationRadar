"""Bounded arithmetic expressions and evidence-aware symbolic regression scores."""

from __future__ import annotations

import ast
import math
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Literal, TypeAlias

DEFAULT_TOLERANCES = (0.01, 0.1)
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*\Z")
_MAX_SOURCE = 4096
_MAX_NODES = 128
_MAX_DEPTH = 24
_MAX_POWER = 24
_MAX_TERMS = 128
_MAX_PRODUCTS = 4096
_MAX_COEFFICIENT_BITS = 2048
_BINARY = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "**"}
_FUNCTIONS = {
    "abs": abs,
    "acos": math.acos,
    "asin": math.asin,
    "atan": math.atan,
    "cos": math.cos,
    "cosh": math.cosh,
    "exp": math.exp,
    "log": math.log,
    "log10": math.log10,
    "sin": math.sin,
    "sinh": math.sinh,
    "sqrt": math.sqrt,
    "tan": math.tan,
    "tanh": math.tanh,
}


class ExpressionError(ValueError):
    """An expression is outside the accepted arithmetic syntax or size limits."""


class EvaluationError(ValueError):
    """An accepted expression cannot give a finite value at this input."""


@dataclass(frozen=True)
class Expression:
    """Immutable tree returned by parse_expression."""

    operator: str
    arguments: tuple[Expression, ...] = ()
    value: Fraction | str | None = None


def _constant(node: ast.Constant, source: str) -> Fraction:
    if type(node.value) not in (int, float):
        raise ExpressionError("Only real numeric literals are allowed.")
    literal = ast.get_source_segment(source, node)
    if literal is None or len(literal) > 128:
        raise ExpressionError("Numeric literal is too long.")
    try:
        value = Decimal(literal.replace("_", ""))
    except InvalidOperation as exc:
        raise ExpressionError("Only decimal and scientific-notation literals are allowed.") from exc
    if not value.is_finite() or abs(value.as_tuple().exponent) > 256:
        raise ExpressionError("Numeric literal exceeds the decimal exponent limit.")
    return Fraction(value)


def parse_expression(source: str, variables: Sequence[str]) -> Expression:
    """Parse an arithmetic right-hand side with a declared variable vocabulary."""
    if not isinstance(source, str) or not source.strip() or len(source) > _MAX_SOURCE:
        raise ExpressionError(f"Expected nonempty expression of at most {_MAX_SOURCE} characters.")
    if not source.isascii() or any(c in source for c in "\r\n#"):
        raise ExpressionError("Expected a single line of ASCII arithmetic without comments.")
    names = set(variables)
    if any(not isinstance(name, str) or not _IDENTIFIER.fullmatch(name) for name in names):
        raise ExpressionError("Variable names must use ASCII Python-style identifiers.")
    source = source.strip().replace("^", "**")
    try:
        root = ast.parse(source, mode="eval").body
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ExpressionError("Invalid arithmetic expression syntax.") from exc

    def build(node: ast.AST, depth: int) -> Expression:
        if depth > _MAX_DEPTH:
            raise ExpressionError(f"Expression depth exceeds {_MAX_DEPTH}.")
        if isinstance(node, ast.Constant):
            return Expression("number", value=_constant(node, source))
        if isinstance(node, ast.Name) and node.id in names:
            return Expression("variable", value=node.id)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            arg = build(node.operand, depth + 1)
            if isinstance(node.op, ast.UAdd):
                return arg
            if isinstance(arg.value, Fraction):
                return Expression("number", value=-arg.value)
            return Expression("neg", (arg,))
        if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            return Expression(_BINARY[type(node.op)], (build(node.left, depth + 1), build(node.right, depth + 1)))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in _FUNCTIONS and len(node.args) == 1 and not node.keywords):
            return Expression(node.func.id, (build(node.args[0], depth + 1),))
        raise ExpressionError(f"Unsupported arithmetic syntax: {type(node).__name__}.")

    if sum(1 for _ in ast.walk(root)) > _MAX_NODES * 3:
        raise ExpressionError("Expression syntax exceeds the parser budget.")
    expression = build(root, 1)
    if ast_complexity(expression) > _MAX_NODES:
        raise ExpressionError(f"Expression exceeds {_MAX_NODES} nodes.")
    return expression


def _finite_float(value: object) -> float:
    if isinstance(value, (bool, str, bytes)) or value is None:
        raise ValueError("Expected a real number.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Expected a finite number.")
    return number


def evaluate(expression: Expression, values: Mapping[str, float]) -> float:
    """Evaluate one row with real-valued arithmetic; never evaluate Python source."""
    op = expression.operator
    try:
        if op == "number":
            return _finite_float(expression.value)
        if op == "variable":
            return _finite_float(values[str(expression.value)])
        operands = tuple(evaluate(arg, values) for arg in expression.arguments)
        if op == "neg":
            return -operands[0]
        if op in _FUNCTIONS:
            return _finite_float(_FUNCTIONS[op](operands[0]))
        a, b = operands
        if op == "+":
            result = a + b
        elif op == "-":
            result = a - b
        elif op == "*":
            result = a * b
        elif op == "/":
            result = a / b
        elif op == "**" and abs(b) <= _MAX_POWER:
            result = math.pow(a, b)
        else:
            raise EvaluationError("Operation or exponent exceeds the evaluation limit.")
        return _finite_float(result)
    except EvaluationError:
        raise
    except (ArithmeticError, KeyError, TypeError, ValueError) as exc:
        raise EvaluationError(f"Undefined or non-finite arithmetic at {op}.") from exc


def evaluate_rows(
    expression: Expression, rows: Iterable[Mapping[str, float]],
) -> tuple[float | None, ...]:
    """Keep row order and represent each undefined prediction as None."""
    results = []
    for row in rows:
        try:
            results.append(evaluate(expression, row))
        except EvaluationError:
            results.append(None)
    return tuple(results)


@dataclass(frozen=True)
class NumericScores:
    total: int
    predicted: int
    nmse: float | None
    pointwise_acc: dict[float, float | None]
    all_points_acc: dict[float, int | None]
    nmse_undefined: str | None


def score_predictions(
    targets: Iterable[float],
    predictions: Iterable[float | None],
    tolerances: Iterable[float] = DEFAULT_TOLERANCES,
) -> NumericScores:
    """Score one frozen split; undefined predictions remain in the denominator."""
    try:
        truth = tuple(_finite_float(x) for x in targets)
        limits = tuple(_finite_float(t) for t in tolerances)
    except (ArithmeticError, TypeError, ValueError) as exc:
        raise ValueError("Targets and tolerances must be finite real numbers.") from exc
    if any(t < 0 or t > 1 for t in limits) or len(set(limits)) != len(limits):
        raise ValueError("Tolerances must be distinct and between zero and one.")
    guesses = []
    for prediction in predictions:
        try:
            guesses.append(_finite_float(prediction))
        except (ArithmeticError, TypeError, ValueError):
            guesses.append(None)
    if len(guesses) != len(truth):
        raise ValueError("Target and prediction lengths must match.")
    total = len(truth)
    predicted = sum(p is not None for p in guesses)
    passes = {
        t: sum(p is not None and abs(p - y) <= t * abs(y) for y, p in zip(truth, guesses))
        for t in limits
    }
    pointwise = {t: n / total if total else None for t, n in passes.items()}
    all_points = {t: int(n == total) if total else None for t, n in passes.items()}
    if not total:
        return NumericScores(total, predicted, None, pointwise, all_points, "empty_split")
    if total != predicted:
        return NumericScores(total, predicted, None, pointwise, all_points, "invalid_prediction")
    if min(truth) == max(truth):
        return NumericScores(total, predicted, None, pointwise, all_points, "constant_target")
    valid = [p for p in guesses if p is not None]
    scale = max(max(map(abs, truth)), max(map(abs, valid)))
    scaled_truth = [y / scale for y in truth]
    mean = math.fsum(scaled_truth) / total
    denominator = math.fsum((y - mean) ** 2 for y in scaled_truth)
    numerator = math.fsum((p / scale - y) ** 2 for p, y in zip(valid, scaled_truth))
    ratio = numerator / denominator if denominator else math.inf
    if not math.isfinite(ratio):
        return NumericScores(total, predicted, None, pointwise, all_points, "unrepresentable_ratio")
    return NumericScores(total, predicted, ratio, pointwise, all_points, None)


def ast_complexity(expression: Expression) -> int:
    """Count executable tree nodes, with one node per leaf, operation or call."""
    return 1 + sum(ast_complexity(arg) for arg in expression.arguments)


_OrderedTree: TypeAlias = tuple[str, tuple["_OrderedTree", ...]]


def _abstract_tree(expression: Expression) -> _OrderedTree:
    if expression.operator == "variable":
        return "variable:" + str(expression.value), ()
    children = tuple(_abstract_tree(arg) for arg in expression.arguments)
    if expression.operator in {"+", "*"}:
        children = tuple(sorted(children))
    return expression.operator, children


def _postorder(tree: _OrderedTree) -> tuple[list[str], list[int]]:
    labels: list[str] = [""]
    leftmost = [0]

    def visit(node: _OrderedTree) -> int:
        label, children = node
        descendants = [visit(child) for child in children]
        index = len(labels)
        labels.append(label)
        leftmost.append(leftmost[descendants[0]] if descendants else index)
        return index

    visit(tree)
    return labels, leftmost


def _keyroots(leftmost: list[int]) -> list[int]:
    return sorted({leaf: n for n, leaf in enumerate(leftmost[1:], 1)}.values())


def tree_edit_distance(left: Expression, right: Expression) -> int:
    """Unit-cost ordered tree edit distance after constant and commutative normalization."""
    a, la = _postorder(_abstract_tree(left))
    b, lb = _postorder(_abstract_tree(right))
    distance = [[0] * len(b) for _ in a]
    for root_a in _keyroots(la):
        for root_b in _keyroots(lb):
            start_a, start_b = la[root_a], lb[root_b]
            height, width = root_a - start_a + 2, root_b - start_b + 2
            forest = [[0] * width for _ in range(height)]
            for i in range(height):
                forest[i][0] = i
            for j in range(width):
                forest[0][j] = j
            for i, x in enumerate(range(start_a, root_a + 1), 1):
                for j, y in enumerate(range(start_b, root_b + 1), 1):
                    delete = forest[i - 1][j] + 1
                    insert = forest[i][j - 1] + 1
                    if la[x] == start_a and lb[y] == start_b:
                        rename = forest[i - 1][j - 1] + (a[x] != b[y])
                        distance[x][y] = min(delete, insert, rename)
                        forest[i][j] = distance[x][y]
                    else:
                        reuse = forest[la[x] - start_a][lb[y] - start_b] + distance[x][y]
                        forest[i][j] = min(delete, insert, reuse)
    return distance[-1][-1]


_Monomial: TypeAlias = tuple[str, ...]
_Polynomial: TypeAlias = dict[_Monomial, Fraction]
_Constraint: TypeAlias = tuple[tuple[_Monomial, Fraction], ...]
_ONE = {(): Fraction(1)}


class _OutsideExactFragment(Exception):
    pass


@dataclass(frozen=True)
class _Rational:
    numerator: _Polynomial
    denominator: _Polynomial
    restrictions: frozenset[_Constraint] = frozenset()


def _bounded(p: _Polynomial) -> _Polynomial:
    cleaned = {m: c for m, c in p.items() if c}
    if (len(cleaned) > _MAX_TERMS or any(
        len(m) > _MAX_POWER or max(c.numerator.bit_length(), c.denominator.bit_length()) > _MAX_COEFFICIENT_BITS
        for m, c in cleaned.items()
    )):
        raise _OutsideExactFragment("Exact polynomial size or coefficient bound exceeded.")
    return cleaned


def _add(a: _Polynomial, b: _Polynomial, sign: int) -> _Polynomial:
    result = dict(a)
    for mono, coeff in b.items():
        result[mono] = result.get(mono, Fraction(0)) + sign * coeff
    return _bounded(result)


def _product(a: _Polynomial, b: _Polynomial) -> _Polynomial:
    if len(a) * len(b) > _MAX_PRODUCTS:
        raise _OutsideExactFragment("Exact polynomial product bound exceeded.")
    result: _Polynomial = {}
    for left, c in a.items():
        for right, d in b.items():
            mono = tuple(sorted(left + right))
            result[mono] = result.get(mono, Fraction(0)) + c * d
    return _bounded(result)


def _power(p: _Polynomial, exponent: int) -> _Polynomial:
    result = _ONE
    for _ in range(exponent):
        result = _product(result, p)
    return result


def _nonzero(p: _Polynomial) -> frozenset[_Constraint]:
    if not p:
        raise _OutsideExactFragment("Denominator is identically zero.")
    if set(p) == {()}:
        return frozenset()
    anchor = p[min(p)]
    return frozenset({tuple(sorted((m, c / anchor) for m, c in p.items()))})


def _exact(expression: Expression) -> _Rational:
    op = expression.operator
    if op == "number" and isinstance(expression.value, Fraction):
        return _Rational(_bounded({(): expression.value}), _ONE)
    if op == "variable" and isinstance(expression.value, str):
        return _Rational({(expression.value,): Fraction(1)}, _ONE)
    if op == "neg":
        a = _exact(expression.arguments[0])
        return _Rational(_add({}, a.numerator, -1), a.denominator, a.restrictions)
    if op not in {"+", "-", "*", "/", "**"}:
        raise _OutsideExactFragment("Contains a function outside the rational-polynomial fragment.")
    a, b = (_exact(arg) for arg in expression.arguments)
    constraints = a.restrictions | b.restrictions
    if op in {"+", "-"}:
        numerator = _add(_product(a.numerator, b.denominator), _product(b.numerator, a.denominator), 1 if op == "+" else -1)
        return _Rational(numerator, _product(a.denominator, b.denominator), constraints)
    if op == "*":
        return _Rational(_product(a.numerator, b.numerator), _product(a.denominator, b.denominator), constraints)
    if op == "/":
        return _Rational(
            _product(a.numerator, b.denominator), _product(a.denominator, b.numerator),
            constraints | _nonzero(b.numerator),
        )
    exponent = expression.arguments[1].value
    if not isinstance(exponent, Fraction) or exponent.denominator != 1 or abs(exponent) > _MAX_POWER:
        raise _OutsideExactFragment("Exponent must be a bounded literal integer for exact comparison.")
    if exponent < 0:
        return _Rational(
            _power(a.denominator, -int(exponent)), _power(a.numerator, -int(exponent)),
            constraints | _nonzero(a.numerator),
        )
    return _Rational(_power(a.numerator, int(exponent)), _power(a.denominator, int(exponent)), constraints)


@dataclass(frozen=True)
class RecoveryResult:
    status: Literal["confirmed", "different", "unknown"]
    reason: str


def symbolic_recovery(candidate: Expression | None, target: Expression) -> RecoveryResult:
    """Compare exact bounded rational functions and explicit nonzero conditions."""
    if candidate is None:
        return RecoveryResult("unknown", "Candidate expression is missing.")
    try:
        a, b = _exact(candidate), _exact(target)
        equal = _product(a.numerator, b.denominator) == _product(b.numerator, a.denominator)
    except _OutsideExactFragment as exc:
        return RecoveryResult("unknown", str(exc))
    if not equal:
        return RecoveryResult("different", "Exact cross-products differ on the common rational domain.")
    if a.restrictions != b.restrictions:
        return RecoveryResult("unknown", "Values agree on the common domain but domain equality is unproven.")
    return RecoveryResult("confirmed", "Exact rational values and recorded nonzero conditions agree.")
