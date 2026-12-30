"""Exercise the SVG renderer entirely with synthetic aggregate fixtures."""

import copy
import unittest
from xml.etree import ElementTree as ET

from scripts.position_vector import vector


NS = {"s": "http://www.w3.org/2000/svg"}
ARMS = ("position", "crossings")
METHODS = ("linear", "linear_no_position", "pysr", "aifeynman", "operon")
SEEDS = (301211, 301212, 301213, 301214, 301215)


def fixture():
    data = {"sets": {"first": [{"bin": i, "observed": 8000} for i in range(1, 11)],
                     "reserved": [{"bin": i, "observed": 10 + i} for i in range(1, 11)]}}
    controls = {key: {"reserved": {"curve_rmse": 4, "rmse": 18}}
                for key in ("mean", "m1", "m2")}
    report = {"controls": controls, "arms": {}}
    trials = []
    for index, arm in enumerate(ARMS):
        report["arms"][arm] = {}
        for method in METHODS:
            seeds = SEEDS[:1] if method.startswith("linear") else SEEDS
            report["arms"][arm][method] = {
                "planned": len(seeds), "scored": len(seeds),
                "curve_rmse": {"median": 2 + index}, "rmse": {"median": 16 + index},
            }
            for seed in seeds:
                by_bin = [i + 12 + index + (seed - SEEDS[0]) * 100 for i in range(1, 11)]
                trials.append({"record": {"arm": arm, "method": method, "seed": seed}, "status": "ok",
                               "metrics": {"reserved": {"by_bin": by_bin}}})
    return data, report, trials


def group(svg, letter):
    return svg.find(f"s:g[@id='panel-{letter}']", NS)


def series(panel, method):
    return panel.find(f"s:g[@data-method='{method}']", NS)


def texts(parent):
    return [t.text for t in parent.iterfind(".//s:text", NS)]


def fail(trial):
    trial.update(status="failed", metrics={})


class PositionVectorTests(unittest.TestCase):
    def test_complete_schedules_and_distinct_part4_estimands(self):
        data, report, trials = fixture()
        before = copy.deepcopy((data, report, trials))
        result = vector(data, report, trials)
        self.assertEqual((data, report, trials), before)
        self.assertEqual(vector(data, report, trials), result)
        svg = ET.fromstring(result)
        self.assertEqual(svg.attrib["width"], "183mm")
        self.assertEqual(svg.attrib["role"], "img")
        self.assertIn("across all 140", svg.find("s:desc", NS).text)
        self.assertIn("Repeats per 10,000 adjacent pairs", result)
        for tag in ("script", "image", "foreignObject", "use"):
            self.assertIsNone(svg.find(f".//s:{tag}", NS))
        self.assertEqual(svg.find("s:rect", NS).attrib["fill"], "white")
        self.assertNotIn("8000", texts(svg))

        for letter in "ab":
            panel = group(svg, letter)
            self.assertEqual(texts(panel)[0], letter)
            self.assertEqual(panel.find("s:text", NS).attrib["font-size"], "8")
            self.assertEqual(panel.find("s:text", NS).attrib["font-weight"], "bold")
            for method in ("observed", "linear", "pysr", "aifeynman", "operon"):
                curve = series(panel, method).find("s:polyline", NS)
                self.assertEqual(len(curve.attrib["points"].split()), 10)
            self.assertIsNone(series(panel, "linear_no_position"))
        self.assertEqual(texts(group(svg, "a"))[2:], texts(group(svg, "b"))[2:])
        for letter, median in zip("cd", (["2.00", "16.00"], ["3.00", "17.00"]), strict=True):
            self.assertIn("10 means", texts(group(svg, letter)))
            self.assertIn("140 rates", texts(group(svg, letter)))
            self.assertEqual(texts(series(group(svg, letter), "mean")), ["Training mean", "4.00", "18.00"])
            self.assertEqual(texts(series(group(svg, letter), "linear_no_position")),
                             ["OLS without position", *median])
            self.assertEqual(texts(series(group(svg, letter), "pysr")), ["PySR", *median])

        # A later seed may have a distant mean, but the selected curve is fixed.
        trials[-1]["metrics"]["reserved"]["by_bin"] = [1e7] * 10
        self.assertEqual(vector(data, report, trials), result)

    def test_partial_summary_and_unavailable_first_seed(self):
        data, report, trials = fixture()
        row = report["arms"]["position"]["pysr"]
        row.update(scored=4, rmse=None, curve_rmse=None)
        fail(next(t for t in trials if t["record"] == {"arm": "position", "method": "pysr", "seed": 301211}))
        svg = ET.fromstring(vector(data, report, trials))
        self.assertIsNone(series(group(svg, "a"), "pysr"))
        self.assertIsNotNone(series(group(svg, "b"), "pysr"))
        self.assertIn("No curve for PySR", texts(group(svg, "a")))
        missing = series(group(svg, "c"), "pysr")
        self.assertEqual(texts(missing), ["PySR", "4/5 scored"])
        self.assertEqual([part.tag for part in missing], [f"{{{NS['s']}}}text"] * 2)

    def test_native_methods_without_scores(self):
        data, report, trials = fixture()
        for t in trials:
            if not t["record"]["method"].startswith("linear"):
                fail(t)
        for arm in ARMS:
            for method in ("pysr", "aifeynman", "operon"):
                report["arms"][arm][method].update(scored=0, rmse=None, curve_rmse=None)
        svg = ET.fromstring(vector(data, report, trials))
        for letter in "ab":
            self.assertIn("No curve for PySR, AI Feynman 2.0, Operon", texts(group(svg, letter)))
        for letter in "cd":
            self.assertEqual(texts(group(svg, letter)).count("0/5 scored"), 3)

    def test_adverse_profiles_are_not_clipped_and_nonfinite_means_fail(self):
        data, report, trials = fixture()
        values = [-2000, 12000] * 5
        trials[0]["metrics"]["reserved"]["by_bin"] = values
        svg = ET.fromstring(vector(data, report, trials))
        ticks = texts(group(svg, "a"))
        self.assertTrue(any(label.startswith("−") for label in ticks))
        self.assertEqual(ticks[2:], texts(group(svg, "b"))[2:])
        points = series(group(svg, "a"), "linear").find("s:polyline", NS).attrib["points"].split()
        self.assertGreater(float(points[0].split(",")[1]), float(points[1].split(",")[1]))
        values[0] = float("nan")
        with self.assertRaisesRegex(ValueError, "ten finite"):
            vector(data, report, trials)


if __name__ == "__main__":
    unittest.main()
