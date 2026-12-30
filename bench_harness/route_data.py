"""CSV intake and replayable, group-disjoint splits for the routing CLI."""

from __future__ import annotations

import csv
import hashlib
import io
import math
import random
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Table:
    """Original CSV fields and the digest of the exact bytes read."""

    header: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    sha256: str

    def columns(self, names: tuple[str, ...]) -> tuple[int, ...]:
        missing = set(names) - set(self.header)
        if missing:
            raise ValueError(f"Missing CSV columns: {', '.join(sorted(missing))}.")
        return tuple(self.header.index(name) for name in names)


def read_csv(path: Path) -> Table:
    data = path.read_bytes()
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = tuple(next(reader, ()))
    if not header or any(not name.strip() for name in header) or len(set(header)) != len(header):
        raise ValueError("CSV requires distinct, nonempty column names.")
    rows = []
    for row in reader:
        if len(row) != len(header):
            raise ValueError(f"CSV record {len(rows) + 1} has the wrong number of fields.")
        rows.append(tuple(row))
    if not rows:
        raise ValueError("CSV requires at least one data record.")
    return Table(header, tuple(rows), hashlib.sha256(data).hexdigest())


def number(text: str, column: str, row: int) -> float:
    try:
        value = float(text)
        if math.isfinite(value):
            return value
    except ValueError:
        pass
    raise ValueError(f"CSV column {column!r} at data record {row + 1} must be a finite number.")


def feature_vectors(table: Table, features: tuple[str, ...]) -> tuple[tuple[float, ...], ...]:
    indexes = table.columns(features)
    return tuple(
        tuple(number(row[column], name, index) for column, name in zip(indexes, features))
        for index, row in enumerate(table.rows)
    )


GroupKey = str | tuple[float, ...]


@dataclass(frozen=True)
class Group:
    id: int
    key: GroupKey
    rows: tuple[int, ...]


def groups_for(
    table: Table, vectors: tuple[tuple[float, ...], ...], group: str | None,
) -> tuple[Group, ...]:
    explicit = table.columns((group,))[0] if group is not None else None
    rows_by_group: dict[GroupKey, list[int]] = {}
    vector_groups: dict[tuple[float, ...], GroupKey] = {}
    for index, vector in enumerate(vectors):
        key = vector if explicit is None else table.rows[index][explicit]
        if isinstance(key, str) and not key.strip():
            raise ValueError(f"Empty group label at data record {index + 1}.")
        if vector_groups.setdefault(vector, key) != key:
            raise ValueError(f"Repeated feature vector crosses explicit groups at data record {index + 1}.")
        rows_by_group.setdefault(key, []).append(index)
    return tuple(
        Group(i, key, tuple(rows_by_group[key])) for i, key in enumerate(sorted(rows_by_group))
    )


@dataclass(frozen=True)
class Split:
    holdout: tuple[Group, ...]
    validation: tuple[tuple[Group, ...], ...]

    @property
    def development(self) -> tuple[Group, ...]:
        return tuple(sorted((group for fold in self.validation for group in fold), key=lambda g: g.id))

    def training(self, fold: int) -> tuple[Group, ...]:
        excluded = {group.id for group in self.validation[fold]}
        return tuple(group for group in self.development if group.id not in excluded)


def _highest_groups(
    groups: tuple[Group, ...], vectors: tuple[tuple[float, ...], ...], axis: int,
) -> set[int]:
    values = {}
    for group in groups:
        levels = {vectors[row][axis] for row in group.rows}
        if len(levels) != 1:
            raise ValueError("A high-value holdout requires a single axis value per group.")
        values[group.id] = levels.pop()
    levels = sorted(set(values.values()))
    highest = set(levels[-math.ceil(len(levels) / 5):])
    return {group_id for group_id, value in values.items() if value in highest}


def split_groups(
    groups: tuple[Group, ...], vectors: tuple[tuple[float, ...], ...],
    axis: int | None, folds: int, seed: int,
) -> Split:
    shuffled = list(groups)
    if axis is None:
        random.Random(seed).shuffle(shuffled)
        held_ids = {group.id for group in shuffled[:math.ceil(len(shuffled) / 5)]}
    else:
        held_ids = _highest_groups(groups, vectors, axis)
    development = [group for group in groups if group.id not in held_ids]
    if folds > len(development):
        raise ValueError("Fold count exceeds the number of development groups.")
    random.Random(seed).shuffle(development)
    validation = tuple(tuple(development[fold::folds]) for fold in range(folds))
    if any(not fold or len(development) - len(fold) < 2 for fold in validation):
        raise ValueError("Each fold requires validation groups and at least two training groups.")
    return Split(tuple(group for group in groups if group.id in held_ids), validation)
