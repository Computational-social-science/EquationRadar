"""Refine the frozen adjacent-pair comparison by CHAT media boundaries."""

from __future__ import annotations

from collections import Counter
from itertools import pairwise
import math

from .sbc_words import (
    SBCRecording, _AUDIT_FIELDS, _MEDIA, _clean_tier, _field_words, _main_tiers,
    _parse_recording,
)
from .word_order import adjacent_expectations


_ATOMS = ("inside", "moved", "same", "change")


def _retained_words(body: str, audit: Counter[str]) -> list[str]:
    if "\x15" in body:
        raise ValueError("Invalid or unterminated CHAT media mark")
    return [word for field in _clean_tier(body, audit).split()
            for word in _field_words(field, audit)]


def _timestamp_key(digits: str) -> tuple[int, str]:
    magnitude = digits.lstrip("0")
    return len(magnitude), magnitude


def _tier_segments(body: str, audit: Counter[str]) -> tuple[list[str], list[int]]:
    words: list[str] = []
    segments: list[int] = []
    offset = 0
    for segment, mark in enumerate(_MEDIA.finditer(body)):
        start, end = mark[0][1:-1].split("_")
        if _timestamp_key(start) > _timestamp_key(end):
            raise ValueError("CHAT media mark ends before it starts")
        tokens = _retained_words(body[offset:mark.start()], audit)
        words.extend(tokens)
        segments.extend([segment] * len(tokens))
        audit["media_marks"] += 1
        offset = mark.end()
    if _retained_words(body[offset:], audit):
        raise ValueError("Retained CHAT word outside a marked segment")
    return words, segments


def _recording_segments(record: SBCRecording, raw: bytes) -> list[int]:
    # Use a fixed label so even errors from the frozen reader contain no source ID.
    replay = _parse_recording("CHAT recording", raw)
    if (replay.words, replay.speakers, replay.units, replay.audit) != (
        record.words, record.speakers, record.units, record.audit
    ):
        raise ValueError("CHAT input differs from the frozen recording")

    lines = raw.decode("utf-8-sig").splitlines()
    audit = Counter(dict.fromkeys(_AUDIT_FIELDS, 0))
    by_speaker: dict[str, int] = {}
    segments: list[int] = []
    for unit, (label, body) in enumerate(_main_tiers(lines[lines.index("@Begin") + 1:-1], audit)):
        speaker = by_speaker.setdefault(label, len(by_speaker))
        tokens, tier_segments = _tier_segments(body, audit)
        start = len(segments)
        count = len(tokens)
        stop = start + count
        if (tuple(tokens), (speaker,) * count, (unit,) * count) != (
            record.words[start:stop], record.speakers[start:stop], record.units[start:stop]
        ):
            raise ValueError("Timed segments differ from the frozen recording")
        segments.extend(tier_segments)
        audit["main_tiers"] += 1
        audit["empty_main_tiers"] += int(count == 0)
    if len(segments) != len(record.words) or dict(audit) != record.audit:
        raise ValueError("Timed segments do not cover the frozen recording")
    return segments


def _atom(units: tuple[int, int], speakers: tuple[int, int], segments: tuple[int, int]) -> str:
    if units[0] == units[1]:
        return "inside" if segments[0] == segments[1] else "moved"
    return "same" if speakers[0] == speakers[1] else "change"


def partition(record: SBCRecording, raw: bytes) -> dict[str, dict[str, int | float]]:
    """Return additive lag-one counts by boundary, using the original M1 match probabilities."""
    segments = _recording_segments(record, raw)
    observed = dict.fromkeys(_ATOMS, 0)
    probabilities: dict[str, list[float]] = {atom: [] for atom in _ATOMS}
    pairs = zip(
        pairwise(record.words), pairwise(record.units), pairwise(record.speakers),
        pairwise(segments), adjacent_expectations(record.words), strict=True,
    )
    for (left, right), units, speakers, timed, probability in pairs:
        atom = _atom(units, speakers, timed)
        observed[atom] += int(left == right)
        probabilities[atom].append(float(probability))
    return {
        atom: {
            "opportunities": len(probabilities[atom]),
            "observed_count": observed[atom],
            "m1_expected_count": math.fsum(probabilities[atom]),
        }
        for atom in _ATOMS
    }
