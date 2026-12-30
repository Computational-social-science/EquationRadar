"""Read the frozen CABank SBCSAE release into a private spoken word view."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
import hashlib
from itertools import chain
from pathlib import Path
import re
import unicodedata
from zipfile import BadZipFile, ZipFile, ZipInfo


SBC_ARCHIVE_SHA256 = "7a3c062fee41ad802cacf8dc3f87e4105530f474662fecd810b62178d484e30a"
_RECORDINGS = tuple(f"SBC{number:03d}" for number in range(1, 61))
_MEMBER_NAMES = {f"SBCSAE/{recording}.cha": recording for recording in _RECORDINGS}
_MEMBER_PATTERN = re.compile(r"SBCSAE/SBC[0-9]+\.cha", re.IGNORECASE)
_MAIN = re.compile(r"\*([A-Za-z0-9_]+):[ \t]+(.*)")
_DEPENDENT = re.compile(r"%[A-Za-z0-9_]+:[ \t]+")
_HEADER = re.compile(r"@[A-Za-z][A-Za-z0-9 -]*(?=[:\t]|$)")
_MEDIA = re.compile(r"\x15[0-9]+_[0-9]+\x15")
_BRACKET = re.compile(r"\[[^\[\]]*\]")
_GROUP = re.compile(r"[^\s()]*\([^()]*\)[^\s()]*")
_OVERLAP = re.compile(r"[⌈⌉⌊⌋][0-9]*")
_LENGTH = re.compile(r":+")
_APOSTROPHES = {"'", "’"}
_SEPARATORS = frozenset(".,!?;:\"“”_-–—…")
_CHAT_PLACEHOLDERS = frozenset({"xxx", "yyy", "www"})
_AUDIT_FIELDS = (
    "main_tiers", "main_continuations", "empty_main_tiers",
    "media_marks", "bracket_annotations", "overlap_marks",
    "scope_delimiters", "parenthesized_fields", "prosodic_lengths",
    "event_codes", "fragment_fields", "placeholder_fields", "opaque_fields",
)


@dataclass(frozen=True)
class SBCRecording:
    """Aligned private word, local speaker-index and main-tier-index tuples."""

    recording: str
    words: tuple[str, ...] = field(repr=False)
    speakers: tuple[int, ...] = field(repr=False)
    units: tuple[int, ...] = field(repr=False)
    audit: dict[str, int]


def _members(archive: ZipFile) -> dict[str, ZipInfo]:
    members = {}
    for info in archive.infolist():
        name = info.filename
        if not _MEMBER_PATTERN.fullmatch(name):
            continue
        if name not in _MEMBER_NAMES or name in members:
            raise ValueError("Unexpected or duplicate SBCSAE recording member")
        members[name] = info
    if members.keys() != _MEMBER_NAMES.keys():
        raise ValueError("SBCSAE archive is missing an expected recording member")
    return members


def _remove(pattern: re.Pattern[str], body: str, replacement: str,
            audit: Counter[str], key: str) -> str:
    clean, count = pattern.subn(replacement, body)
    audit[key] += count
    return clean


def _clean_tier(body: str, audit: Counter[str]) -> str:
    body = _remove(_MEDIA, body, " ", audit, "media_marks")
    body = _remove(_BRACKET, body, " ", audit, "bracket_annotations")
    body = _remove(_GROUP, body, " ", audit, "parenthesized_fields")
    if any(mark in body for mark in "\x15[]()"):
        raise ValueError("Malformed opaque annotation")
    body = _remove(_OVERLAP, body, "", audit, "overlap_marks")
    audit["scope_delimiters"] += body.count("<") + body.count(">")
    return body.replace("<", " ").replace(">", " ")


def _word_spans(text: str, categories: list[str]) -> Iterator[str]:
    start = None
    for index, category in enumerate(categories):
        if category.startswith("L") or category == "Nd":
            if start is None:
                start = index
        elif start is not None:
            if category.startswith("M"):
                continue
            if text[index] in _APOSTROPHES and index + 1 < len(categories):
                following = categories[index + 1]
                if following.startswith("L") or following == "Nd":
                    continue
            yield text[start:index]
            start = None
    if start is not None:
        yield text[start:]


def _field_words(text: str, audit: Counter[str]) -> Iterator[str]:
    text = text.strip("\"“”")
    if text.startswith(("&+", "&~")):
        audit["fragment_fields"] += 1
        return
    if text.startswith(("&", "+")):
        audit["event_codes"] += 1
        return
    if text.rstrip(".,!?;:…").endswith(("-", "–", "—")):
        audit["fragment_fields"] += 1
        return
    def trim_length(match: re.Match[str]) -> str:
        index = match.start()
        if index and unicodedata.category(text[index - 1]).startswith(("L", "M")):
            audit["prosodic_lengths"] += 1
            return ""
        return match[0]

    text = unicodedata.normalize("NFC", _LENGTH.sub(trim_length, text))
    categories = [unicodedata.category(char) for char in text]
    if any(not (category.startswith(("L", "M")) or category == "Nd"
                or char in _SEPARATORS or char in _APOSTROPHES)
           for char, category in zip(text, categories)):
        audit["opaque_fields"] += 1
        return
    for word in _word_spans(text, categories):
        if word in _CHAT_PLACEHOLDERS or not word.strip("X"):
            audit["placeholder_fields"] += 1
        else:
            yield word


def _main_tiers(lines: list[str], audit: Counter[str]) -> Iterator[tuple[str, str]]:
    speaker, parts = None, []
    other_tier = False
    for line in chain(lines, ("",)):
        if line.startswith((" ", "\t")):
            if speaker is not None:
                parts.append(line)
                audit["main_continuations"] += 1
            elif not other_tier:
                raise ValueError("Orphan CHAT continuation")
            continue
        if speaker is not None:
            yield speaker, " ".join(parts)
            speaker, parts = None, []
        other_tier = False
        if line.startswith("*"):
            match = _MAIN.fullmatch(line)
            if not match:
                raise ValueError("Malformed CHAT main tier")
            speaker, body = match.groups()
            parts.append(body)
        elif _HEADER.match(line) or _DEPENDENT.match(line):
            other_tier = True
        elif line:
            raise ValueError("Unrecognized CHAT tier")


def _parse_recording(recording: str, raw: bytes) -> SBCRecording:
    try:
        lines = raw.decode("utf-8-sig").splitlines()
    except UnicodeDecodeError:
        raise ValueError(f"{recording}: invalid UTF-8") from None
    if lines.count("@Begin") != 1 or lines.count("@End") != 1 or lines[-1] != "@End":
        raise ValueError(f"{recording}: malformed CHAT envelope")
    begin = lines.index("@Begin")
    if any(line and not _HEADER.match(line) for line in lines[:begin]):
        raise ValueError(f"{recording}: unexpected material before @Begin")

    audit = Counter(dict.fromkeys(_AUDIT_FIELDS, 0))
    words: list[str] = []
    speakers: list[int] = []
    units: list[int] = []
    by_speaker: dict[str, int] = {}
    try:
        for unit, (label, body) in enumerate(_main_tiers(lines[begin + 1:-1], audit)):
            speaker = by_speaker.setdefault(label, len(by_speaker))
            tokens = [word for text in _clean_tier(body, audit).split()
                      for word in _field_words(text, audit)]
            count = len(tokens)
            words.extend(tokens)
            speakers.extend([speaker] * count)
            units.extend([unit] * count)
            audit["main_tiers"] += 1
            audit["empty_main_tiers"] += int(count == 0)
    except ValueError as exc:
        raise ValueError(f"{recording}: {exc}") from None
    if not audit["main_tiers"]:
        raise ValueError(f"{recording}: missing CHAT main tiers")
    return SBCRecording(recording, tuple(words), tuple(speakers), tuple(units), dict(audit))


def read_corpus(path: str | Path) -> Iterator[SBCRecording]:
    """Verify and stream SBC001 through SBC060 without extracting archive members."""

    with Path(path).open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != SBC_ARCHIVE_SHA256:
            raise ValueError("SBCSAE archive SHA-256 does not match the frozen edition")
        source.seek(0)
        try:
            with ZipFile(source) as archive:
                members = _members(archive)
                for name, recording in _MEMBER_NAMES.items():
                    yield _parse_recording(recording, archive.read(members[name]))
        except BadZipFile:
            raise ValueError("Invalid SBCSAE ZIP file or recording member CRC") from None
