"""Full-interval scalar identity judge for a bounded exact rational fragment."""

from __future__ import annotations

from fractions import Fraction
import re

from .metrics import (
    Expression,
    ExpressionError,
    _OutsideExactFragment,
    _exact,
    _product,
    parse_expression,
)


_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]([+-]?[0-9]+))?\Z")
_RATIO = re.compile(r"[+-]?[0-9]+/[0-9]+\Z")


def _coefficients(terms: dict[tuple[str, ...], Fraction]) -> list[Fraction]:
    result = [Fraction(0)] * (max(map(len, terms), default=-1) + 1)
    for monomial, coefficient in terms.items():
        result[len(monomial)] = coefficient
    return result


def _remainder(dividend: list[Fraction], divisor: list[Fraction]) -> list[Fraction]:
    remaining = dividend.copy()
    while len(remaining) >= len(divisor):
        offset = len(remaining) - len(divisor)
        ratio = remaining[-1] / divisor[-1]
        for i, coefficient in enumerate(divisor):
            remaining[offset + i] -= ratio * coefficient
        while remaining and not remaining[-1]:
            remaining.pop()
        if any(max(c.numerator.bit_length(), c.denominator.bit_length()) > 16384 for c in remaining):
            raise _OutsideExactFragment("Exact root isolation exceeded its coefficient bound.")
    return remaining


def _gcd(left: list[Fraction], right: list[Fraction]) -> list[Fraction]:
    while right:
        left, right = right, _remainder(left, right)
    return left


def _quotient(dividend: list[Fraction], divisor: list[Fraction]) -> list[Fraction]:
    remaining = dividend.copy()
    quotient = [Fraction(0)] * (len(remaining) - len(divisor) + 1)
    for offset in reversed(range(len(quotient))):
        ratio = remaining[offset + len(divisor) - 1] / divisor[-1]
        quotient[offset] = ratio
        for i, coefficient in enumerate(divisor):
            remaining[offset + i] -= ratio * coefficient
    return quotient


def _value(poly: list[Fraction], point: Fraction) -> Fraction:
    result = Fraction(0)
    for coefficient in reversed(poly):
        result = result * point + coefficient
    return result


def _variations(chain: list[list[Fraction]], point: Fraction) -> int:
    signs = [value > 0 for p in chain if (value := _value(p, point))]
    return sum(a != b for a, b in zip(signs, signs[1:]))


def _root_in_band(poly: list[Fraction], band: tuple[Fraction, Fraction]) -> bool:
    """Use Sturm's theorem with an explicit closed-endpoint check."""
    if len(poly) <= 1:
        return not poly
    low, high = band
    if not _value(poly, low) or not _value(poly, high):
        return True
    chain = [poly, [i * poly[i] for i in range(1, len(poly))]]
    while remainder := _remainder(chain[-2], chain[-1]):
        chain.append([-coefficient for coefficient in remainder])
    return _variations(chain, low) != _variations(chain, high)


def rational_value(expression: Expression, x: Fraction) -> Fraction:
    """Evaluate sealed reference points with exact arithmetic."""
    form = _exact(expression)
    if any(not _value(_coefficients(dict(c)), x) for c in form.restrictions):
        raise ValueError("Reference is undefined at a sealed evaluation point.")
    return _value(_coefficients(form.numerator), x) / _value(_coefficients(form.denominator), x)


def _defined(form, band: tuple[Fraction, Fraction]) -> bool:
    return not any(_root_in_band(_coefficients(dict(c)), band) for c in form.restrictions)


def judge_parsed(candidate: Expression, reference: Expression, band: tuple[Fraction, Fraction]) -> str:
    """Judge identity and totality on one declared closed interval."""
    try:
        target = _exact(reference)
        if not _defined(target, band):
            return "unresolved_proof"
    except _OutsideExactFragment:
        return "unresolved_proof"
    try:
        form = _exact(candidate)
        if not _defined(form, band):
            den = _coefficients(form.denominator)
            common = _gcd(_coefficients(form.numerator), den)
            return "divergence" if _root_in_band(_quotient(den, common), band) else "domain_hole"
        equal = _product(form.numerator, target.denominator) == _product(target.numerator, form.denominator)
        return "exact" if equal else "false_equality"
    except _OutsideExactFragment:
        return "unresolved_proof"


def interval(band) -> tuple[Fraction, Fraction]:
    """Convert two finite decimal endpoints to an exact nondegenerate interval."""
    if not isinstance(band, (list, tuple)) or len(band) != 2:
        raise ValueError("Expected a pair of band endpoints.")
    low, high = map(decimal_fraction, band)
    if low >= high:
        raise ValueError("Expected an increasing nondegenerate band.")
    return low, high


def decimal_fraction(value) -> Fraction:
    if type(value) not in (int, float, str) or len(str(value)) > 64:
        raise ValueError("Expected a bounded decimal or rational number.")
    literal = str(value)
    decimal = _DECIMAL.fullmatch(literal)
    if decimal is None and not _RATIO.fullmatch(literal):
        raise ValueError("Expected a finite decimal or rational number.")
    if decimal and decimal[1] is not None and abs(int(decimal[1])) > 128:
        raise ValueError("Number exceeds its exponent bound.")
    try:
        number = Fraction(literal)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("Expected a finite decimal or rational number.") from exc
    if max(number.numerator.bit_length(), number.denominator.bit_length()) > 256:
        raise ValueError("Number exceeds its bit bound.")
    return number


def judge_formula(candidate: str, reference: str, band, *, variable: str = "x") -> str:
    """Parse one formula pair and return a full-band verdict."""
    bounds = interval(band)
    try:
        target = parse_expression(reference, [variable])
    except ExpressionError as exc:
        raise ValueError("Invalid independent reference formula.") from exc
    try:
        parsed = parse_expression(candidate, [variable])
    except ExpressionError:
        return "syntax_error"
    return judge_parsed(parsed, target, bounds)
