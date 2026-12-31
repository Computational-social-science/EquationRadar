"""Independent AMI NXT reference for lexical entries and meeting orders."""

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from heapq import merge
from operator import itemgetter
import re
import unicodedata
from xml.parsers import expat


_NITE = "http://nite.sourceforge.net/ "
_WORD_TAGS = {"w", "disfmarker", "vocalsound", "gap", "transformerror"}
_POINTER = re.compile(r"id\(([^()]+)\)(?:\.\.id\(([^()]+)\))?")
_PIECE = re.compile(r"B(?:[BM]|A(?=B))*")
Entry = tuple[Decimal, str, int, int, int, Decimal, str]


@dataclass
class _Element:
    tag: str
    attrs: dict[str, str]
    text: list[str] = field(default_factory=list)
    children: list["_Element"] = field(default_factory=list)


def _read_elements(xml: bytes, label: str) -> list[_Element]:
    parser = expat.ParserCreate(namespace_separator=" ")
    stack: list[_Element] = []
    root: list[_Element] = []

    def start(tag: str, attrs: dict[str, str]) -> None:
        element = _Element(tag, attrs)
        siblings = stack[-1].children if stack else root
        siblings.append(element)
        stack.append(element)

    def end(tag: str) -> None:
        stack.pop()

    def character_data(data: str) -> None:
        stack[-1].text.append(data)

    def reject_doctype(*unused: object) -> None:
        raise ValueError(f"{label}: unexpected DOCTYPE")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = character_data
    parser.StartDoctypeDeclHandler = reject_doctype
    try:
        parser.Parse(xml, True)
    except (expat.ExpatError, LookupError) as exc:
        raise ValueError(f"{label}: invalid XML: {exc}") from exc

    document = root[0]
    if document.tag != _NITE + "root" or "".join(document.text).strip():
        raise ValueError(f"{label}: expected a NITE root with element children")
    return document.children


def _element_indices(elements: list[_Element], label: str) -> dict[str, int]:
    indices: dict[str, int] = {}
    for index, element in enumerate(elements):
        element_id = element.attrs.get(_NITE + "id")
        if not element_id or element_id in indices:
            raise ValueError(f"{label}: missing or duplicate NITE ID at element {index}")
        indices[element_id] = index
    return indices


def _segment_link(segment: _Element) -> str:
    if segment.tag != "segment" or len(segment.children) != 1 or "".join(segment.text).strip():
        raise ValueError("expected a segment containing exactly one child pointer")
    link = segment.children[0]
    if link.tag != _NITE + "child" or link.children or "".join(link.text).strip():
        raise ValueError("expected an empty NITE child pointer")
    return link.attrs.get("href", "")


def _linked_range(href: str, stem: str, word_indices: dict[str, int]) -> range:
    filename, _, fragment = href.partition("#")
    endpoints = _POINTER.fullmatch(fragment)
    if filename != f"{stem}.words.xml" or endpoints is None:
        raise ValueError(f"invalid word pointer {href!r} for {stem}")
    first, final = endpoints.groups()
    try:
        start = word_indices[first]
        stop = word_indices[final if final is not None else first]
    except KeyError as exc:
        raise ValueError(f"unknown word ID in pointer {href!r}") from exc
    if stop < start:
        raise ValueError(f"backwards word range in pointer {href!r}")
    return range(start, stop + 1)


def _finite_time(element: _Element, attribute: str) -> Decimal:
    element_id = element.attrs[_NITE + "id"]
    error = f"{element_id}: missing or invalid {attribute}"
    try:
        value = Decimal(element.attrs[attribute])
    except (InvalidOperation, KeyError) as exc:
        raise ValueError(error) from exc
    if not value.is_finite():
        raise ValueError(error)
    return value


def _symbol(character: str) -> str:
    category = unicodedata.category(character)
    if category.startswith("L") or category == "Nd":
        return "B"
    if category.startswith("M"):
        return "M"
    if character in "'’":
        return "A"
    return "-"


def _pieces(text: str) -> tuple[str, ...]:
    normalized = unicodedata.normalize("NFC", text)
    symbols = "".join(map(_symbol, normalized))
    return tuple(normalized[match.start():match.end()] for match in _PIECE.finditer(symbols))


def _is_lexical(element: _Element) -> bool:
    return element.tag == "w" and all(
        element.attrs.get(flag) != "true" for flag in ("punc", "trunc")
    )


def _segment_owners(
    segments: list[_Element], stem: str, word_indices: dict[str, int]
) -> dict[int, tuple[int, Decimal]]:
    owners: dict[int, tuple[int, Decimal]] = {}
    for segment_index, segment in enumerate(segments):
        segment_start = _finite_time(segment, "transcriber_start")
        linked = _linked_range(_segment_link(segment), stem, word_indices)
        for word_index in linked:
            if word_index in owners:
                raise ValueError(f"{stem}: overlapping segment pointers at element {word_index}")
            owners[word_index] = (segment_index, segment_start)
    return owners


def parse_channel(stem: str, words_xml: bytes, segments_xml: bytes) -> tuple[Entry, ...]:
    """Resolve channel pointers and return lexical pieces in source XML order."""
    meeting, _, agent = stem.rpartition(".")
    if not meeting or not re.fullmatch("[A-Z]", agent):
        raise ValueError(f"invalid AMI channel stem {stem!r}")

    words = _read_elements(words_xml, f"{stem}.words")
    segments = _read_elements(segments_xml, f"{stem}.segments")
    if any(word.tag not in _WORD_TAGS or word.children for word in words):
        raise ValueError(f"{stem}: unexpected word-stream element")
    word_indices = _element_indices(words, f"{stem}.words")
    _element_indices(segments, f"{stem}.segments")
    owners = _segment_owners(segments, stem, word_indices)

    entries: list[Entry] = []
    for word_index, word in enumerate(words):
        if word_index not in owners or not _is_lexical(word):
            continue
        word_start = _finite_time(word, "starttime")
        segment_index, segment_start = owners[word_index]
        for piece_index, piece in enumerate(_pieces("".join(word.text))):
            entries.append(
                (word_start, agent, word_index, piece_index, segment_index, segment_start, piece)
            )
    return tuple(entries)


def _reverse_tie_key(entry: Entry) -> tuple[Decimal, int, int, int]:
    return entry[0], -ord(entry[1]), entry[2], entry[3]


def ordered(entries, order: str = "word") -> tuple[Entry, ...]:
    """Merge channels according to one of three declared meeting orders."""
    keys = {
        "word": itemgetter(0, 1, 2, 3),
        "reverse_tie": _reverse_tie_key,
        "segment": itemgetter(5, 1, 4, 2, 3),
    }
    if order not in keys:
        raise ValueError(f"unknown meeting order {order!r}")
    key = keys[order]
    channels = defaultdict(list)
    for entry in entries:
        channels[entry[1]].append(entry)
    sorted_channels = [sorted(channel, key=key) for channel in channels.values()]
    return tuple(merge(*sorted_channels, key=key))
