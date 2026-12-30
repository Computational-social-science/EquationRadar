"""Use the local, pinned PaperOrchestra modules for the README evidence packet.

This optional authoring helper imports trusted, preflighted upstream code. It
performs no inference. The published dashboard builds without this dependency.
"""

import argparse
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace

RELEASE = "290527df7be696e772d2adff1ee257cfe2224bc5"
BASE = Path(__file__).resolve().parents[1]


def as_paper(row):
    # The upstream formatter consumes just these fields. No citation count is inferred.
    journal = row["venue"] if row["venue"] == "arXiv" or row["version"] == "Journal" else None
    return SimpleNamespace(citation_key=row["id"], title="{"+row["title"]+"}",
                           authors=row["authors"], venue=row["venue"],
                           year=int(row["date"][:4]), journal=journal,
                           volume=row.get("volume"), pages=row.get("pages"))


def bibliography(lit, records):
    papers = [as_paper(row) for row in records]
    original = lit._generate_bibtex(papers)
    parts = original.strip().split("\n\n")
    formatted = []
    for part, row in zip(parts, records, strict=True):
        if not part.endswith("\n}") or "{"+row["id"]+"," not in part:
            raise ValueError("unexpected citation key or upstream layout")
        locators = ["url={"+row["url"]+"}"]
        if row["url"].startswith("https://doi.org/"):
            locators.append("doi={"+row["url"].removeprefix("https://doi.org/")+"}")
        if row["arxiv_id"]:
            locators.extend(("archivePrefix={arXiv}", "eprint={"+row["arxiv_id"]+"}"))
        formatted.append(part[:-2]+",\n  "+",\n  ".join(locators)+"\n}")
    return "\n\n".join(formatted)+"\n"


def figure_context(writer, figure, caption):
    """Keep the published SVG name when the pinned writer assumes a bitmap."""
    raw = writer._format_figures_context([{"name": figure.name, "caption": caption}])
    expected = "  - Filename: " + figure.name + "\n"
    suffixed = expected[:-1] + ".png\n"
    if raw.count(suffixed) == 1:
        raw = raw.replace(suffixed, expected)
    if raw.count(expected) != 1 or raw.count("  - Filename: ") != 1:
        raise ValueError("upstream figure name could not be reconciled with the delivered file")
    return raw


def prepare(upstream, write):
    if upstream.name != "paper-orchestra-"+RELEASE:
        raise ValueError("Run the pinned source preflight before selecting the checkout")
    sys.path.insert(0, str(upstream))
    with contextlib.redirect_stdout(io.StringIO()):
        from methods.agents.literature_review_agent import HybridLiteratureAgent
        from methods.agents.section_writing_agent import SectionWritingAgent
        from methods.prompts.outline_agent import outline_agent_system_prompt
        from methods.prompts.literature_review_agent import literature_review_agent_writter_prompt
        from methods.prompts.section_writing_agent import section_writing_agent_prompt
        from methods.prompts.content_refinement_agent import content_refinement_agent_system_prompt
    # These helpers do not read provider state. Avoid creating any live model or API client.
    lit = object.__new__(HybridLiteratureAgent)
    writer = object.__new__(SectionWritingAgent)
    materials = BASE / "docs" / "editorial"
    plan = json.loads((materials / "outline.json").read_text(encoding="utf-8"))
    records = [json.loads(line) for line in
               (BASE / "data" / "papers_feed.jsonl").read_text(encoding="utf-8").splitlines()]
    tasks = lit._collect_search_tasks(plan)
    ids = {r["id"] for r in records}
    if len(ids) != len(records) or not all(t["focus"] in ids
                                          for t in tasks if t["search_type"] == "targeted"):
        raise ValueError("unresolved or duplicated reference")
    citations = {r["id"]: dict(title=r["title"], authors=r["authors"], year=r["date"][:4],
                               abstract="Editorial scope only. "+r["scope"]) for r in records}
    figure = BASE / "assets" / (plan["plotting_plan"][0]["figure_id"] + ".svg")
    if not figure.is_file():
        raise ValueError("build the cited figure before preparing the reading packet")
    cutoff = "2026-12-30"
    prompts = [outline_agent_system_prompt.format(cutoff_date=cutoff),
               literature_review_agent_writter_prompt.format(
                   paper_count=len(ids), min_cite_paper_count=sum(t["search_type"] == "targeted"
                                                                 for t in tasks), cutoff_date=cutoff),
               section_writing_agent_prompt, content_refinement_agent_system_prompt]
    library = writer._format_citation_library(citations)
    context = figure_context(writer, figure, plan["plotting_plan"][0]["objective"])
    if library.count("--- Key:") != len(ids):
        raise ValueError("incomplete writing context")
    bib = bibliography(lit, records)
    dest = BASE / "references.bib"
    if write:
        dest.write_text(bib, encoding="utf-8", newline="\n")
    if dest.read_text(encoding="utf-8") != bib:
        raise ValueError("citation export changed")
    packet = {
        "source": RELEASE, "local_stages": ["outline", "literature", "sections", "refinement"],
        "provider_run": False, "cutoff": cutoff, "tasks": tasks, "outline": plan,
        "idea": (materials / "idea_sparse.md").read_text(encoding="utf-8"),
        "evidence": (materials / "experimental_log.md").read_text(encoding="utf-8"),
        "citation_context": library, "figure_context": context,
        "figure_sha256": sha256(figure.read_bytes()).hexdigest(),
        "template_sha256": [sha256(p.encode()).hexdigest() for p in prompts],
    }
    folder = BASE / "local" / "editorial"
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "packet.json").write_text(json.dumps(packet, ensure_ascii=False, indent=2)+"\n",
                                       encoding="utf-8", newline="\n")
    print(RELEASE, len(tasks), "literature tasks,", len(ids), "references")
    print("Local packet and bibliography checked. No remote model was called.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    prepare(args.checkout.resolve(strict=True), args.write)
