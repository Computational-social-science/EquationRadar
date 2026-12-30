"""Test the publication gate for the frozen aggregate speech finding."""

import json
from pathlib import Path
import unittest

from scripts.word_finding import _validate


class WordFindingValidationTests(unittest.TestCase):
    def setUp(self):
        folder = Path(__file__).resolve().parents[1] / "data/phase1"
        self.record = json.loads((folder / "speech.json").read_text(encoding="utf-8"))
        self.design = (folder / "speech_design.json").read_bytes()

    def test_accepts_frozen_record(self):
        self.assertEqual(_validate(self.record, self.design), self.record["sets"])

    def test_rejects_wrong_design(self):
        with self.assertRaises(ValueError):
            _validate(self.record, b"different design")

    def test_rejects_wrong_study(self):
        self.record["study"] = "other"
        with self.assertRaises(ValueError):
            _validate(self.record, self.design)

    def test_rejects_extra_set(self):
        self.record["sets"]["extra"] = self.record["sets"]["first"]
        with self.assertRaises(ValueError):
            _validate(self.record, self.design)

    def test_rejects_inconsistent_coverage(self):
        parts = self.record["sets"]["first"]["lag_one_partitions"]
        coverage = parts["coverage"]
        for field, value in (
            ("status", "unavailable"),
            ("opportunities", coverage["opportunities"] + 1),
            ("classified_opportunities", coverage["classified_opportunities"] - 1),
        ):
            with self.subTest(field=field):
                parts["coverage"] = {**coverage, field: value}
                with self.assertRaises(ValueError):
                    _validate(self.record, self.design)

    def test_rejects_zero_primary_denominator(self):
        group = self.record["sets"]["first"]
        group["word_count"] = group["recording_count"]
        for row in group["lag_one_partitions"].values():
            row["opportunities"] = 0
        group["lag_one_partitions"]["coverage"]["classified_opportunities"] = 0
        group["lags"]["1"]["opportunities"] = 0
        with self.assertRaises(ValueError):
            _validate(self.record, self.design)

    def test_rejects_negative_primary_gap_for_the_first_set(self):
        group = self.record["sets"]["first"]
        primary = group["lags"]["1"]
        group["lag_one_partitions"]["within_unit"]["m1_expected_count"] += 500
        primary["m1_expected_count"] += 500
        primary["deviation_vs_m1_per_10000"] = (
            10000 * (primary["observed_count"] - primary["m1_expected_count"]) / primary["opportunities"]
        )
        with self.assertRaises(ValueError):
            _validate(self.record, self.design)

    def test_rejects_inconsistent_primary_intervals(self):
        for group, interval in (
            ("first", [-17.5, 31]),
            ("first", [35, 20]),
            ("first", [10, float("inf")]),
            ("reserved", [-15, 0]),
            ("reserved", [1, 16]),
            ("reserved", [float("nan"), 16]),
        ):
            with self.subTest(group=group, interval=interval):
                self.record["sets"][group]["lags"]["1"]["bootstrap_interval_per_10000"] = interval
                with self.assertRaises(ValueError):
                    _validate(self.record, self.design)
