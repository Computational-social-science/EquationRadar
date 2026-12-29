"""Build a restricted model-facing payload for a declared leakage-control tier."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Literal

Tier = Literal["A", "B", "C"]


@dataclass(frozen=True)
class MaskedTrial:
    """Features and disclosed context, with a separate evaluator-only name mapping."""

    tier: Tier
    columns: tuple[tuple[str, tuple[float, ...]], ...]
    units: tuple[tuple[str, str], ...]
    context: str | None
    variable_map: tuple[tuple[str, str], ...] = field(repr=False)

    @property
    def variable_names(self) -> tuple[str, ...]:
        return tuple(name for name, _ in self.columns)

    def as_payload(self) -> dict[str, object]:
        """Serialize only the approved public fields."""
        payload: dict[str, object] = {
            "features": {name: list(values) for name, values in self.columns},
        }
        if self.tier in {"A", "B"}:
            payload["units"] = dict(self.units)
        if self.tier == "A" and self.context is not None:
            payload["context"] = self.context
        return payload


def _column(values: Iterable[float]) -> tuple[float, ...]:
    result = []
    for value in values:
        if isinstance(value, (bool, str, bytes)) or value is None:
            raise ValueError("Feature columns must contain finite real numbers.")
        try:
            number = float(value)
        except (ArithmeticError, ValueError, TypeError) as exc:
            raise ValueError("Feature columns must contain finite real numbers.") from exc
        if not math.isfinite(number):
            raise ValueError("Feature columns must contain finite real numbers.")
        result.append(number)
    return tuple(result)


def make_trial(
    tier: Tier,
    features: Mapping[str, Iterable[float]],
    *,
    units: Mapping[str, str] | None = None,
    context: str | None = None,
) -> MaskedTrial:
    """Disclose original context in A, aliased units in B and only aliased values in C."""
    if tier not in {"A", "B", "C"}:
        raise ValueError("Expected leakage-control tier A, B or C.")
    if not features or any(not isinstance(name, str) or not name.strip() for name in features):
        raise ValueError("Expected explicit named feature columns.")
    aliases = tuple((name, name if tier == "A" else f"x{i}") for i, name in enumerate(features))
    columns = tuple((alias, _column(features[name])) for name, alias in aliases)
    lengths = {len(values) for _, values in columns}
    if len(lengths) != 1 or lengths == {0}:
        raise ValueError("Feature columns must have equal, positive row counts.")
    public_units: tuple[tuple[str, str], ...] = ()
    if tier in {"A", "B"} and units is not None:
        selected = [(alias, units[name]) for name, alias in aliases if name in units]
        if any(not isinstance(unit, str) for _, unit in selected):
            raise ValueError("Disclosed units must be strings.")
        public_units = tuple(selected)
    if tier == "A" and context is not None and not isinstance(context, str):
        raise ValueError("Disclosed context must be text.")
    return MaskedTrial(tier, columns, public_units, context if tier == "A" else None, aliases)
