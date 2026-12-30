"""Known answers, deliberate mistakes and paired reconstruction for M2."""

from copy import deepcopy
from fractions import Fraction
from itertools import pairwise
import unittest

from bench_harness.sbc_words import _parse_recording
from bench_harness.speaker_support import support
from bench_harness.speech_summary import summarize_recordings
from scripts import measure_bounds as frozen
from scripts import measure_speaker as study
from scripts.boundary_ranges import report_set
from scripts.speaker_inference import decision, position_summary, summarize
from scripts.speaker_pairs import check_positions, feasibility, measure_record, summarize_support
from scripts.speaker_reference import reference_order
from scripts.verify_speaker import check_case
from bench_harness.word_order import adjacent_expectations


def sample(bad=False):
    end = b"5" if bad else b"7"
    return (b"@Begin\n*P:\tA A B\x150_5\x15 A B B\x156_" + end
            + b"\x15\n*Q:\tB A A\x158_12\x15\n*P:\tB B A A\x1512_15\x15\n@End")


def evidence():
    records, rows, gates, audits = [], [], [], []
    for i, affected in enumerate((False, True, False, False)):
        raw = sample(affected)
        record = _parse_recording(f"synthetic{i}", raw)
        records.append(record)
        rows.append(measure_record(record, raw, affected))
        gates.append(feasibility(record, raw, affected))
        audits.append(frozen.audit_marks(raw, record))
    baseline = summarize_recordings(records, 301201)
    audit = {k: sum(a[k] for a in audits) for k in audits[0]}
    old = report_set([r.m1 for r in rows], baseline, audit)
    return rows, baseline, audit, old, summarize_support(gates), 301201


class SpeakerStudyTests(unittest.TestCase):
    def test_integrated_controls(self):
        study.controls()

    def test_reject_changed_signature_and_lost_edge(self):
        matches = (1, 0, Fraction(1, 2), Fraction(1, 2), Fraction(1, 2))
        expected = tuple(map(Fraction, matches))
        check_case("AABABB", "112212", 2, expected)
        with self.assertRaisesRegex(RuntimeError, "Order count"):
            check_case("AABABB", "111111", 2, expected)
        with self.assertRaisesRegex(RuntimeError, "Exact probabilities"):
            check_case("AABABB", "112212", 2, expected[:-1])

    def test_support_needs_more_than_movable_edges(self):
        codes = "112212"
        mask = [a == b for a, b in pairwise(codes)]
        items = []
        for x in ("AABABB", "AABBBA"):
            witness = support(x, codes, mask)
            witness["within"]["pairs"] = sum(mask)
            witness["across"]["pairs"] = len(mask) - sum(mask)
            items.append({"tier": witness, "segment": witness})
        gate = summarize_support(items)
        self.assertFalse(gate["tier"]["within"]["sufficient"])
        gate = summarize_support(items * 2)
        self.assertTrue(gate["tier"]["within"]["sufficient"])
        self.assertGreater(gate["tier"]["across"]["movable_pairs"], 0)
        self.assertFalse(gate["tier"]["across"]["sufficient"])
        self.assertFalse(gate["sufficient"])

    def test_gate_handles_zero_tolerance_and_reversal(self):
        pair = {"within_unit": [-2, -1], "across": [1, 3]}
        bounds = {"tier": dict(pair), "segment": dict(pair)}
        self.assertEqual(decision(bounds, 10000, False), "insufficient_variation")
        self.assertEqual(decision(bounds, 10000, True), "both_signs_preserved")
        bounds["segment"]["within_unit"] = [-1, -1e-8]
        self.assertEqual(decision(bounds, 10000, True), "unresolved")
        bounds["tier"]["across"] = [-4, -1]
        self.assertEqual(decision(bounds, 10000, True), "pattern_contradicted")
        for rule in bounds:
            bounds[rule] = {"within_unit": [1, 2], "across": [-4, -1]}
        self.assertEqual(decision(bounds, 10000, True), "both_signs_reversed")
        bounds["tier"]["across"] = [1, -1]
        with self.assertRaisesRegex(RuntimeError, "Invalid bounds"):
            decision(bounds, 10000, True)

    def test_changed_fraction_and_shifted_bin_are_detected(self):
        raw = sample()
        record = _parse_recording("synthetic", raw)
        m = measure_record(record, raw, False)
        reverse = reference_order(record.words, record.speakers).probabilities
        p1 = tuple(adjacent_expectations(record.words))
        wrong = deepcopy(m.bins)
        for row in wrong:
            row["x2"] *= 10000
        with self.assertRaisesRegex(RuntimeError, "Position summary"):
            check_positions(wrong, record, reverse, p1)
        with self.assertRaisesRegex(RuntimeError, "Position labels"):
            position_summary(m.bins[1:] + m.bins[:1])

    def test_joint_replay_with_uncertainty(self):
        inputs = evidence()
        result, rows = summarize(*inputs)
        self.assertEqual(len(rows), 40)
        self.assertEqual(sum(r["matches"] for r in rows), 24)
        self.assertEqual(result["lags"]["1"]["opportunities"], 48)
        self.assertEqual(result["boundaries"]["status"], "bounded")
        self.assertEqual(result["decision"], "insufficient_variation")
        self.assertFalse(result["preserved_after_each_omission"])
        self.assertNotIn("within_decision", result["boundaries"])
        self.assertEqual(inputs[4]["segment"]["certified_recordings"], 3)
        self.assertNotIn("m1_expected_count", repr(result))
        self.assertNotIn("synthetic", repr(result))
        old = inputs[1]["lags"]["1"]["deviation_vs_m1_per_10000"]
        now = result["lags"]["1"]["deviation_vs_m2_per_10000"]
        self.assertAlmostEqual(now-old, result["paired_shift"]["deviation_m2_minus_m1_per_10000"])
        for table in result["contributions_per_10000"].values():
            for j in (0, 1):
                self.assertAlmostEqual(table["within_unit"][j] + table["across"][1-j], now)
        inputs[3]["within_residual_bounds"][0] -= 0.01
        with self.assertRaisesRegex(RuntimeError, "M1 envelope"):
            summarize(*inputs)


if __name__ == "__main__":
    unittest.main()
