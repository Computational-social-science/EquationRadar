"""Regenerate the offline site, GitHub tables, vector figure and analysis CSV."""

import argparse
import csv
from html import escape
from io import StringIO
import json
from string import Template
import sys

if __package__:
    from . import evidence as ev
    from .channel_publication import transfer_material
    from .joint_publication import joint_material
    from .conditional_publication import conditional_material
    from .alignment_publication import material as alignment_material
    from .position_publication import material as position_material
    from .word_finding import boundary_csv, word_material
    from .figure import vector
    from .response_figure import vector as response_vector
    from .paper_agents import manifest
else:
    import evidence as ev
    from channel_publication import transfer_material
    from joint_publication import joint_material
    from conditional_publication import conditional_material
    from alignment_publication import material as alignment_material
    from position_publication import material as position_material
    from word_finding import boundary_csv, word_material
    from figure import vector
    from response_figure import vector as response_vector
    from paper_agents import manifest

LEVELS = {"audit": "Recounted", "table": "Table or figure checked",
          "method": "Method notes", "abstract": "Abstract only"}
SITE = ev.ROOT / "site"


def csv_export(rows):
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def credit(p):
    author = p["authors"][0] + (" et al." if len(p["authors"]) > 1 else "")
    return f'{author} ({p["date"][:4]})'


def editions(p):
    return f'{p["venue"]} · {p["version"]} · {p["status"]}'


def short(p):
    return p["authors"][0].split()[-1] if p["id"] != "srbench21" else "La Cava"


