"""Independent controls for the published evidence, ranks and portable site."""

from copy import deepcopy
import csv
from html.parser import HTMLParser
from io import StringIO
import json
import math
import re
import unittest
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from scripts import build_digest, evidence as ev, paper_agents


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.external_assets = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            if values["id"] in self.ids:
                raise ValueError("duplicate DOM id")
            self.ids.add(values["id"])
        if tag == "a" and values.get("href"):
            self.links.append(values["href"])
        if tag in {"link", "iframe", "img", "script"} and ("href" in values or "src" in values):
            self.external_assets.append(values.get("src", values.get("href")))


class Digest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {r["id"]: r for r in ev.references()}
        cls.panels = {p["id"]: p for p in ev.comparisons(cls.sources)}
        cls.outputs = build_digest.outputs()

    def test_same_denomination_opposite_order(self):
        for key, n, symbol, fit in [
            ("000", 1059, (607, 187), (834, 919)),
            ("001", 1093, (368, 148), (838, 942)),
            ("010", 1003, (139, 20), (732, 845)),
            ("100", 964, (8, 1), (113, 717)),
        ]:
            panel = self.panels["feynman-"+key]
            self.assertEqual(panel["n"], n)
            for index, expected in enumerate((symbol, fit)):
                self.assertEqual(tuple(r["scores"][index]["hits"] for r in panel["rows"]), expected)
            self.assertEqual(next(ev.ranking(panel, "symbolic"))[1]["method"], "AI Feynman 2.0")
            self.assertEqual(next(ev.ranking(panel, "fit"))[1]["method"], "Operon")
        self.assertEqual(next(ev.ranking(self.panels["strogatz-100"], "fit"))[1]["method"],
                         "AI Feynman 2.0")
        self.assertNotEqual(self.panels["feynman-000"]["n"], self.panels["field-feynman-000"]["n"])

    def test_missing_formula_changes_the_accuracy_population_only(self):
        panel = self.panels["xie-ai-feynman"]
        scores = {row["method"]: row["scores"][0]["value"] for row in panel["rows"]}
        self.assertEqual(panel["n"], 73)
        self.assertEqual(self.panels["xie-cost"]["n"], 74)
        self.assertAlmostEqual(scores["LLM-PySR"]-scores["PySR"], 5.61, places=2)
        self.assertTrue(all(value >= 0 for value in scores.values()))

    def test_false_comparisons_and_corrupt_data_are_rejected(self):
        for field, value in (("n", 0), ("n", True), ("study", "unknown"), ("budget", ""),
                             ("url", "javascript:void(0)")):
            panel = dict(self.panels["feynman-000"])
            panel[field] = value
            with self.assertRaises(ValueError):
                ev.validate(panel, self.sources)
        bad = deepcopy(self.panels["feynman-000"])
        bad["n"] += 1
        with self.assertRaises(ValueError):
            ev.validate(bad, self.sources)
        bad = deepcopy(self.panels["feynman-000"])
        bad["rows"].append(bad["rows"][0])
        with self.assertRaises(ValueError):
            ev.validate(bad, self.sources)
        for value in (math.nan, math.inf, -1, 111, True, None):
            bad = deepcopy(self.panels["transform"])
            bad["rows"][0]["scores"][0]["value"] = value
            with self.assertRaises(ValueError):
                ev.validate(bad, self.sources)
        with self.assertRaises(ValueError):
            list(ev.ranking(self.panels["evo"], "point10"))
        bad = dict(self.panels["evo"], study=next(r["id"] for r in self.sources.values()
                                                  if r["level"] == "abstract"))
        with self.assertRaises(ValueError):
            ev.validate(bad, self.sources)

    def test_equal_scores_tie_and_an_error_is_minimized(self):
        panel = dict(self.panels["materials"])
        panel["rows"] = [ev.method("Test", str(i), v) for i, v in enumerate((.21, .12, .12, .121))]
        ranked = list(ev.ranking(panel, "ood_rmse"))
        self.assertEqual([r[0] for r in ranked], [1, 1, 3, 4])
        self.assertEqual([r[2]["value"] for r in ranked], [.12, .12, .121, .21])
        self.assertEqual(list(ev.ranking(self.panels["evo"], "seconds"))[0][2]["value"], 8)

    def test_every_exported_row_matches_one_source_cell(self):
        got = list(csv.DictReader(StringIO(self.outputs["data/benchmarks_leaderboard.csv"])))
        want = {}
        for p in self.panels.values():
            for i, metric in enumerate(p["metrics"]):
                for r in p["rows"]:
                    key = (p["id"], metric["id"], r["method"], r["config"])
                    value = r["scores"][i]["value"]
                    sign = 1 if metric["direction"] == "higher" else -1
                    position = 1 + sum(sign * (other["scores"][i]["value"] - value) > 0
                                       for other in p["rows"])
                    self.assertNotIn(key, want)
                    want[key] = (value, position, p["n"], self.sources[p["study"]]["url"])
        for item in got:
            key = tuple(item[k] for k in ("comparison", "metric_id", "method", "configuration"))
            value, rank, n, url = want.pop(key)
            self.assertEqual((float(item["value"]), int(item["rank"]), int(item["n"]), item["source_url"]),
                             (value, rank, n, url))
        self.assertFalse(want)
        self.assertEqual(len(got), sum(len(p["metrics"])*len(p["rows"]) for p in self.panels.values()))

    def test_offline_site_and_downloads(self):
        for path, document in self.outputs.items():
            self.assertEqual((ev.ROOT / path).read_bytes(), document.encode("utf-8"), path)
        html = self.outputs["index.html"]
        parser = Page()
        parser.feed(html)
        self.assertFalse(parser.external_assets)
        for path in parser.links:
            parts = urlsplit(path)
            if parts.scheme:
                self.assertEqual(parts.scheme, "https")
            elif parts.path:
                self.assertTrue((ev.ROOT / unquote(parts.path)).is_file(), path)
            elif parts.fragment.startswith("board/"):
                _, panel, metric = parts.fragment.split("/")
                self.assertIn(metric, [m["id"] for m in self.panels[panel]["metrics"]])
            else:
                self.assertIn(parts.fragment, parser.ids)
        start = '<script type="application/json" id="dataset">'
        content = json.loads(html.split(start)[1].split("</script>")[0])
        self.assertEqual({p["id"] for p in content["panels"]}, self.panels.keys())
        self.assertEqual({p["id"] for p in content["papers"]}, self.sources.keys())
        self.assertEqual(content["agents"], paper_agents.manifest(self.sources))
        svg = ET.fromstring(self.outputs["assets/srbench-paired.svg"])
        self.assertEqual(len(svg.findall(".//{*}g/{*}title")), 16)
        self.assertEqual(len(svg.findall(".//{*}polyline")), 4)

    def test_all_ranked_papers_have_a_checked_reading_edition(self):
        refs = paper_agents.manifest(self.sources)
        self.assertFalse(set(p["study"] for p in self.panels.values()) - refs.keys())
        for key, record in refs.items():
            if self.sources[key]["venue"] != "arXiv":
                self.assertNotIn("arxiv", record["edition"].lower())
            self.assertNotRegex(json.dumps(record), r"[A-Za-z]:[/\\]")
        self.assertEqual(len(refs["srbench21"]["sha256"]), 2)
        self.assertEqual(len(refs["af2"]["sha256"]), 2)

    def test_side_effect_free_empty_lookup(self):
        with self.assertRaises(ValueError):
            list(paper_agents.excerpts(ev.ROOT, "", 2))
        with self.assertRaises(ValueError):
            paper_agents.verified_entry(ev.ROOT, "../bad")

    def test_exported_tables_link_every_study(self):
        md = self.outputs["LEADERBOARD.md"]
        ids = re.findall(r'<a id="panel-([^"]+)"></a>', md)
        self.assertCountEqual(ids, self.panels)
        for p in self.panels.values():
            self.assertIn(p["locator"], md)
            self.assertIn(p["budget"], md)
            self.assertIn(self.sources[p["study"]]["url"], md)
