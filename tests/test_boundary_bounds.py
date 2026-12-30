"""All 64 binary strings, exact conditional orders and arbitrary cuts of each tier."""

from fractions import Fraction
import json
from itertools import product
import math
import unittest

from bench_harness.sbc_words import _parse_recording
from bench_harness.speech_summary import summarize_recordings
from scripts import measure_bounds as runner
from scripts.verify_boundary_extrema import reference_vector, verify_extrema
from scripts.boundary_ranges import Record, decision, influence, signed_ranges, valid_record
from scripts.boundary_tables import EPS
from scripts.measure_bounds import audit_marks, controls, verify_unknown

TEXT = ("@Begin\n*P:\t{} {}\x150_8\x15\n\t{} {} {} {}\x1510_9\x15\n@End\n")


def signature(words):
    return tuple((words.count(c), words.index(c) if c in words else None) for c in "AB")


def cuts(seq, corpus):
    peers = [c for c in corpus if signature(c) == signature(seq)]
    weights = [int(seq[j] == seq[j+1]) - Fraction(sum(p[j] == p[j+1] for p in peers), len(peers))
               for j in range(len(seq)-1)]
    return [sum(w for w, keep in zip(weights, mask, strict=True) if keep)
            for mask in product((0, 1), repeat=len(weights))]


def cell(n, hits, expected):
    return {"opportunities": n, "observed_count": hits, "m1_expected_count": expected}


def trusted():
    return valid_record({"inside": cell(4, 0, 1), "moved": cell(1, 1, .25),
                         "same": cell(1, 0, .25), "change": cell(2, 1, .5)})


class BoundaryBoundTests(unittest.TestCase):
    def test_full_controls(self):
        controls()

    def test_all_cut_masks(self):
        strings = list(product("AB", repeat=6))
        comparisons = 0
        for seq in strings:
            raw = TEXT.format(*seq).encode()
            rec = _parse_recording("synthetic", raw)
            self.assertEqual(audit_marks(raw, rec)["affected_recordings"], 1)
            observed, gap, drift = verify_unknown(rec)
            values = cuts(seq, strings)
            self.assertAlmostEqual(observed.lower, float(min(values)), delta=1e-10)
            self.assertAlmostEqual(observed.upper, float(max(values)), delta=1e-10)
            self.assertLess(float(gap), 1e-10)
            self.assertLess(float(drift), 1e-18)
            self.assertIsNone(observed.exact)
            comparisons += len(values)
        self.assertEqual(comparisons, 2048)

    def test_zero_imputation_can_reverse_the_answer(self):
        self.assertEqual(decision(-1, -1, -1, informative=True), "deficit_preserved")
        self.assertEqual(decision(-1, -3, 2, informative=True), "unresolved")
        for endpoint in (-EPS, 0, EPS):
            self.assertEqual(decision(-1, -2, endpoint, informative=True), "unresolved")
        self.assertEqual(decision(-1, -3, -1, informative=False), "unresolved")
        self.assertEqual(decision(-1, .5, 1, informative=True), "sign_reversal")
        with self.assertRaises(ValueError):
            decision(-1, math.nan, 1, informative=True)

    def test_complementary_endpoints(self):
        g = {"within_residual_bounds": [-4, -1]}
        base = {"lags": {"1": cell(100, 7, 6)},
                "lag_one_partitions": {"across_speakers": cell(20, 2, 1.5)}}
        result = signed_ranges(g, base)
        self.assertEqual(result["within_unit"], (-400, -100))
        self.assertEqual(result["across"], (200, 500))
        self.assertEqual(result["across_units_same_speaker"], (150, 450))

    def test_omit_one_recomputes_denominator_and_admissibility(self):
        good = trusted()
        bad = Record(good.tier, -1.25, 1., None)
        self.assertIsNone(influence([bad, good]))
        nothing_moved = valid_record({"inside": cell(1, 0, .5), "moved": cell(0, 0, 0),
                                      "same": cell(1, 0, 0), "change": cell(0, 0, 0)})
        self.assertIsNone(influence([nothing_moved, good]))
        self.assertEqual(influence([good, good])["segment"]["within"], [-1250., -1250.])
        self.assertEqual(influence([good, good, bad])["segment"]["within"], [-1406.25, 0.])

    def test_mixed_and_complete_replays(self):
        cases = {t["id"]: t["chat"].encode() for t in json.loads(runner.strict.CASES.read_bytes())}
        always = ["mixed_boundaries", "overlapping_time_marks", "zero_duration_interval"]
        for final in ("mixed_boundaries", "negative_duration"):
            records, results, vectors = [], [], []
            for name in always + [final]:
                raw = cases[name]
                rec = _parse_recording(f"synthetic{len(records)}", raw)
                bad = bool(audit_marks(raw, rec)["affected_recordings"])
                result = verify_unknown(rec)[0] if bad else valid_record(runner.strict.verify_routes(rec, raw)[0])
                records.append(rec)
                results.append(result)
                vectors.append(reference_vector(rec, raw, affected=bad))
            base = summarize_recordings(iter(records), 301201)
            affected = int(final == "negative_duration")
            summary = runner.report_set(results, base, {"affected_recordings": affected})
            self.assertEqual(summary["atoms"] is None, bool(affected))
            self.assertIsNotNone(summary["leave_one_out_per_10000"])
            self.assertLess(max(verify_extrema(vectors, summary)), 1e-8)
            summary["within_residual_bounds"][1] += .01
            with self.assertRaises(ValueError):
                verify_extrema(vectors, summary)
