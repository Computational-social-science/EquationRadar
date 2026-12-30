"""Independent aggregate reference for SBC adjacent-pair boundary atoms."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from decimal import Context, Decimal, localcontext
import re
from typing import TypedDict

from bench_harness.sbc_words import SBCRecording, _clean_tier, _field_words


_ATOMS = ("inside", "moved", "same", "change")
_CODE = re.compile(r"[A-Za-z0-9_]+")
_OTHER_TIER = re.compile(r"@[A-Za-z][A-Za-z0-9 -]*(?=[:\t]|$)|%[A-Za-z0-9_]+:[ \t]+")
_MARK = re.compile(r"([0-9]+)_([0-9]+)")


class _AtomTotals(TypedDict):
    opportunities: int
    observed_count: int
    m1_expected_count: Decimal


def _chat_lines(raw: bytes) -> list[str]:
    try:
        lines = raw.decode("utf-8-sig").splitlines()
    except UnicodeDecodeError:
        raise ValueError("Reference input is not valid UTF-8") from None

    if lines.count("@Begin") != 1 or lines.count("@End") != 1 or lines[-1] != "@End":
        raise ValueError("Malformed CHAT envelope")
    begin = lines.index("@Begin")
    if any(line and (not line.startswith("@") or not _OTHER_TIER.match(line))
           for line in lines[:begin]):
        raise ValueError("Unexpected material before CHAT envelope")

    return lines[begin + 1:]


def _physical_tiers(raw: bytes) -> Iterator[tuple[str, str]]:
    label = None
    parts: list[str] = []
    other_tier = False
    for line in _chat_lines(raw):
        if line.startswith((" ", "\t")):
            if label is not None:
                parts.append(line)
            elif not other_tier:
                raise ValueError("Orphan CHAT continuation")
            continue

        if label is not None:
            yield label, " ".join(parts)
            label = None

        other_tier = bool(_OTHER_TIER.match(line))
        if line.startswith("*"):
            code, colon, body = line[1:].partition(":")
            if not colon or not _CODE.fullmatch(code) or not body.startswith((" ", "\t")):
                raise ValueError("Malformed CHAT main tier")
            label = code
            parts = [body.lstrip(" \t")]
        elif line and not other_tier:
            raise ValueError("Unrecognized CHAT tier")


def _tokens(body: str) -> tuple[str, ...]:
    audit: Counter[str] = Counter()
    return tuple(word for field in _clean_tier(body, audit).split()
                 for word in _field_words(field, audit))


def _marked_segments(body: str) -> Iterator[tuple[str, ...]]:
    fields = body.split("\x15")
    if len(fields) % 2 == 0:
        raise ValueError("Unpaired CHAT media delimiter")
    for text, mark in zip(fields[::2], fields[1::2]):
        match = _MARK.fullmatch(mark)
        if match is None:
            raise ValueError("Malformed CHAT media mark")
        start, end = map(int, match.groups())
        if end < start:
            raise ValueError("CHAT media end precedes its start")
        yield _tokens(text)
    if _tokens(fields[-1]):
        raise ValueError("Retained words follow the last mark or have no mark")


def _segment_map(record: SBCRecording, raw: bytes) -> list[int]:
    if len(record.words) != len(record.units) or len(record.words) != len(record.speakers):
        raise ValueError("Frozen word view has misaligned fields")

    by_speaker: dict[str, int] = {}
    segments: list[int] = []
    segment = 0
    tiers = 0
    for unit, (label, body) in enumerate(_physical_tiers(raw)):
        tiers += 1
        speaker = by_speaker.setdefault(label, len(by_speaker))
        for words in _marked_segments(body):
            start = len(segments)
            end = start + len(words)
            if (record.words[start:end] != words
                    or any(value != unit for value in record.units[start:end])
                    or any(value != speaker for value in record.speakers[start:end])):
                raise ValueError("Independent CHAT alignment disagrees with the frozen word view")
            segments.extend([segment] * len(words))
            segment += 1
    if not tiers:
        raise ValueError("Missing CHAT main tiers")
    if len(segments) != len(record.words):
        raise ValueError("Independent CHAT alignment disagrees with the frozen word view")
    return segments


def _atom(record: SBCRecording, segments: list[int], left: int) -> str:
    right = left + 1
    if segments[left] == segments[right]:
        return "inside"
    if record.units[left] == record.units[right]:
        return "moved"
    if record.speakers[left] == record.speakers[right]:
        return "same"
    return "change"


def _schedule(words: tuple[str, ...]) -> list[tuple[int, int | None]]:
    """Record each pre-slot pool size and the copies released on debuts."""
    unseen = Counter(words)
    pool = 0
    schedule = []
    for word in words:
        count = unseen.pop(word, None)
        release = None if count is None else count - 1
        schedule.append((pool, release))
        if release is None:
            if pool < 1:
                raise ValueError("Infeasible M1 free slot")
            pool -= 1
        else:
            pool += release
    if pool:
        raise ValueError("M1 pool did not empty")
    return schedule


def _future_total(schedule: list[tuple[int, int | None]], atoms: list[str], atom: str) -> Decimal:
    # Before each slot the expected future tally is affine in the number
    # of ordered same-type pairs still in the pool. Backward substitution
    # accounts for new pairs at debuts and pair survival at free slots.
    constant = slope = Decimal(0)
    for index in range(len(schedule) - 1, -1, -1):
        pool, release = schedule[index]
        if release is None:
            slope = slope * max(pool - 2, 0) / pool
        else:
            constant += slope * (release * (release - 1))

        if index >= len(atoms) or atoms[index] != atom:
            continue
        next_pool, next_release = schedule[index + 1]
        if next_release is not None:
            continue
        if release is None:
            slope += Decimal(1) / (pool * next_pool)
        else:
            constant += Decimal(release) / next_pool
    return constant


def reference_partition(
    record: SBCRecording, raw: bytes, *, precision: int = 42,
) -> dict[str, _AtomTotals]:
    """Align the frozen words in file order and return only aggregate atom totals."""
    segments = _segment_map(record, raw)
    atoms = [_atom(record, segments, left) for left in range(len(segments) - 1)]
    opportunities = Counter(atoms)
    hits = Counter(atom for index, atom in enumerate(atoms)
                   if record.words[index] == record.words[index + 1])
    schedule = _schedule(record.words)
    with localcontext(Context(prec=precision)):
        return {
            atom: {
                "opportunities": opportunities[atom],
                "observed_count": hits[atom],
                "m1_expected_count": _future_total(schedule, atoms, atom),
            }
            for atom in _ATOMS
        }
