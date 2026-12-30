"""Independent Decimal verification of boundary bounds and recording omissions."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Context, Decimal, localcontext

from bench_harness.sbc_words import SBCRecording
from scripts.boundary_reference import reference_partition
from scripts.uncertain_reference import reference_unknown


_PRECISION = 50
_ERROR_LIMIT = Decimal("1e-8")


@dataclass(frozen=True)
class _Vector:
    pairs: int
    total: Decimal
    tier: Decimal
    lower: Decimal
    upper: Decimal
    inside: int
    moved: int


def reference_vector(record: SBCRecording, raw: bytes, *, affected: bool) -> _Vector:
    """Reduce one independently verified recording to its additive witnesses."""
    with localcontext(Context(prec=_PRECISION)):
        if affected:
            cells = reference_unknown(record, precision=_PRECISION)
            within = ("miss", "hit")
        else:
            cells = reference_partition(record, raw, precision=_PRECISION)
            within = ("inside", "moved")
        residual = {atom: cell["observed_count"] - cell["m1_expected_count"]
                    for atom, cell in cells.items()}
        pairs = sum(cell["opportunities"] for cell in cells.values())
        total = sum(residual.values(), Decimal(0))
        tier = sum((residual[atom] for atom in within), Decimal(0))
        if affected:
            return _Vector(pairs, total, tier, residual["miss"], residual["hit"], 0, 0)
        return _Vector(pairs, total, tier, residual["inside"], residual["inside"],
                       cells["inside"]["opportunities"], cells["moved"]["opportunities"])


def _combined(vectors: Sequence[_Vector]) -> _Vector:
    for vector in vectors:
        if not all(value.is_finite() for value in
                   (vector.total, vector.tier, vector.lower, vector.upper)):
            raise ValueError("Nonfinite boundary reference value")
    return _Vector(
        sum(vector.pairs for vector in vectors),
        sum((vector.total for vector in vectors), Decimal(0)),
        sum((vector.tier for vector in vectors), Decimal(0)),
        sum((vector.lower for vector in vectors), Decimal(0)),
        sum((vector.upper for vector in vectors), Decimal(0)),
        sum(vector.inside for vector in vectors),
        sum(vector.moved for vector in vectors),
    )


def _omission_extrema(
    vectors: Sequence[_Vector], combined: _Vector,
) -> dict[str, dict[str, tuple[Decimal, Decimal]]] | None:
    if not vectors or any(
        combined.pairs <= vector.pairs
        or combined.inside <= vector.inside
        or combined.moved <= vector.moved
        for vector in vectors
    ):
        return None

    tier_within, tier_across, segment_low, segment_high, across_low, across_high = (
        [] for _ in range(6)
    )
    for vector in vectors:
        scale = Decimal(10000) / (combined.pairs - vector.pairs)
        total = combined.total - vector.total
        tier = combined.tier - vector.tier
        lower = combined.lower - vector.lower
        upper = combined.upper - vector.upper
        tier_within.append(tier * scale)
        tier_across.append((total - tier) * scale)
        segment_low.append(lower * scale)
        segment_high.append(upper * scale)
        across_low.append((total - upper) * scale)
        across_high.append((total - lower) * scale)

    return {
        "tier": {
            "within": (min(tier_within), max(tier_within)),
            "across": (min(tier_across), max(tier_across)),
        },
        "segment": {
            "within": (min(segment_low), max(segment_high)),
            "across": (min(across_low), max(across_high)),
        },
    }


def _endpoint_error(
    reported: object, expected: tuple[Decimal, Decimal], field: str,
) -> Decimal:
    if not isinstance(reported, (list, tuple)) or len(reported) != 2:
        raise ValueError(f"Expected two endpoints for {field}")
    errors = []
    for actual, target in zip(reported, expected):
        if isinstance(actual, bool) or not isinstance(actual, (int, float, Decimal)):
            raise ValueError(f"Invalid endpoint for {field}")
        number = Decimal(str(actual))
        if not number.is_finite() or not target.is_finite():
            raise ValueError(f"Nonfinite endpoint for {field}")
        error = abs(number - target)
        if error >= _ERROR_LIMIT:
            raise ValueError(f"Endpoint disagrees with the independent reference for {field}")
        errors.append(error)
    return max(errors)


def verify_extrema(
    vectors: Sequence[_Vector], summary: Mapping[str, object],
) -> tuple[float, float]:
    """Verify unscaled bounds and scaled omission endpoints and return maximum errors."""
    with localcontext(Context(prec=_PRECISION)):
        combined = _combined(vectors)
        bound_error = _endpoint_error(
            summary["within_residual_bounds"], (combined.lower, combined.upper),
            "within_residual_bounds",
        )
        expected = _omission_extrema(vectors, combined)
        reported = summary["leave_one_out_per_10000"]
        if expected is None:
            if reported is not None:
                raise ValueError("Omission extrema must be unavailable")
            return float(bound_error), 0.0
        if not isinstance(reported, Mapping):
            raise ValueError("Omission extrema are required")

        omission_errors = []
        for kind, groups in expected.items():
            report_group = reported.get(kind)
            if not isinstance(report_group, Mapping):
                raise ValueError(f"Missing omission extrema for {kind}")
            for group, endpoints in groups.items():
                omission_errors.append(
                    _endpoint_error(report_group.get(group), endpoints, f"{kind}.{group}")
                )
        return float(bound_error), float(max(omission_errors))
