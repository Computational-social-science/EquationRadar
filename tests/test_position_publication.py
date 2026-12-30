"""Cross-check the offline position release against the sealed public evidence."""

from __future__ import annotations

import csv
import hashlib
from io import StringIO
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import position_publication as page
from scripts.word_finding import word_material

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "data/phase1"


def read(name):
    return json.loads((PHASE / name).read_bytes())


class PositionPublicationTests(unittest.TestCase):
    def test_independent_check_of_reported_shares(self):
        original = read("speech.json")["sets"]
        report = (ROOT / "outputs/equation-evaluation-scales.md").read_text(encoding="utf8")
        view = (ROOT / "index.html").read_text(encoding="utf8")
        for group, value in read("speaker.json")["sets"].items():
            parts = value["lag_one_partitions"]
            same, changed = parts["across_units_same_speaker"], parts["across_speakers"]
            counts = same["opportunities"] + changed["opportunities"]
            excess = same["observed_count"] - same["m2_expected_count"]
            other = changed["observed_count"] - changed["m2_expected_count"]
            for ratio in (same["opportunities"] / counts, excess / (excess + other)):
                self.assertIn(f"{ratio:.0%}", view)
                self.assertIn(f"{ratio:.1%}", report)
            prior = original[group]["lag_one_partitions"]
            shifts = [prior[label]["m1_expected_count"] - part["m2_expected_count"]
                      for label, part in parts.items()]
            net = math.fsum(shifts)
            inside = prior["within_unit"]["m1_expected_count"] - parts["within_unit"]["m2_expected_count"]
            self.assertIn(f"{inside/net:.1%}", report)
            self.assertAlmostEqual(1e4 * net / value["lags"]["1"]["opportunities"],
                                   value["paired_shift"]["deviation_m2_minus_m1_per_10000"])

    def test_rejects_one_changed_byte_at_every_release_link(self):
        raw = Path.read_bytes
        for name in ("speaker.json", "speaker_design.json", "speaker_support.json", "position_design.json",
                     "position_fit_seal.json", "position_summary.json", "position_trials.jsonl",
                     "position_support.json"):
            path = PHASE / name

            def changed(source, selected=path):
                return raw(source) + (b" " if source == selected else b"")

            publish = word_material if name.startswith("speaker") else page.material
            with self.subTest(name=name), patch.object(Path, "read_bytes", changed):
                with self.assertRaisesRegex(ValueError, "Reviewed release differs"):
                    publish(ROOT)

    def test_range_accounting_matches_both_pooled_scores_and_print_figure(self):
        chart, _, _, figure = page.material(ROOT)
        self.assertIn(figure, chart)
        diagnosis = read("position_support.json")
        for arm in ("position", "crossings"):
            share = diagnosis["arms"][arm]["operon"]["x1_exterior_sse_share"]
            self.assertIn(f"{share:.1%}", chart)
        diagnosis["crossings_minus_position_pooled_mse"]["operon"]["x1_exterior"] += 1
        with patch.object(page, "artifact", return_value=diagnosis), self.assertRaises(ValueError):
            page._diagnostic(ROOT, read("position_summary.json"))

    def test_each_job_and_profile_has_a_unique_source(self):
        chart, summ, score_lines, _ = page.material(ROOT)
        curves = list(csv.DictReader(StringIO(summ)))
        attempts = list(csv.DictReader(StringIO(score_lines)))
        log = [json.loads(line) for line in (PHASE / "position_trials.jsonl").read_bytes().splitlines()]
        summary = read("position_summary.json")
        seal = read("position_fit_seal.json")
        self.assertEqual(len(log), 34)
        self.assertEqual(len({r["run_id"] for r in attempts}), 34)
        self.assertEqual(len(curves), 20)
        self.assertEqual(chart.count('class="ep-fit"'), 34)
        self.assertEqual(chart.count('class="ep-panel"'), 2)
        for entry, trial, record in zip(attempts, log, seal["records"], strict=True):
            frozen = json.dumps(trial["record"], indent=2, ensure_ascii=False) + "\n"
            self.assertEqual(hashlib.sha256(frozen.encode()).hexdigest(), record["training_record_sha256"])
            self.assertEqual(entry["run_id"], record["run_id"])
            self.assertEqual(entry["score_status"], trial["status"])
            self.assertEqual(float(entry["wall_sec"]), trial["record"]["fit"]["elapsed_s"])
            self.assertEqual(entry["fit_status"], record["status"])
            for row in curves:
                channel = row[entry["run_id"]]
                if trial["status"] == "ok":
                    scores = trial["metrics"][row["set"]]
                    self.assertEqual(float(channel), scores["by_bin"][int(row["position_bin"]) - 1])
                    self.assertEqual(float(entry[row["set"] + "_rmse"]), scores["rmse"])
                else:
                    self.assertEqual(channel, "")
                    self.assertEqual(entry["reserved_rmse"], "")
                    self.assertTrue(entry["failure"])
        for label, measurements in read("speaker.json")["sets"].items():
            subset = [row for row in curves if row["set"] == label]
            for entry, source in zip(subset, measurements["position_bins"], strict=True):
                self.assertEqual(int(entry["position_bin"]), source["bin"])
                self.assertEqual(float(entry["mean_observed_per_10000"]), source["observed"])
                self.assertAlmostEqual(float(entry["training_mean"]), seal["mean"], places=10)
                self.assertEqual(int(entry["eligible_pairs"]), source["pairs"])
                self.assertEqual(int(entry["observed_matches"]), source["matches"])
                for reference in ("m1", "m2"):
                    estimate = summary["controls"][reference][label]["by_bin"][source["bin"] - 1]
                    self.assertAlmostEqual(float(entry["mean_" + reference + "_per_10000"]), estimate)

    def test_missing_fit_is_not_zero_and_zero_is_not_missing(self):
        self.assertEqual(page._stat(None), "Incomplete")
        self.assertEqual(page._stat({"median": 0}), "0.00")
        self.assertEqual(page._contrast(None), "Unavailable")
        self.assertIn("+0.00", page._contrast({"difference": 0, "interval_95": [-1, 1]}))

    def test_broken_profile_identity_is_rejected(self):
        observed = [{"observed": 1., "recordings": 14} for _ in range(10)]
        ok = dict(by_bin=[2.] * 10, rmse=2., curve_rmse=1., between_recording_rmse=math.sqrt(3.),
                  mae=1.5, outside=0)
        page._check_score(ok, observed)
        for tweak in ({"rmse": 0.}, {"by_bin": [3.] * 10}, {"outside": 141},
                      {"mae": 3.}, {"by_bin": [float("nan")] * 10}):
            with self.subTest(tweak=tweak), self.assertRaises(ValueError):
                page._check_score({**ok, **tweak}, observed)
