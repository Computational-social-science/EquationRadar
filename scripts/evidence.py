"""Load canonical study tables and derive per-protocol rankings.

Each metric belongs to a named comparison. Different comparisons cannot be
pooled by the ranking function, even when their displayed units are identical.
"""

from collections import Counter
import csv
from decimal import Decimal
import json
import math
from pathlib import Path
import re
from urllib.parse import urlparse

if __package__:
    from .editions import validate_editions
else:
    from editions import validate_editions

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATE = "2026-12-30"
CATEGORIES = ("Recovery", "Prediction", "Extrapolation", "Noise", "Structure", "Cost")
METRICS = ("id", "label", "unit", "direction", "category", "digits")
KEY = re.compile(r"[a-z0-9][a-z0-9_-]*")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def as_json(p):
    return json.loads(p.read_text(encoding="utf-8"))


def lines(p):
    return [json.loads(t) for t in p.read_text(encoding="utf-8").splitlines()]


def table(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def url(s):
    parsed = urlparse(s)
    return parsed.scheme == "https" and parsed.hostname and not parsed.username and " " not in s


def references():
    result = lines(DATA / "papers_feed.jsonl")
    validate_editions(result)
    for row in result:
        check(KEY.fullmatch(row["id"]) and url(row["url"]), "bad source key or URL")
        if "conference_url" in row:
            check(url(row["conference_url"]), "invalid conference record")
        check(row["level"] in ("audit", "table", "method", "abstract"), "review level")
        check(all(row[k] for k in ("title", "authors", "scope", "locator", "date", "status",
                                   "version", "venue", "tags")), "incomplete reference")
        check(re.fullmatch(r"\d{4}-\d\d(-\d\d)?", row["date"]) and row["date"] <= DATE, "date")
    for field in ("id", "arxiv_id", "url"):
        hits = Counter(r[field] for r in result if r[field])
        check(max(hits.values(), default=0) <= 1, "duplicate reference "+field)
    return sorted(result, key=lambda r: r["date"], reverse=True)


def method(name, config, *scores):
    return {"method": name, "config": config,
            "scores": [dict(value=n) if not isinstance(n, dict) else n for n in scores]}


def metric(key, label, category, unit="%", direction="higher", digits=2):
    return dict(id=key, label=label, category=category, unit=unit, direction=direction, digits=digits)


def srbench():
    source = as_json(DATA / "srbench_2021_pairs.json")
    for p in source["pairs"]:
        noise = p["noise"]
        n = p["shared_n"]
        family = p["domain"].lower()
        scope = (f'{n:,} matched equation–seed trials across {p["shared_targets"]} equations. '
                 f'{p["left_n"]:,} AI Feynman and {p["right_n"]:,} Operon records of '
                 f'{p["planned"]:,} planned per method. Target noise is {100*noise:g}% of RMS.')
        rows = []
        for side, label, name in (("left", "AI Feynman 2.0", "AIFeynman"),
                                  ("right", "Operon", "Operon")):
            values = []
            for field in ("symbolic", "fit"):
                hits = p[field][side+"_hits"]
                values.append(dict(value=100*hits/n, hits=hits))
            rows.append(method(label, "Archive label "+name, *values))
        yield dict(id=f'{family}-{int(noise*1000):03d}', title=f'{p["domain"]} · {100*noise:g}% noise',
                   study="srbench21", url="docs/srbench-audit.md", locator="Ground-truth release · paired counts",
                   scope=scope, n=n, budget="One core, up to 1 million evaluations or 8 h per fit. "
                   "Ten planned seeds per equation. The paper budgets a separate symbolic check.",
                   caveat="Symbolic success allows a constant offset or nonzero scale. A trial is a repeated fit, "
                   "not an independent law. The published and observed denominators differ. "
                   "Both metrics use the intersection of trial keys for this pair only.",
                   metrics=[metric("symbolic", "Symbolic success", "Recovery" if not noise else "Noise"),
                            metric("fit", "Test R² > 0.999", "Prediction")],
                   rows=rows, policy="Recounted trials")


def full_field():
    """All 14 methods on their common keys, a different population from a pair."""
    archive = table(DATA / "srbench_2021.csv")
    cells = {}
    for r in archive:
        target = (r["domain"], float(r["noise"]))
        arm = cells.setdefault(target, {}).setdefault(r["method"], {})
        check(r["metric"] not in arm, "duplicated SRBench outcome")
        arm[r["metric"]] = r
    check(len(cells) == 8, "incomplete noise sweep")
    for (domain, noise), arms in cells.items():
        ns = {int(x["shared_n"]) for arm in arms.values() for x in arm.values()}
        check(len(arms) == 14 and len(ns) == 1, "unequal common trial keys")
        n = ns.pop()
        rows = []
        for name, columns in arms.items():
            label = "AI Feynman 2.0" if name == "AIFeynman" else name
            hits = [int(columns[k]["shared_hits"]) for k in ("symbolic", "fit")]
            rows.append(method(label, "Archive label "+name, *[dict(hits=h, value=100*h/n)
                                                                 for h in hits]))
        yield dict(id=f"field-{domain.lower()}-{int(noise*1000):03d}",
                   title=f"{domain} · 14 methods · {noise*100:g}% noise", study="srbench21",
                   url="docs/srbench-audit.md", locator="Ground-truth release · 14-way intersection",
                   scope=f"{n:,} equation–seed trials available for every method. "
                         f"The noise SD is {100*noise:g}% of the target RMS.",
                   n=n, budget="Up to 1 million evaluations or 8 h per fit on one core. Ten planned seeds "
                               "per target with a separate symbolic check.",
                   caveat="Missing trials remove an entire key from this panel. This can select an easier "
                          "subset. Pairwise panels retain additional trials. A scale or offset is allowed.",
                   metrics=[metric("symbolic", "Symbolic success", "Noise" if noise else "Recovery"),
                            metric("fit", "Test R² > 0.999", "Prediction")],
                   rows=rows, policy="Recounted trials")


def xie():
    doc = as_json(DATA / "xie_v1_audit.json")
    budget = ("The controller used up to ten adaptive rounds. PySR used 200 iterations. "
              "LLM-SR had up to 2,500 proposals and the modified DrSR had 40.")
    warning = ("The appendix and Extended Data Table 1 disagree on some aggregates. "
               "These rows use the appendix. They cover prediction, with unmatched search budgets.")
    labels = {"LLM-PySR": "Controller", "PySR": "Standalone", "LLM-SR": "Author adaptation",
              "DrSR": "Author adaptation", "Equation author": "Proposer ablation",
              "Candidate decider": "Selector ablation"}
    for group, label, scope in [
        ("ai_feynman", "Search roles on Feynman tasks", "73 shared valid equations out of 74. "
         "III.19.51 lacks a controller formula. The summary below excludes this problem from all six rows."),
        ("complex_formula", "Seven stress-test formulas", "All seven additional equations. "
         "This is a small, selected collection of stress tests.")]:
        panel = doc["groups"][group]
        rows = []
        for name, data in panel["methods"].items():
            values = [dict(value=data[k]["mean"]*scale, sd=data[k]["sd"]*scale)
                      for k, scale in (("common_acc", 100), ("common_nmse", 1))]
            rows.append(method(name, labels[name], *values))
        yield dict(id="xie-"+group.replace("_", "-"), title=label, study="xie",
                   url="docs/xie-audit.md", locator="Supplementary Note 4 · paired recount",
                   scope=scope+" Arithmetic mean ± sample SD across equations. Accuracy counts individual "
                   "predictions within a relative tolerance of 10%.", n=panel["common_n"], budget=budget,
                   caveat=warning, metrics=[metric("point10", "Points within 10%", "Prediction"),
                                           metric("nmse", "Mean NMSE", "Prediction", "ratio", "lower", 5)],
                   rows=rows, policy="Recounted appendix")
    cells = doc["groups"]["ai_feynman"]["methods"]
    rows = [method(k, labels[k], d["tokens"]["mean"], d["tokens"]["median"])
            for k, d in cells.items() if k != "PySR"]
    yield dict(id="xie-cost", title="Tokens used by search role", study="xie", n=74,
               url="docs/xie-audit.md", locator="Supplementary Note 4 · all attempts",
               scope="74 attempted problems per language-model role, including the missing controller result. "
               "PySR alone uses no LLM tokens and is outside this comparison.", budget=budget,
               caveat="Eight identical large entries affect the selector mean. The printed summary differs "
               "from the appendix. Token cost excludes numerical search, hardware and elapsed time.",
               metrics=[metric("mean", "Mean tokens", "Cost", "tokens", "lower", 1),
                        metric("median", "Median tokens", "Cost", "tokens", "lower", 1)],
               rows=rows, policy="Recounted appendix")


def validate(panel, sources):
    key = panel["id"]
    check(KEY.fullmatch(key) and panel["study"] in sources, "unknown study or id")
    check(sources[panel["study"]]["level"] in {"audit", "table"}, "insufficient review")
    check(type(panel["n"]) is int and panel["n"] > 0, "denominator")
    check(all(panel[k].strip() for k in ("title", "scope", "locator", "caveat", "budget", "policy")),
          "missing comparison detail")
    link = panel["url"]
    check(url(link) or link in ("docs/xie-audit.md", "docs/srbench-audit.md"), "invalid URL")
    ids = set()
    for m in panel["metrics"]:
        check(set(m) == set(METRICS) and KEY.fullmatch(m["id"]) and m["id"] not in ids, "metric")
        check(m["category"] in CATEGORIES and m["direction"] in ("higher", "lower"), "direction")
        check(m["unit"] and m["label"] and 0 <= m["digits"] <= 8, "metric precision")
        ids.add(m["id"])
    check(ids and len(panel["rows"]) >= 2, "incomplete comparison")
    seen = set()
    for row in panel["rows"]:
        label = (row["method"], row["config"])
        check(all(label) and label not in seen, "duplicate method configuration")
        seen.add(label)
        for m, score in zip(panel["metrics"], row["scores"], strict=True):
            check(set(score) <= {"value", "sd", "hits"} and "value" in score, "score fields")
            for v in score.values():
                check(type(v) in (float, int) and math.isfinite(v) and v >= 0, "invalid number")
            if m["unit"] == "%":
                check(score["value"] <= 100, "percentage")
            if m["unit"] in ("trials", "equations"):
                check(type(score["value"]) is int and score["value"] <= panel["n"], "count")
            if "hits" in score:
                check(type(score["hits"]) is int and
                      abs(score["value"] - 100*score["hits"]/panel["n"]) < 1e-10, "score denominator")


def comparisons(sources):
    groups = [*srbench(), *full_field(), *xie(), *lines(DATA / "study_tables.jsonl")]
    keys = set()
    for panel in groups:
        validate(panel, sources)
        check(panel["id"] not in keys, "duplicate comparison")
        keys.add(panel["id"])
    return groups


def ranking(panel, metric_id):
    """Competition ranks use unrounded values only within a fixed comparison."""
    index = next((i for i, m in enumerate(panel["metrics"]) if m["id"] == metric_id), None)
    check(index is not None, "unavailable metric")
    m = panel["metrics"][index]
    direction = -1 if m["direction"] == "higher" else 1
    items = sorted(panel["rows"], key=lambda row: direction*row["scores"][index]["value"])
    last = place = None
    for i, row in enumerate(items, 1):
        score = row["scores"][index]
        if score["value"] != last:
            last, place = score["value"], i
        yield place, row, score


def rendered(value, digits):
    if value == 0:
        return "0"
    if value < .001:
        return f"{value:.4g}"
    n = max(digits, 4-int(math.floor(math.log10(value)))-1) if value < 1 else digits
    s = f"{Decimal(str(value)):,.{n}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def display(score, m, n):
    text = rendered(score["value"], m["digits"])
    if "sd" in score:
        text += " ± " + rendered(score["sd"], m["digits"])
    if m["unit"] == "%":
        text += "%"
    if "hits" in score:
        text += f' ({score["hits"]:,}/{n:,})'
    return text


def flatten(groups, sources):
    for p in groups:
        source = sources[p["study"]]
        for m in p["metrics"]:
            for place, row, score in ranking(p, m["id"]):
                yield dict(comparison=p["id"], question=p["title"], category=m["category"],
                           source_id=source["id"], edition=source["version"], source_url=source["url"],
                           evidence=p["policy"], locator=p["locator"], detail_url=p["url"], n=p["n"],
                           population=p["scope"], metric_id=m["id"], metric=m["label"], unit=m["unit"],
                           direction=m["direction"], method=row["method"], configuration=row["config"],
                           rank=place, value=score["value"], sd=score.get("sd", ""),
                           successes=score.get("hits", ""), budget=p["budget"], limitation=p["caveat"])
