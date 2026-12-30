"""Stage manually reviewable symbolic-regression metadata from the arXiv Atom API."""

from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

if __package__:
    from .editions import published_keys, work_key
else:
    from editions import published_keys, work_key

ROOT = Path(__file__).resolve().parents[1]
API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/"}
ARXIV_ID = re.compile(
    r"(?:https?://(?:www\.|export\.)?arxiv\.org/(?:abs|pdf)/|arxiv:)?"
    r"(?P<base>\d{4}\.\d{4,5}|[a-z.-]+/\d{7})(?:v(?P<version>[1-9]\d*))?"
    r"(?:\.pdf)?",
    re.IGNORECASE,
)
MAX_BYTES = 2 * 1024 * 1024
RETRYABLE = {408, 429, 500, 502, 503, 504}


def edition(value):
    """Return the canonical (base ID, integer version), without inferring v1."""
    match = ARXIV_ID.fullmatch(value.strip())
    if not match:
        raise ValueError(f"invalid arXiv identifier {value!r}")
    version = match["version"]
    return match["base"].lower(), int(version) if version else None


def field(element, path):
    return " ".join(element.findtext(path, "", NS).split())


def parse_atom(payload):
    if len(payload) > MAX_BYTES:
        raise ValueError("arXiv response exceeds the size limit")
    feed = ET.fromstring(payload)
    if feed.tag != f'{{{NS["a"]}}}feed':
        raise ValueError("expected an arXiv Atom feed")
    entries = feed.findall("a:entry", NS)
    total = int(field(feed, "o:totalResults"))
    if total < len(entries) or (total and not entries):
        raise ValueError("Atom result count does not match the response")
    papers = []
    for entry in entries:
        raw_id = field(entry, "a:id")
        if "/api/errors" in raw_id:
            raise ValueError(f"arXiv returned an error entry: {field(entry, 'a:title')}")
        base, version = edition(raw_id)
        title = field(entry, "a:title")
        authors = [field(author, "a:name") for author in entry.findall("a:author", NS)]
        if version is None or not title or not authors or not all(authors):
            raise ValueError(f"incomplete arXiv edition metadata for {base}")
        published = date.fromisoformat(field(entry, "a:published")[:10]).isoformat()
        updated = date.fromisoformat(field(entry, "a:updated")[:10]).isoformat()
        if updated < published:
            raise ValueError(f"arXiv update predates publication for {base}")
        versioned = f"{base}v{version}"
        papers.append(
            {
                "id": f"arxiv:{versioned}",
                "arxiv_id": versioned,
                "title": title,
                "authors": authors,
                "date": updated,
                "first_submitted": published,
                "version": f"v{version}",
                "venue": "arXiv",
                "status": "candidate",
                "url": f"https://arxiv.org/abs/{versioned}",
                "scope": "Unreviewed arXiv metadata",
                "locator": "Versioned abstract record",
            }
        )
    return papers, total


