"""Offline controls for the frozen Chwirut1 aggregate and companion figure."""

from hashlib import sha256
import math
from pathlib import Path
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from bench_harness.metrics import evaluate
from scripts import response_figure as figure

NS = {"s": "http://www.w3.org/2000/svg"}


class ResponseFigureTests(unittest.TestCase):
    def setUp(self):
        self.split, self.expression, self.holdout = figure.records()
        self.data = figure.SUMMARY.read_bytes()
        self.rows = figure.decode_summary(self.data)

    def test_frozen_counts_and_group_balanced_rmse(self):
        development = [row for row in self.rows if row.split == figure.DEVELOPMENT]
        heldout = [row for row in self.rows if row.split == figure.HELDOUT]
        self.assertEqual((len(development), sum(row.n for row in development)), (17, 180))
        self.assertEqual((len(heldout), sum(row.n for row in heldout)), (5, 34))
        self.assertEqual([row.distance for row in heldout], [4.75, 5, 5.25, 5.75, 6])
        self.assertEqual((development[0].min, development[0].max), (66.7, 92.9))
        self.assertEqual(sha256(self.data).hexdigest(), figure.SUMMARY_SHA256)

        rmse = figure.verify(self.rows, self.split, self.expression, self.holdout)
        self.assertAlmostEqual(rmse, self.holdout["group_balanced_rmse"], places=12)
        residuals_only = math.sqrt(math.fsum(row.residual**2 for row in heldout) / len(heldout))
        self.assertGreater(rmse, residuals_only)

    def test_changed_static_csv_is_rejected_even_with_same_fit_score(self):
        wrong_range = self.data.replace(b",66.7,", b",65.7,", 1)
        self.assertNotEqual(wrong_range, self.data)
        with self.assertRaisesRegex(ValueError, "summary SHA-256 mismatch"):
            figure.decode_summary(wrong_range)

    def test_unverified_observation_bytes_are_rejected_before_parsing(self):
        with self.assertRaisesRegex(ValueError, "source CSV SHA-256 mismatch"):
            figure.summarize(b"x,y\n0.5,92.9\n", self.split, self.expression)

    def test_portable_svg_is_accessible_and_needs_only_frozen_records(self):
        reads = {
            figure.ROUTE / "split.json", figure.ROUTE / "model.json",
            figure.ROUTE / "result.json", figure.SUMMARY,
        }
        read_bytes = Path.read_bytes

        def assert_frozen_read(file):
            self.assertIn(file, reads)
            reads.remove(file)
            return read_bytes(file)

        with patch.object(Path, "read_bytes", assert_frozen_read):
            svg = figure.vector()
        self.assertFalse(reads)
        root = ElementTree.fromstring(svg.encode("utf-8"))
        self.assertEqual(root.get("role"), "img")
        for identifier in root.get("aria-labelledby").split():
            self.assertIsNotNone(root.find(f"*[@id='{identifier}']"))
        self.assertIn("(34 measurements)", root.find("s:desc", NS).text)
        self.assertIn("Group-balanced root mean squared error is 1.75", root.find("s:desc", NS).text)
        self.assertEqual(len(root.findall("s:g[@class='observed development']", NS)), 17)
        self.assertEqual(len(root.findall("s:g[@class='observed held-out']", NS)), 5)
        for node in root.iter():
            self.assertIn(node.tag.split("}")[-1],
                          {"svg", "title", "desc", "rect", "text", "path", "polyline", "g", "circle"})
            self.assertNotIn("href", " ".join(node.attrib))
            self.assertNotIn("url(", " ".join(node.attrib.values()))

    def test_rendered_fit_and_residual_labels_match_frozen_model(self):
        root = ElementTree.fromstring(figure.vector())
        for identifier, low, high in (
            ("fit-development", 0.5, 4.25), ("fit-extrapolation", 4.25, 6),
        ):
            curve = root.find(f"s:polyline[@id='{identifier}']", NS)
            self.assertEqual(bool(curve.get("stroke-dasharray")), identifier == "fit-extrapolation")
            points = [tuple(map(float, point.split(","))) for point in curve.get("points").split()]
            self.assertEqual(len(points), 101)
            for index, (x, y) in enumerate(points):
                distance = low + (high - low) * index / 100
                self.assertAlmostEqual(x, 75 + (distance - 0.4) / 5.72 * 611, delta=0.000501)
                fit = 292 - 2.09 * evaluate(self.expression, {"x0": distance})
                self.assertAlmostEqual(y, fit, delta=0.000501)

        labels = root.findall("s:g[@class='residual']/s:text", NS)
        self.assertEqual([element.text for element in labels],
                         ["+0.53", "−1.68", "+0.12", "−0.19", "−1.10"])


if __name__ == "__main__":
    unittest.main()
