"""Resolve a reading package in an explicitly configured local paper library.

Run with --list to see the portable catalog. Verification requires AGENT_ROOT
and an existing trusted agent_store.py. No paper or agent is downloaded.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

if __package__:
    from .evidence import DATA, KEY, check, lines, references
else:
    from evidence import DATA, KEY, check, lines, references

MANIFEST = DATA / "paper_agents.jsonl"
REVIEW = {"reviewed", "reviewed_with_limitations"}


def manifest(papers, path=MANIFEST):
    result = {}
    for row in lines(path):
        key = row["paper_id"]
        check(key in papers and key not in result, "unknown or duplicated paper")
        check(KEY.fullmatch(row["catalog_id"]) and row["review_status"] in REVIEW, "review state")
        check(row["edition"].strip() and row["sha256"], "missing edition")
        for digest in row["sha256"]:
            check(re.fullmatch("[0-9a-f]{64}", digest), "invalid source digest")
        result[key] = row
    for field in ("catalog_id", "sha256"):
        values = [val for a in result.values() for val in
                  (a[field] if field == "sha256" else [a[field]])]
        check(len(values) == len(set(values)), "duplicate reading resource")
    return result


def store_root():
    root = os.environ.get("AGENT_ROOT", "")
    check(root and Path(root).is_absolute(), "Set AGENT_ROOT to a trusted, absolute library path.")
    base = Path(root).resolve(strict=True)
    check((base / "agent_store.py").is_file(), "Missing local paper library.")
    return base


def verified_entry(base, catalog_id):
    check(KEY.fullmatch(catalog_id), "invalid library key")
    process = subprocess.run([sys.executable, "-B", "-X", "utf8", str(base / "agent_store.py"),
                              "verify", catalog_id], encoding="utf-8", capture_output=True,
                             timeout=120, check=False)
    check(process.returncode == 0, "verification failed for " + catalog_id)
    entries = json.loads(process.stdout)
    check(isinstance(entries, list) and len(entries) == 1, "ambiguous catalog result")
    item = entries[0]
    check(item["id"] == catalog_id and item.get("catalog_status") == "current"
          and item.get("mechanical_ok") is True and item["review_status"] in REVIEW,
          "stale or unreviewed package " + catalog_id)
    package = (base / "papers" / catalog_id).resolve(strict=True)
    check(Path(item["package"]).resolve(strict=True) == package, "unexpected catalog path")
    for rel in ("SKILL.md", "references/index.md", "references/paper.md"):
        digest = hashlib.sha256((package / rel).read_bytes()).hexdigest()
        check(digest == item["entrypoints"][rel], "changed entry point " + rel)
    return item, package


def verify(row, base):
    entry, package = verified_entry(base, row["catalog_id"])
    check(row["sha256"] == [x["sha256"] for x in entry["sources"]], "source edition changed")
    check(row["review_status"] == entry["review_status"], "review status changed")
    return package


def excerpts(package, query, limit):
    """Show local snippets with line locators, never execute document text."""
    query = query.casefold().strip()
    check(0 < len(query) <= 160, "use a literal query of 1–160 characters")
    for name in ("paper.md", "supplement.md"):
        path = package / "references" / name
        if not path.is_file():
            continue
        heading = ""
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("#"):
                heading = line.strip("# ")[:80]
            pos = line.casefold().find(query)
            if pos >= 0:
                snippet = line[max(0, pos-70):pos+len(query)+120].strip()
                clean = "".join(c for c in f"{heading} | {snippet}" if c.isprintable())
                yield f"references/{name}:{number}  {clean}"
                limit -= 1
                if limit == 0:
                    return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="list the checked-in identifiers offline")
    group.add_argument("--verify-all", action="store_true", help="check every entry in the local store")
    group.add_argument("paper", nargs="?", help="short identifier, e.g. xie")
    parser.add_argument("--find", metavar="TEXT", help="find literal text in the verified package")
    parser.add_argument("--limit", type=int, choices=range(1, 21), default=3, metavar="N")
    args = parser.parse_args()
    papers = {p["id"]: p for p in references()}
    items = manifest(papers)
    if args.find is not None and not args.paper:
        parser.error("--find needs a single paper identifier")
    if args.list:
        for key, row in items.items():
            print(key, row["catalog_id"], row["edition"], row["review_status"], sep="  ")
        return
    base = store_root()
    if args.verify_all:
        for key, row in items.items():
            verify(row, base)
            print("Current", key, row["review_status"])
        print(len(items), "packages verified. Source review and experimental replication are separate.")
        return
    check(args.paper in items, "No reading package in this edition. See --list.")
    row = items[args.paper]
    package = verify(row, base)
    print(papers[args.paper]["title"], row["edition"], row["review_status"], sep="\n")
    print("Read", package / "SKILL.md", "then", package / "references" / "index.md")
    print("Check against the original.", papers[args.paper]["locator"])
    if args.find is not None:
        hits = list(excerpts(package, args.find, args.limit))
        check(hits, "No literal match. Inspect the index and page images for OCR differences.")
        print(*hits, sep="\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc)) from exc