def retry_delay(header, backoff):
    if not header:
        return backoff
    try:
        delay = int(header)
    except ValueError:
        try:
            timestamp = parsedate_to_datetime(header)
            delay = (timestamp - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            return backoff
    return max(backoff, delay)


def fetch(query, limit, attempts, *, opener=urlopen, wait=sleep):
    parameters = urlencode(
        {
            "search_query": query,
            "start": 0,
            "max_results": limit,
            "sortBy": "lastUpdatedDate",
            "sortOrder": "descending",
        }
    )
    request = Request(
        f"{API}?{parameters}",
        headers={"User-Agent": "EquationRadar/1.0 (manual paper metadata lookup)"},
    )
    backoff = 3
    for attempt in range(attempts):
        try:
            with opener(request, timeout=15) as response:
                return response.read(MAX_BYTES + 1)
        except HTTPError as error:
            retry_after = error.headers.get("Retry-After") if error.headers else None
            error.close()
            if error.code not in RETRYABLE or attempt + 1 == attempts:
                raise
            delay = retry_delay(retry_after, backoff)
            if delay > 60:
                raise RuntimeError(f"arXiv requested a {delay:.0f}-second retry delay") from error
        except (TimeoutError, URLError):
            if attempt + 1 == attempts:
                raise
            delay = backoff
        wait(delay)
        backoff *= 2
    raise ValueError("attempts must be positive")


def read_jsonl(path, *, optional=False):
    if optional and not path.exists():
        return []
    records = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.strip():
            record = json.loads(line)
            if not isinstance(record, dict):
                raise ValueError(f"{path.name}:{number} must contain a JSON object")
            records.append(record)
    return records


def curate_keys(records):
    keys = set()
    for row in records:
        versioned = row.get("arxiv_id")
        if not versioned:
            continue
        base, version = edition(versioned)
        declared = re.fullmatch(r"v([1-9]\d*)", str(row.get("version", "")))
        if version is None and declared:
            version = int(declared[1])
        if version is not None and declared and version != int(declared[1]):
            raise ValueError(f"curated arXiv version fields disagree for {base}")
        keys.add((base, version))
    return keys


def stage(curated, previous, batches, since):
    published = published_keys(curated)
    curated_keys = curate_keys(curated)
    curated_bases = {base for base, _ in curated_keys}
    staged = {
        row["arxiv_id"]: row.copy()
        for row in previous
        if edition(row["arxiv_id"]) not in curated_keys and work_key(row) not in published
    }
    for query, papers in batches:
        for paper in papers:
            versioned = paper["arxiv_id"]
            base, version = edition(versioned)
            if (work_key(paper) in published or (base, version) in curated_keys
                    or (since and paper["date"] < since)):
                continue
            existing = staged.get(versioned, {})
            staged[versioned] = {
                **paper,
                "queries": sorted({*existing.get("queries", []), query["name"]}),
                "tags": sorted({*existing.get("tags", []), *query["tags"]}),
            }
    for versioned, paper in staged.items():
        base, version = edition(versioned)
        if version is None:
            raise ValueError(f"staged record must identify an explicit version: {versioned}")
        paper["revision_candidate"] = version > 1
        paper["known_work"] = base in curated_bases
    return sorted(staged.values(), key=lambda paper: (paper["date"], paper["arxiv_id"]), reverse=True)


def write_staging(path, records):
    """Replace the staging file only after a complete run."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as stream:
            tmp = Path(stream.name)
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def load_queries(path, names):
    queries = json.loads(path.read_text(encoding="utf-8-sig"))["queries"]
    by_name = {}
    for query in queries:
        name = query["name"]
        if name in by_name or not name or not query["search_query"]:
            raise ValueError(f"empty or duplicate query configuration: {name!r}")
        if not isinstance(query["tags"], list) or any(not isinstance(tag, str) for tag in query["tags"]):
            raise ValueError(f"invalid tags for query {name!r}")
        by_name[name] = query
    if not by_name:
        raise ValueError("no queries configured")
    return [by_name[name] for name in dict.fromkeys(names)] if names else list(by_name.values())


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", action="append", default=[], help="configured query name, repeatable")
    parser.add_argument("--limit", type=int, choices=range(1, 51), default=15, metavar="1–50")
    parser.add_argument("--attempts", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--since", type=date.fromisoformat, metavar="YYYY-MM-DD", help="filter newly returned editions by update date")
    parser.add_argument("--fixture", type=Path, help="read saved Atom XML for one --query instead of accessing the network")
    parser.add_argument("--output", default="paper_candidates.jsonl", help="JSONL filename relative to ignored local/")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*\.jsonl", args.output):
        parser.error("--output must be a JSONL filename, without directories")
    if args.fixture and len(args.query) != 1:
        parser.error("--fixture requires exactly one --query")
    return args


def main(argv=None, *, root=ROOT):
    args = arguments(argv)
    try:
        local = root / "local"
        output = local / args.output
        if local.resolve() != local or output.is_symlink():
            raise ValueError("output must be a regular path under the project's local/ directory")
        curated = read_jsonl(root / "data" / "papers_feed.jsonl")
        prior = read_jsonl(output, optional=True)
        queries = load_queries(root / "configs" / "paper_queries.yaml", args.query)
        batches = []
        for index, query in enumerate(queries):
            if index:
                sleep(3)
            try:
                if args.fixture:
                    with args.fixture.open("rb") as stream:
                        payload = stream.read(MAX_BYTES + 1)
                else:
                    payload = fetch(query["search_query"], args.limit, args.attempts)
                papers, total = parse_atom(payload)
            except (OSError, ValueError, RuntimeError, ET.ParseError) as error:
                raise ValueError(f'query {query["name"]!r}: {error}') from error
            batches.append((query, papers))
            print(f'{query["name"]}: received {len(papers)} of {total} matches.')
        candidates = stage(curated, prior, batches, args.since.isoformat() if args.since else None)
        write_staging(output, candidates)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
        print(f"Paper discovery failed: {error}. Staging was not updated.", file=sys.stderr)
        return 1
    print(f"Staged {len(candidates)} candidate editions in local/{args.output}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

