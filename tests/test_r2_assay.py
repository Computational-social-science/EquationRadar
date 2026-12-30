"""Synthetic public-entry regressions for the bounded R2 assay."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bench_harness.r2_assay import (
    AuditError, evaluate, evaluate_files, judge_formula, make_example,
    manifest_bytes, records_bytes, training_payload,
)
from bench_harness.r2_ledger import object_sha256


class ExactJudgeTests(unittest.TestCase):
    def test_proves_identity_with_exact_coefficients(self):
        self.assertEqual(judge_formula("0.1*x+0.2*x", "0.3*x", [0, 2]), "exact")
        self.assertEqual(judge_formula("1.9997*x", "2*x", [0, 2]), "false_equality")
        self.assertEqual(judge_formula("x*(x-1)*(x-2)", "0", [0, 2]), "false_equality")

    def test_distinct_domain_diagnostics(self):
        self.assertEqual(judge_formula("x*x/x", "x", [1, 2]), "exact")
        self.assertEqual(judge_formula("x*x/x", "x", [0, 2]), "domain_hole")
        self.assertEqual(judge_formula("(x^2-2)/(x^2-2)", "1", [1, 2]), "domain_hole")
        self.assertEqual(judge_formula("1./(x^2-2)", "1", [1, 2]), "divergence")
        self.assertEqual(judge_formula("((x-1)^2)/((x-1)^3)", "1", [0, 2]), "divergence")
        self.assertEqual(judge_formula("(1/x)^0", "1", [-1, 1]), "domain_hole")
        self.assertEqual(judge_formula("sin(x)", "x", [0, 2]), "unresolved_proof")
        self.assertEqual(judge_formula("x.real", "x", [0, 2]), "syntax_error")
        with self.assertRaisesRegex(ValueError, "exponent bound"):
            judge_formula("x", "x", [0, "1e99999999999"])


class AssayTests(unittest.TestCase):
    def setUp(self):
        self.manifest, self.records = make_example()

    def test_archive_hit_does_not_replace_frozen_selection(self):
        record = self.records[0]
        record["selected"] = "x0+0.0003"
        record["archive"].append(record["selected"])
        report = evaluate(self.manifest, self.records)
        attempt = report["attempts"][record["slot_id"]]
        self.assertTrue(attempt["archive_hit"])
        self.assertFalse(attempt["joint"])
        self.assertEqual(attempt["selected"]["domain_verdict"], "false_equality")
        self.assertTrue(attempt["selected"]["bands"]["high"]["numeric_pass"])
        arm = report["strata"]["0"]["arms"]["router"]
        self.assertEqual((arm["scheduled"], arm["joint"], arm["archive_hits"]), (4, 3, 4))
        self.assertEqual(arm["families"]["family-1"]["scheduled"], 2)
        self.assertAlmostEqual(report["strata"]["0"]["contrast"]["estimate"], -0.25)

    def test_interior_hole_between_bands(self):
        record = self.records[0]
        record["selected"] = "x0*(x0-3)/(x0-3)"
        record["archive"].append(record["selected"])
        selected = evaluate(self.manifest, self.records)["attempts"][record["slot_id"]]["selected"]
        self.assertEqual(selected["domain_verdict"], "domain_hole")
        self.assertTrue(all(band["verdict"] == "exact" for band in selected["bands"].values()))
        self.assertFalse(selected["strict"])

    def test_divergence_on_one_outer_band(self):
        record = self.records[0]
        record["selected"] = "1/(x0-5)"
        record["archive"].append(record["selected"])
        bands = evaluate(self.manifest, self.records)["attempts"][record["slot_id"]]["selected"]["bands"]
        self.assertEqual(bands["high"]["verdict"], "divergence")
        self.assertEqual(bands["high"]["finite_predictions"], 1)
        self.assertEqual(bands["low"]["finite_predictions"], 2)
        self.assertEqual(bands["id"]["verdict"], "false_equality")

    def test_missing_both_arms_even_if_removed_from_schedule(self):
        def kept(record):
            return (record["case_id"], record["noise_sigma"], record["run_index"]) != ("case-1", "0.1", 0)

        self.manifest["schedule"] = list(filter(kept, self.manifest["schedule"]))
        self.records = list(filter(kept, self.records))
        manifest_id = object_sha256(self.manifest)
        for record in self.records:
            record["provenance"]["manifest_id"] = manifest_id
        result = evaluate(self.manifest, self.records)["strata"]
        self.assertTrue(result["0"]["verified"])
        self.assertFalse(result["0.1"]["verified"])
        self.assertIsNone(result["0.1"]["contrast"])
        self.assertEqual(result["0.1"]["denominator"], 8)
        self.assertEqual(result["0.1"]["observed_principals"]["delivered"], 6)
        self.assertEqual(result["0.1"]["scored_principals"], 0)
        self.assertEqual(len(result["0.1"]["issues"]), 2)

    def test_corrupted_seed_on_each_arm_blocks_clean_only(self):
        for record in self.records:
            if record["noise_sigma"] == "0" and record["run_index"] == 0:
                record["seed"] += 1
        result = evaluate(self.manifest, self.records)["strata"]
        self.assertFalse(result["0"]["verified"])
        self.assertTrue(result["0.001"]["verified"])

    def test_noisy_outcomes_do_not_move_clean_effect(self):
        clean_before = evaluate(self.manifest, self.records)["strata"]["0"]
        for record in self.records:
            if record["noise_sigma"] == "0.01":
                record.update(status="abstained", selected=None, reason="withheld_choice")
        result = evaluate(self.manifest, self.records)["strata"]
        self.assertEqual(result["0"], clean_before)
        self.assertEqual(result["0.01"]["arms"]["fixed"]["execution"]["abstained"], 4)

    def test_retry_never_supersedes_principal(self):
        principal = self.records[0]
        retry = deepcopy(principal)
        principal.update(status="failed", selected=None, reason="timeout", archive=[])
        retry.update(attempt=2, retry_of=1, retry_reason="timeout")
        self.records.append(retry)
        result = evaluate(self.manifest, self.records)
        self.assertTrue(result["strata"]["0"]["verified"])
        self.assertEqual(result["strata"]["0"]["arms"]["router"]["execution"]["failed"], 1)
        self.assertFalse(result["attempts"][principal["slot_id"]]["joint"])
        self.assertEqual(result["retries"][0]["status"], "delivered")
        self.records.pop(0)
        result = evaluate(self.manifest, self.records)
        self.assertFalse(result["strata"]["0"]["verified"])

    def test_rejects_duplicate_records_caps_and_exposure(self):
        for alteration in (
            {"usage": {"wall_clock_ms": 1001, "n_evals": 1, "candidate_rows": 1, "cpu_ms": 1, "rss_bytes": 1}},
            {"exposure": {**self.records[0]["exposure"], "outer_access": True}},
            {"provenance": {**self.records[0]["provenance"], "tier": "C0"}},
            {"score": {"joint": True}},
        ):
            with self.subTest(alteration=alteration):
                modified = [{**self.records[0], **alteration}, *self.records[1:]]
                self.assertFalse(evaluate(self.manifest, modified)["strata"]["0"]["verified"])
        self.assertFalse(evaluate(self.manifest, [*self.records, self.records[0]])["strata"]["0"]["verified"])

    def test_split_family_and_view_leakage(self):
        self.manifest["family_partitions"]["development"].append("family-1")
        with self.assertRaisesRegex(AuditError, "Family overlap"):
            evaluate(self.manifest, self.records)
        self.manifest["family_partitions"]["development"].pop()
        case = self.manifest["cases"]["case-1"]
        case["rows"]["low"][0]["group"] = case["rows"]["train"][0]["group"]
        case["split_sha256"] = object_sha256(case["rows"])
        with self.assertRaisesRegex(AuditError, "overlaps partitions"):
            evaluate(self.manifest, self.records)
        with self.assertRaisesRegex(AuditError, "identifiers"):
            training_payload([[1, 2], [2, "family-1"]])

    def test_frozen_file_bytes_and_recomputed_score(self):
        with TemporaryDirectory() as work:
            manifest = Path(work, "schedule.json")
            records = Path(work, "submissions.jsonl")
            manifest_raw = manifest_bytes(self.manifest)
            records_raw = records_bytes(self.records)
            manifest.write_bytes(manifest_raw)
            records.write_bytes(records_raw)
            pins = {
                "expected_manifest_sha256": sha256(manifest_raw).hexdigest(),
                "expected_records_sha256": sha256(records_raw).hexdigest(),
            }
            result = evaluate_files(manifest, records, **pins)
            expected_score = sha256(manifest_bytes(result)).hexdigest()
            self.assertEqual(result, evaluate_files(manifest, records, expected_score_sha256=expected_score, **pins))
            with self.assertRaisesRegex(AuditError, "recomputed score"):
                evaluate_files(manifest, records, expected_score_sha256="0" * 64, **pins)
            records.write_bytes(records_raw.replace(b'"seed":7', b'"seed":8', 1))
            with self.assertRaisesRegex(AuditError, "ledger SHA-256 mismatch"):
                evaluate_files(manifest, records, **pins)
            manifest.write_bytes(manifest_raw + b" ")
            with self.assertRaisesRegex(AuditError, "manifest SHA-256 mismatch"):
                evaluate_files(manifest, records, **pins)

    def test_duplicate_keys_nonfinite_and_truncated_jsonl(self):
        with TemporaryDirectory() as work:
            manifest = Path(work, "schedule.json")
            records = Path(work, "submissions.jsonl")
            manifest_raw = manifest_bytes(self.manifest)
            manifest.write_bytes(manifest_raw)
            for raw in (b'{"seed":3,"seed":4}\n', b'{"seed":NaN}\n', b'{"seed":1e900}\n', b'{"seed":2}'):
                with self.subTest(raw=raw):
                    records.write_bytes(raw)
                    with self.assertRaises(AuditError):
                        evaluate_files(
                            manifest, records,
                            expected_manifest_sha256=sha256(manifest_raw).hexdigest(),
                            expected_records_sha256=sha256(raw).hexdigest(),
                        )


if __name__ == "__main__":
    unittest.main()
