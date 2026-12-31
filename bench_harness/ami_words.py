"""Read AMI NXT word and segment streams for one meeting channel."""

from decimal import Decimal, InvalidOperation
import re
from typing import Iterable
import unicodedata
from xml.etree import ElementTree as ET

from .sbc_words import _word_spans


_NITE = "{http://nite.sourceforge.net/}"
_ID = f"{_NITE}id"
_HREF = re.compile(r"([^#]+)#id\(([^()]+)\)(?:\.\.id\(([^()]+)\))?")
_WORD_STREAM_TAGS = {"w", "disfmarker", "vocalsound", "gap", "transformerror"}
_AUDIT_KEYS = (
    "elements", "words", "punct", "truncated", "unlinked", "empty",
    "pieces", "segments", "reversed_segments", "reversed_words",
)

Entry = tuple[Decimal, str, int, int, int, Decimal, str]
SegmentLink = tuple[int, Decimal]


def _stream(xml: bytes, label: str) -> list[ET.Element]:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        raise ValueError(f"Malformed AMI {label} XML") from None
    if root.tag != f"{_NITE}root":
        raise ValueError(f"Expected a NITE root in the AMI {label} stream")
    return list(root)


def _time(element: ET.Element, field: str) -> Decimal | None:
    raw = element.get(field)
    if raw is None:
        return None
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"Invalid AMI {field}") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"Invalid AMI {field}")
    return value


def _word_indices(words: list[ET.Element]) -> dict[str, int]:
    indices: dict[str, int] = {}
    for index, element in enumerate(words):
        if element.tag not in _WORD_STREAM_TAGS:
            raise ValueError("Unexpected element in the AMI word stream")
        element_id = element.get(_ID)
        if not element_id or element_id in indices:
            raise ValueError("Missing or duplicate AMI word-stream ID")
        indices[element_id] = index
    return indices


def _segment_bounds(
    segment: ET.Element, stream: str, word_indices: dict[str, int]
) -> tuple[int, int]:
    if segment.tag != "segment" or len(segment) != 1 or segment[0].tag != f"{_NITE}child":
        raise ValueError("Expected one NITE child pointer per AMI segment")
    match = _HREF.fullmatch(segment[0].get("href", ""))
    if match is None:
        raise ValueError("Malformed AMI segment pointer")
    filename, first_id, last_id = match.groups()
    if filename != stream:
        raise ValueError("AMI segment pointer names the wrong word stream")
    try:
        first = word_indices[first_id]
        last = word_indices[last_id if last_id is not None else first_id]
    except KeyError:
        raise ValueError("Unknown AMI segment pointer target") from None
    if first > last:
        raise ValueError("Reversed AMI segment pointer range")
    return first, last


def _segment_links(
    stem: str, words: list[ET.Element], segments: list[ET.Element], audit: dict[str, int]
) -> list[SegmentLink | None]:
    word_indices = _word_indices(words)
    links: list[SegmentLink | None] = [None] * len(words)
    for segment_index, segment in enumerate(segments):
        first, last = _segment_bounds(segment, f"{stem}.words.xml", word_indices)
        start = _time(segment, "transcriber_start")
        end = _time(segment, "transcriber_end")
        if start is None or end is None:
            raise ValueError("Missing AMI segment time")
        audit["reversed_segments"] += int(end < start)
        for word_index in range(first, last + 1):
            if links[word_index] is not None:
                raise ValueError("Overlapping AMI segment pointers")
            links[word_index] = (segment_index, start)
    return links


def _timed_word(
    element: ET.Element, link: SegmentLink | None, audit: dict[str, int]
) -> Decimal | None:
    if element.tag != "w":
        return None
    audit["words"] += 1
    start = _time(element, "starttime")
    end = _time(element, "endtime")
    if element.get("punc") == "true":
        audit["punct"] += 1
        return None

    if start is not None and end is not None:
        audit["reversed_words"] += int(end < start)
    truncated = element.get("trunc") == "true"
    audit["truncated"] += int(truncated)
    audit["unlinked"] += int(link is None)
    if link is None or truncated:
        return None
    if start is None or end is None:
        raise ValueError("Missing time for a linked AMI word")
    return start


def parse_channel(
    stem: str, words_xml: bytes, segments_xml: bytes
) -> tuple[tuple[Entry, ...], dict[str, int]]:
    """Return word pieces in XML order and counts of source elements and exclusions."""
    _, separator, agent = stem.rpartition(".")
    if not separator or re.fullmatch(r"[A-Z]", agent) is None:
        raise ValueError("Expected an AMI channel stem ending in one uppercase agent letter")
    words = _stream(words_xml, "word")
    segments = _stream(segments_xml, "segment")
    audit = dict.fromkeys(_AUDIT_KEYS, 0)
    audit["elements"] = len(words)
    audit["segments"] = len(segments)
    links = _segment_links(stem, words, segments, audit)

    entries: list[Entry] = []
    for source_index, (element, link) in enumerate(zip(words, links, strict=True)):
        start = _timed_word(element, link, audit)
        if start is None or link is None:
            continue
        text = unicodedata.normalize("NFC", element.text or "")
        categories = [unicodedata.category(char) for char in text]
        pieces = tuple(_word_spans(text, categories))
        audit["empty"] += int(not pieces)
        segment_index, segment_start = link
        for piece_index, piece in enumerate(pieces):
            entries.append((start, agent, source_index, piece_index, segment_index, segment_start, piece))
    audit["pieces"] = len(entries)
    return tuple(entries), audit


def ordered(entries: Iterable[Entry], order: str = "word") -> tuple[Entry, ...]:
    """Order meeting-wide entries by word start or by transcriber segment start."""
    if order == "word":
        return tuple(sorted(entries, key=lambda item: item[:4]))
    if order == "reverse_tie":
        return tuple(sorted(entries, key=lambda item: (item[0], -ord(item[1]), item[2], item[3])))
    if order == "segment":
        return tuple(sorted(entries, key=lambda item: (item[5], item[1], item[4], item[2], item[3])))
    raise ValueError("Unknown AMI ordering")
