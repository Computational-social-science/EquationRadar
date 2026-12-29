"""Refresh EquationRadar's public GitHub software inventory on demand."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com/repos/"
FIELDS = (
    "tool", "repo", "url", "tier", "license", "stars", "pushed_at", "release",
    "release_published_at", "checked_at", "status", "notes",
)
TIERS = {"active_core", "research_frontier", "reference"}
GOOD = {"current", "no_release", "archived", "archived_no_release"}
STATUSES = GOOD | {
    "pending", "unavailable", "invalid_response", "rate_limited", "budget_exhausted",
}
REPO_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+")
MAX_BODY = 1024 * 1024


class FetchFailure(Exception):
    """A public metadata request did not yield a usable snapshot."""

    def __init__(self, status: str, message: str):
        super().__init__(message)
        self.status = status


class GitHub:
    def __init__(self, budget: int, timeout: float, opener=urlopen):
        self.budget = budget
        self.timeout = timeout
        self.opener = opener
        self.calls = 0
        self.limited = False

    def get(self, path: str, *, absent_release: bool = False) -> dict | None:
        if self.limited:
            raise FetchFailure("rate_limited", "GitHub limit reached on a previous request")
        if self.calls >= self.budget:
            raise FetchFailure("budget_exhausted", "request budget exhausted")
        req = Request(API + path, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "EquationRadar-public-metadata",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        self.calls += 1
        try:
            with self.opener(req, timeout=self.timeout) as response:
                self.limited = response.headers.get("X-RateLimit-Remaining") == "0"
                raw = response.read(MAX_BODY + 1)
        except HTTPError as exc:
            with exc:
                exhausted = exc.headers.get("X-RateLimit-Remaining") == "0"
                retry = exc.headers.get("Retry-After") is not None
                if exc.code == 429 or (exc.code == 403 and (exhausted or retry)):
                    self.limited = True
                    raise FetchFailure("rate_limited", f"GitHub HTTP {exc.code}") from exc
                self.limited = exhausted
                if exc.code == 404 and absent_release:
                    return None
                raise FetchFailure("unavailable", f"GitHub HTTP {exc.code}") from exc
        except (URLError, OSError) as exc:
            raise FetchFailure("unavailable", "connection or response read failed") from exc

        if len(raw) > MAX_BODY:
            raise FetchFailure("invalid_response", "response exceeds metadata size limit")
        try:
            payload = json.loads(raw)
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise FetchFailure("invalid_response", "GitHub returned invalid JSON") from exc
        if not isinstance(payload, dict):
            raise FetchFailure("invalid_response", "GitHub response is not an object")
        return payload


def valid_repo(repo: object) -> bool:
    return (
        isinstance(repo, str)
        and REPO_PATTERN.fullmatch(repo) is not None
        and repo.rsplit("/", 1)[1] not in {".", ".."}
    )


def plain(value: object) -> bool:
    return (
        isinstance(value, str) and bool(value.strip())
        and value == value.strip() and not any(ord(ch) < 32 for ch in value)
        and not value.startswith(("=", "+", "-", "@"))
    )


def utc_text(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected a UTC timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if not parsed.tzinfo or parsed.utcoffset().total_seconds() != 0 or "T" not in value:
        raise ValueError("expected a UTC timestamp")
    return parsed.isoformat(timespec="seconds").replace("+00:00", "Z")


def read_config(path: Path) -> list[dict[str, str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("repos"), list):
        raise ValueError("config must contain a repos array")
    repos = payload["repos"]
    seen: set[str] = set()
    for item in repos:
        if not isinstance(item, dict) or set(item) != {"tool", "repo", "tier", "notes"}:
            raise ValueError("each watched repository needs tool, repo, tier and notes")
        if not valid_repo(item["repo"]) or not all(plain(v) for v in item.values()):
            raise ValueError("config contains an invalid repository or label")
        if item["tier"] not in TIERS or item["repo"].casefold() in seen:
            raise ValueError(f"invalid tier or duplicate repository: {item['repo']}")
        seen.add(item["repo"].casefold())
    if not repos:
        raise ValueError("config contains no watched repositories")
    return repos


def validate_previous_metadata(row: dict[str, str]) -> None:
    repo = row["repo"]
    fields = ("license", "stars", "pushed_at", "release", "release_published_at")
    if not row["checked_at"]:
        if row["status"] in GOOD or any(row[key] for key in fields):
            raise ValueError(f"existing registry has metadata with no checked_at: {repo}")
        return
    utc_text(row["checked_at"])
    utc_text(row["pushed_at"])
    if not row["stars"].isdigit() or not plain(row["license"]):
        raise ValueError(f"existing registry contains invalid metadata: {repo}")
    if row["release"]:
        if not plain(row["release"]):
            raise ValueError(f"existing registry contains an invalid release: {repo}")
        utc_text(row["release_published_at"])
    elif row["release_published_at"]:
        raise ValueError(f"existing registry has a release date with no release: {repo}")


def read_registry(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("existing registry header does not match the schema")
        rows = {}
        for row in reader:
            repo = row.get("repo")
            if None in row or None in row.values() or not valid_repo(repo):
                raise ValueError("existing registry contains an invalid row")
            key = repo.casefold()
            if key in rows or row["status"] not in STATUSES:
                raise ValueError(f"existing registry has a duplicate or invalid status: {repo}")
            if row["url"] != f"https://github.com/{repo}" or row["tier"] not in TIERS:
                raise ValueError(f"existing registry contains an invalid URL or tier: {repo}")
            validate_previous_metadata(row)
            rows[key] = row
    return rows


def snapshot(client: GitHub, repo: str, checked_at: str) -> dict[str, str]:
    metadata = client.get(repo)
    try:
        if metadata["full_name"].casefold() != repo.casefold():
            raise ValueError("returned repository identity differs from the config")
        if metadata["private"] is not False or type(metadata["archived"]) is not bool:
            raise ValueError("expected public repository and archival state")
        stars = metadata["stargazers_count"]
        if type(stars) is not int or stars < 0:
            raise ValueError("invalid star count")
        pushed_at = utc_text(metadata["pushed_at"])
        license_data = metadata["license"]
        license_id = "unidentified" if license_data is None else license_data["spdx_id"]
        if license_id in ("NOASSERTION", None):
            license_id = "unidentified"
        if not plain(license_id):
            raise ValueError("invalid SPDX license value")
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise FetchFailure("invalid_response", "repository metadata failed validation") from exc

    release = client.get(f"{repo}/releases/latest", absent_release=True)
    status = "archived" if metadata["archived"] else "current"
    tag, published = "", ""
    if release is None:
        status = "archived_no_release" if metadata["archived"] else "no_release"
    else:
        try:
            tag = release["tag_name"]
            if not plain(tag) or release["draft"] is not False or release["prerelease"] is not False:
                raise ValueError("expected a published non-prerelease release")
            published = utc_text(release["published_at"])
        except (KeyError, TypeError, ValueError) as exc:
            raise FetchFailure("invalid_response", "release metadata failed validation") from exc
    return {
        "license": license_id, "stars": str(stars), "pushed_at": pushed_at,
        "release": tag, "release_published_at": published, "checked_at": checked_at,
        "status": status,
    }


def refresh(
    repos: list[dict[str, str]], previous: dict[str, dict[str, str]],
    client: GitHub, checked_at: str, *, selected: set[str] | None = None,
) -> tuple[list[dict[str, str]], Counter]:
    statuses: Counter = Counter()
    rows = []
    for config in repos:
        repo = config["repo"]
        key = repo.casefold()
        row = dict.fromkeys(FIELDS, "")
        row["status"] = "pending"
        row.update(previous.get(key, {}))
        row.update(config, url=f"https://github.com/{repo}")
        if selected is None or key in selected:
            try:
                row.update(snapshot(client, repo, checked_at))
            except FetchFailure as exc:
                row["status"] = exc.status
                print(f"{repo}: {exc}; last successful values preserved", file=sys.stderr)
            statuses[row["status"]] += 1
        rows.append(row)
    return rows, statuses


def write_registry(path: Path, rows: list[dict[str, str]]) -> None:
    pending: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as stream:
            pending = Path(stream.name)
            writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        pending.replace(path)
    finally:
        if pending is not None and pending.exists():
            pending.unlink()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/watched_repos.yaml")
    parser.add_argument("--output", type=Path, default=ROOT / "data/tools_registry.csv")
    parser.add_argument("--max-requests", type=int, default=36)
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--repo", action="append", help="Refresh only this configured owner/repo; repeatable")
    args = parser.parse_args(argv)
    if not 1 <= args.max_requests <= 60 or not 0 < args.timeout <= 60:
        parser.error("use a request budget in 1..60 and a timeout in (0, 60] seconds")
    try:
        repos = read_config(args.config)
        selected = {x.casefold() for x in args.repo} if args.repo else None
        if selected is not None and not selected <= {r["repo"].casefold() for r in repos}:
            raise ValueError("--repo entries must name configured repositories")
        previous = read_registry(args.output)
        client = GitHub(args.max_requests, args.timeout)
        checked_at = utc_text(datetime.now(timezone.utc).isoformat())
        rows, counts = refresh(repos, previous, client, checked_at, selected=selected)
        write_registry(args.output, rows)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"refresh failed: {exc}", file=sys.stderr)
        return 2
    print(f"{client.calls} API requests; " + ", ".join(f"{status}={n}" for status, n in sorted(counts.items())))
    return int(any(status not in GOOD for status in counts))


if __name__ == "__main__":
    raise SystemExit(main())
