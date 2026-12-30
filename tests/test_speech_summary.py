"""Synthetic checks for the frozen human speech summaries."""

from dataclasses import replace
import json
import math
import unittest
from unittest.mock import patch

import numpy as np

from bench_harness import speech_summary, word_order
from bench_harness.sbc_words import SBCRecording
from bench_harness.speech_summary import summarize_recordings


def recording(
    identifier: str, words: str, speakers: tuple[int, ...] | None = None,
    units: tuple[int, ...] | None = None,
) -> SBCRecording:
    return SBCRecording(
        identifier, tuple(f"private-{word}" for word in words),
        (0,) * len(words) if speakers is None else speakers,
        (0,) * len(words) if units is None else units,
        {"main_tiers": 1 + (max(units) if units else 0)},
    )


class SpeechSummaryTests(unittest.TestCase):
    def test_aggregates_and_partitions_against_three_admissible_orders(self):
        # ABABA, ABAAB, ABBAA are the three orders with fixed A and B debuts.
        first = recording("private-first", "ABABA", (0, 0, 0, 1, 1), (0, 0, 1, 2, 2))
        second = recording("private-second", "AA")
        result = summarize_recordings(iter([first, second]), 301201)
        self.assertEqual(result["word_count"], 7)
        self.assertEqual(result["recording_count"], 2)
        self.assertEqual(result["reader_audit_totals"]["main_tiers"], 4)
        self.assertAlmostEqual(result["log2_orders_per_word"]["m0"], math.log2(10) / 7)
        self.assertAlmostEqual(result["log2_orders_per_word"]["m1"], math.log2(3) / 7)
        self.assertEqual(tuple(result["lags"]), ("1", "2", "4", "8", "16", "32"))
        lag_one = result["lags"]["1"]
        self.assertEqual(lag_one["opportunities"], 5)
        self.assertEqual(lag_one["observed_count"], 1)
        self.assertAlmostEqual(lag_one["m0_expected_count"], 2.6)
        self.assertAlmostEqual(lag_one["m1_expected_count"], 2)
        self.assertAlmostEqual(lag_one["observed_rate_per_10000"], 2000)
        self.assertAlmostEqual(lag_one["m0_rate_per_10000"], 5200)
        self.assertAlmostEqual(lag_one["m1_rate_per_10000"], 4000)
        self.assertAlmostEqual(lag_one["deviation_vs_m1_per_10000"], -2000)
        low, high = lag_one["bootstrap_interval_per_10000"]
        self.assertAlmostEqual(low, -2500)
        self.assertEqual(high, 0)
        self.assertEqual(result["direction"], "unresolved")

        for lag, opportunities, observed, expected in [("2", 3, 3, 4 / 3), ("4", 1, 1, 2 / 3)]:
            item = result["lags"][lag]
            self.assertEqual(item["opportunities"], opportunities)
            self.assertEqual(item["observed_count"], observed)
            self.assertAlmostEqual(item["m1_expected_count"], expected)
            self.assertNotIn("bootstrap_interval_per_10000", item)
        self.assertIsNone(result["lags"]["8"]["observed_rate_per_10000"])

        sensitivity = result["lag_one_sensitivity"]
        self.assertAlmostEqual(sensitivity["equal_recording_deviation_per_10000"], -1250)
        self.assertEqual(sensitivity["equal_recording_eligible_count"], 2)
        low, high = sensitivity["leave_one_out_deviation_range_per_10000"]
        self.assertAlmostEqual(low, -2500)
        self.assertEqual(high, 0)

        partitions = result["lag_one_partitions"]
        self.assertEqual(partitions["coverage"], {
            "status": "complete", "opportunities": 5, "classified_opportunities": 5, "fraction": 1.0,
        })
        for name, n, observed, expected in (
            ("within_unit", 3, 1, 4 / 3),
            ("across_units_same_speaker", 1, 0, 1 / 3),
            ("across_speakers", 1, 0, 1 / 3),
        ):
            column = partitions[name]
            self.assertEqual(column["opportunities"], n)
            self.assertEqual(column["observed_count"], observed)
            self.assertAlmostEqual(column["m1_expected_count"], expected)
            self.assertAlmostEqual(column["observed_mean"], observed / n)
            self.assertAlmostEqual(column["m1_expected_mean"], expected / n)
        self.assertNotIn("private-", json.dumps(result, allow_nan=False))

    def test_whole_recording_bootstrap_and_frozen_quantiles(self):
        # Unequal recording sizes and deviations distinguish a ratio of sums.
        shapes = (("ABABA", 4, -1), ("ABBAAA", 5, 1.25), ("ABCD", 3, 0))
        choices = [shapes[index % len(shapes)] for index in range(17)]
        records = [recording(str(index), words) for index, (words, _, _) in enumerate(choices)]
        result = summarize_recordings(records, 301202)
        rng = np.random.Generator(np.random.PCG64(301202))
        draws = rng.integers(0, len(records), size=(10_000, len(records)))
        ratios = sorted(10_000 * sum(choices[j][2] for j in draw)
                        / sum(choices[j][1] for j in draw) for draw in draws)
        for quantile, reported in zip((0.0125, 0.9875),
                                      result["lags"]["1"]["bootstrap_interval_per_10000"], strict=True):
            position = quantile * (len(ratios) - 1)
            index = int(position)
            exact = ratios[index] + (position - index) * (ratios[index + 1] - ratios[index])
            self.assertAlmostEqual(reported, exact)

    def test_strict_direction_thresholds_and_missing_denominators(self):
        for words, expected in (("ABABA", "supports"), ("ABBAA", "contradicts"), ("AAAA", "unresolved")):
            with self.subTest(words=words):
                result = summarize_recordings([recording("single", words)], 301201)
                self.assertEqual(result["direction"], expected)
                self.assertIsNone(result["lag_one_sensitivity"]["leave_one_out_deviation_range_per_10000"])

        result = summarize_recordings([recording("long", "ABABA"), recording("short", "B")], 301201)
        self.assertIsNone(result["lags"]["1"]["bootstrap_interval_per_10000"])
        self.assertIsNone(result["lag_one_sensitivity"]["leave_one_out_deviation_range_per_10000"])
        self.assertEqual(result["direction"], "unresolved")

        for records in ([], [recording("empty", "")], [recording("one", "A")]):
            result = summarize_recordings(records, 301201)
            self.assertEqual(result["lags"]["1"]["opportunities"], 0)
            self.assertIsNone(result["lags"]["1"]["deviation_vs_m1_per_10000"])
            self.assertIsNone(result["lags"]["1"]["bootstrap_interval_per_10000"])
            self.assertEqual(result["direction"], "unresolved")
            self.assertEqual(result["lag_one_partitions"]["coverage"]["status"], "unavailable")
            json.dumps(result, allow_nan=False)

    def test_incomplete_partition_is_unavailable(self):
        result = summarize_recordings([
            recording("aligned", "AAA"),
            recording("missing", "BAB", speakers=()),
        ], 301201)
        self.assertEqual(result["lags"]["1"]["opportunities"], 4)
        self.assertEqual(result["lag_one_partitions"]["coverage"], {
            "status": "unavailable", "opportunities": 4, "classified_opportunities": 2, "fraction": None,
        })
        self.assertIsNone(result["lag_one_partitions"]["within_unit"])

    def test_stops_on_inconsistent_cardinality_and_lag_accounting(self):
        item = recording("local", "ABABA")
        original = word_order.analyze(item.words)
        for update in ({"log2_counts": original.log2_counts + 1},
                       {"log2_fixed": original.log2_fixed + 1}):
            with self.subTest(update=update), patch.object(
                speech_summary, "analyze", return_value=replace(original, **update),
            ):
                with self.assertRaisesRegex(ArithmeticError, "counts disagree"):
                    summarize_recordings([item], 301201)
        invalid = {**original.lags, 1: replace(original.lags[1], opportunities=2)}
        with patch.object(speech_summary, "analyze", return_value=replace(original, lags=invalid)):
            with self.assertRaisesRegex(ArithmeticError, "opportunity"):
                summarize_recordings([item], 301201)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            summarize_recordings([item, item], 301201)


if __name__ == "__main__":
    unittest.main()