def fmt(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def tables(groups, papers, count):
    out = ["# Symbolic regression leaderboard", "",
           f'{len(groups)} comparisons drawn from {len({p["study"] for p in groups})} studies. '
           f'{count} metric values. Evidence through {ev.DATE} UTC.', "",
           "Compare **within one table and one column**. Each value is followed by its rank "
           "among the configurations shown. Ties share a rank. ↑ favours larger values and ↓ "
           "favours smaller ones. A shared table does not guarantee equal computing budgets. "
           "A ± sign denotes a standard deviation with its sampling unit described in the table notes.", "",
           "[Download the CSV](data/benchmarks_leaderboard.csv) · [Methods](docs/methodology.md) · "
           "[References](REFERENCES.md) · [Overview](README.md)", "",
           "| Comparison | Study | Evidence |", "| --- | --- | --- |"]
    for p in groups:
        out.append(f'| [{fmt(p["title"])}](#panel-{p["id"]}) | {credit(papers[p["study"]])} '
                   f'| {p["policy"]} |')
    for p in groups:
        source = papers[p["study"]]
        out += ["", f'<a id="panel-{p["id"]}"></a>', "", "## "+p["title"], "",
                f'[{credit(source)}]({source["url"]}) · {editions(source)} · '
                f'[{p["locator"]}]({p["url"]})', "", p["scope"], "", p["budget"], ""]
        headers = ["Method", "Configuration"]
        ranked = {}
        for m in p["metrics"]:
            arrow = "↑" if m["direction"] == "higher" else "↓"
            unit = "" if m["unit"] in ("%", "ratio") else f' ({m["unit"]})'
            headers.append(f'{fmt(m["label"])}{unit} {arrow}')
            for place, row, score in ev.ranking(p, m["id"]):
                ranked.setdefault((row["method"], row["config"]), []).append(
                    f'{ev.display(score, m, p["n"])} · {place}')
        out += ["| "+" | ".join(headers)+" |", "| --- | --- |"+" ---: |"*len(p["metrics"])]
        for key, values in ranked.items():
            out.append("| "+" | ".join(map(fmt, (*key, *values)))+" |")
        out += ["", "**Limitations** · "+p["caveat"]]
    return "\n".join(out)+"\n"


def reading_list(papers, agents, groups):
    out = ["# References and source checks", "",
           f'{len(papers)} sources through {ev.DATE} UTC. Dates follow the selected edition. '
           "Month-only dates indicate publication months. This is a curated reading list. "
           "An abstract can establish relevance but cannot supply a ranked result.", "",
           "[BibTeX](references.bib) · [Source records](data/papers_feed.jsonl) · "
           "[Reading packages](docs/agents.md) · [Leaderboard](LEADERBOARD.md)"]
    for key, p in papers.items():
        panels = [r for r in groups if r["study"] == key]
        out += ["", f'<a id="ref-{key}"></a>', "", f'### [{p["title"]}]({p["url"]})', "",
                f'{", ".join(p["authors"])}. {editions(p)} · {p["date"]}.', "",
                f'**{LEVELS[p["level"]]}.** {p["scope"]} {p["locator"]}.']
        links = [" · ".join(p["tags"])]
        if p.get("conference_url"):
            links.append(f'[Venue record]({p["conference_url"]})')
        if key in agents:
            links.append(f'[Reading package](docs/agents.md#read-{key})')
        if panels:
            label = "Comparison" if len(panels) == 1 else f"First of {len(panels)} comparisons"
            links.append(f'[{label}](LEADERBOARD.md#panel-{panels[0]["id"]})')
        out += ["", " · ".join(links)]
    return "\n".join(out)+"\n"


def library(papers, agents):
    out = ["# Local reading agents", "",
           f'{len(agents)} registered editions. The portable [manifest](../data/paper_agents.jsonl) '
           "contains identifiers, edition notes, source SHA-256 values and the recorded review state. "
           "Each package lives in the separately configured local library. No source PDFs, "
           "equipment-specific paths or converted papers are distributed here.", "",
           "Run the following commands from the project root. Listing works after a clean clone. "
           "Live verification and passage lookup need a trusted local library in `AGENT_ROOT` "
           "with the listed editions, their review evidence and `agent_store.py`.", "",
           "~~~sh", "python scripts/paper_agents.py --list",
           "python scripts/paper_agents.py --verify-all",
           "python scripts/paper_agents.py af2",
           'python scripts/paper_agents.py xie --find "III.19.51"', "~~~", "",
           "Open the returned SKILL.md and index first. A literal match locates a passage. "
           "Compare it with the original page before using a number or equation. Images, tables and "
           "OCR differences can defeat literal search. Review labels apply to a reading package. "
           "They do not certify a solver, a claim or a replication. Use the cited edition when the "
           "package and publication differ.", "", "[All references](../REFERENCES.md)"]
    for key, r in agents.items():
        p = papers[key]
        out += ["", f'<a id="read-{key}"></a>', "", f'### {key} · {credit(p)}', "",
                f'[{p["title"]}]({p["url"]})', "",
                f'`{r["catalog_id"]}` · {r["edition"]} · {r["review_status"].replace("_", " ")}', "",
                f'Look up {p["locator"]}.', ""]
        out.extend(f'- SHA-256 `{h}`' for h in r["sha256"])
    return "\n".join(out)+"\n"


def web_group(p, source):
    results = []
    for m in p["metrics"]:
        values = [dict(place=place, name=row["method"], config=row["config"],
                       value=score["value"], text=ev.display(score, m, p["n"]))
                  for place, row, score in ev.ranking(p, m["id"])]
        results.append(dict(**m, entries=values))
    return dict(p, metrics=results, rows=None, source=credit(source),
                caption=f'{short(source)} {source["date"][:4]} · {p["title"]}')


def routing_profiles():
    """Use only the two released, replayable demonstrations for the public site."""
    if not __package__:
        sys.path.insert(0, str(ev.ROOT))
    from bench_harness.route_profiles import profile

    datasets = [
        profile(ev.DATA / "routes" / "chwirut1", name="chwirut1", title="Ultrasonic calibration",
                kind="Observed",
                caption="NIST Chwirut1. The five largest distances test extrapolation. "
                        "The response must stay positive, vary with distance and never increase."),
        profile(ev.DATA / "routes" / "interaction", name="interaction", title="Two-input interaction",
                kind="Planted",
                caption="Both inputs must matter. Swapping them must preserve the response. "
                        "Either zero input must give zero output. The generator was withheld."),
    ]
    datasets[0]["interpretation"] = (
        "PySR had the lowest validation error. One of its three fits increased with distance. "
        "Two AI Feynman fits gave negative responses. Only Operon passed every check within "
        "the error limit. Its 24-node refit is a candidate curve. The physical mechanism remains open."
    )
    datasets[1]["interpretation"] = (
        "AI Feynman and PySR both recovered 2ab in all three folds. AI Feynman returned the same "
        "tree each time. PySR used two equivalent forms. This control tests the procedure. "
        "Swapping the inputs maps 13 of the 17 test pairs to development pairs."
    )
    return json.dumps({"datasets": datasets}, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).replace("<", "\\u003c")


def webpage(groups, sources, agents, tools, count, word_html, position_html, alignment, conditional, joint, transfer):
    context = dict(panels=[web_group(p, sources[p["study"]]) for p in groups],
                   papers=list(sources.values()), agents=agents, tools=tools, levels=LEVELS,
                   categories=ev.CATEGORIES)
    packed = json.dumps(context, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = Template((SITE / "index.html").read_text(encoding="utf-8"))
    html = template.substitute(**transfer,
        joint_buttons=joint["buttons"], joint_plots=joint["plots"], joint_rows=joint["rows"],
        joint_tracks=joint["tracks"], peak_rows=conditional[4], mc_svg=conditional[0], mc_rows=conditional[1], mc_values=conditional[3],
        al_css=(SITE / "alignment.css").read_text(encoding="utf8"),
        al_js=(SITE / "alignment.js").read_text(encoding="utf8"),
        al_svg=alignment[0], al_buttons=alignment[2], al_rows=alignment[3],
        css=(SITE / "style.css").read_text(encoding="utf-8"),
        word_css=(SITE / "word-order.css").read_text(encoding="utf-8"), word_html=word_html,
        word_js=(SITE / "word-order.js").read_text(encoding="utf-8"),
        profile_witness=(SITE / "profile-witness.html").read_text(encoding="utf-8"),
        position_css=(SITE / "position.css").read_text(encoding="utf-8"),
        position_js=(SITE / "position.js").read_text(encoding="utf-8"), position_html=position_html,
        profile_css=(SITE / "profiles.css").read_text(encoding="utf-8"),
        profile_html=(SITE / "profiles.html").read_text(encoding="utf-8"),
        profile_js=(SITE / "profiles.js").read_text(encoding="utf-8"),
        profile_data=routing_profiles(), response_figure=response_vector(),
        js=(SITE / "app.js").read_text(encoding="utf-8"), payload=packed,
        figure_a=vector("symbolic"), figure_b=vector("fit"), date=escape(ev.DATE),
        comparisons=len(groups), studies=len({p["study"] for p in groups}), values=count,
        n_sources=len(sources), n_agents=len(agents), n_tools=len(tools))
    return html


def outputs():
    sources = {p["id"]: p for p in ev.references()}
    groups = ev.comparisons(sources)
    values = list(ev.flatten(groups, sources))
    word_html, word_csv = word_material(ev.ROOT)
    alignment = alignment_material(ev.ROOT)
    conditional = conditional_material(ev.ROOT)
    joint = joint_material(ev.ROOT)
    transfer = transfer_material(ev.ROOT)
    position_html, curves, results, position_svg = position_material(ev.ROOT)
    agents = manifest(sources)
    tools = ev.table(ev.DATA / "tools_registry.csv")
    ev.check(tools and len({t["repo"].lower() for t in tools}) == len(tools), "duplicate repository")
    for t in tools:
        ev.check(ev.url(t["url"]) and t["url"] == "https://github.com/"+t["repo"], "tool link")
    return {
        "data/benchmarks_leaderboard.csv": csv_export(values),
        "assets/srbench-paired.svg": vector(),
        "assets/chwirut1-response.svg": response_vector(),
        "LEADERBOARD.md": tables(groups, sources, len(values)),
        "REFERENCES.md": reading_list(sources, agents, groups),
        "docs/agents.md": library(sources, agents),
        "data/phase1/speech-lags.csv": word_csv,
        "data/phase1/boundary-summary.csv": boundary_csv(ev.ROOT),
        "data/phase1/position-summary.csv": curves,
        "data/phase1/position-scores.csv": results,
        "assets/speech-position.svg": position_svg,
        "assets/ami-alignment.svg": alignment[0],
        "assets/ami-channels.svg": transfer["ct_svg"],
        "assets/ami-joint.svg": joint["svg"],
        "assets/ami-sound.svg": conditional[0],
        "data/phase1/conditional-curves.csv": conditional[2],
        "data/phase1/alignment-offsets.csv": alignment[1],
        "index.html": webpage(groups, sources, agents, tools, len(values), word_html, position_html, alignment, conditional, joint, transfer),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if any published output is stale")
    args = parser.parse_args()
    missing = []
    for rel, text in outputs().items():
        p = ev.ROOT / rel
        if not args.check:
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_text(text, encoding="utf-8", newline="\n")
        if not p.is_file() or p.read_bytes() != text.encode("utf-8"):
            missing.append(rel)
        else:
            print("Checked", rel)
    if missing:
        sys.exit("Rebuild required for "+", ".join(missing))


if __name__ == "__main__":
    main()
