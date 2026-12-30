"""Enforce a single active edition of each cited work."""

import re
import unicodedata
from urllib.parse import urlparse


def normalized(text):
    text = unicodedata.normalize("NFKD", text).casefold()
    return "".join(char for char in text if char.isalnum())


def work_key(row):
    """A conservative match for intake. A changed title needs editorial review."""
    authors = row.get("authors") or []
    title = normalized(row.get("title", ""))
    first = normalized(authors[0]) if authors else ""
    return (title, first) if title and first else None


def published(row):
    return row.get("version") in {"Journal", "Proceedings"} and row.get("venue") != "arXiv"


def published_keys(records):
    return {work_key(r) for r in records if published(r) and work_key(r)}


def validate_editions(records):
    by_key = set()
    archive = set()
    for r in records:
        key = work_key(r)
        if not key or key in by_key:
            raise ValueError("missing or duplicate work in the active bibliography")
        by_key.add(key)
        hostname = (urlparse(r["url"]).hostname or "").casefold()
        is_archive = hostname == "arxiv.org" or hostname.endswith(".arxiv.org")
        code = r.get("arxiv_id", "")
        if published(r):
            if code or is_archive or r["status"] != "Peer reviewed":
                raise ValueError("publication retains a preprint or has ambiguous status")
            continue
        if r["venue"] != "arXiv" or not is_archive or r["status"] == "Peer reviewed":
            raise ValueError("unresolved publication state")
        match = re.fullmatch(r"(\d{4}\.\d{4,5})(v[1-9]\d*)", code)
        if (not match or match[1] in archive or r["version"] != match[2]
                or urlparse(r["url"]).path != "/abs/" + code):
            raise ValueError("use one consistent preprint edition per work")
        archive.add(match[1])
