"""Regressions for frozen phase-one synthetic evidence."""

import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import check_phase1 as checks


class PhaseOneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = checks.build_report()

    def test_frozen_declarations_are_all_reported(self):
        self.assertEqual(self.result["theory_totals"], {"network": 10, "corners": 5, "scalar": 9})
        self.assertEqual(self.result["frozen_declaration_matches"], 22)
        self.assertEqual(
            self.result["frozen_discrepancies"],
            {
                "cancellation_hole_at_one": ("domain_hole", "unresolved_proof"),
                "unsupported_transcendental": ("unresolved_proof", "invalid_reference"),
            },
        )
        repairs = {row["id"]: row for row in self.result["corrected_and_additional_controls"]}
        self.assertEqual(repairs["cancellation_roles_reversed"]["observed"], "domain_hole")
        self.assertEqual(repairs["transcendental_native_reference"]["observed"], "unresolved_proof")

    def test_unexplained_discrepancy_fails(self):
        reference = json.loads(checks.REFERENCE.read_bytes())
        reference["network"][0]["alternative"] = "7"
        with patch.object(checks, "reference_checks", return_value=checks.reference_checks(reference)):
            report = checks.build_report()
        self.assertEqual(report["status"], "failed")
        self.assertIn("degree_2_to_2_shift_3", report["frozen_discrepancies"])

    def test_missing_documented_discrepancy_fails(self):
        reference = json.loads(checks.REFERENCE.read_bytes())
        reference["scalar"][2]["reference"], reference["scalar"][2]["candidate"] = (
            reference["scalar"][2]["candidate"], reference["scalar"][2]["reference"],
        )
        with patch.object(checks, "reference_checks", return_value=checks.reference_checks(reference)):
            report = checks.build_report()
        self.assertEqual(report["status"], "failed")
        self.assertNotIn("cancellation_hole_at_one", report["frozen_discrepancies"])

    def test_reference_byte_change_fails_before_evaluation(self):
        self.assertEqual(sha256(checks.REFERENCE.read_bytes()).hexdigest(), checks.REFERENCE_SHA256)
        with TemporaryDirectory() as work:
            changed = Path(work, "reference.json")
            changed.write_bytes(checks.REFERENCE.read_bytes() + b" ")
            with patch.object(checks, "REFERENCE", changed):
                with self.assertRaisesRegex(ValueError, "Frozen independent reference SHA-256 mismatch"):
                    checks.build_report()

    def test_replay_and_negative_controls(self):
        self.assertEqual(self.result["status"], "completed_with_documented_discrepancies")
        self.assertEqual(self.result["unexplained_control_failures"], [])
        replay = {row["id"]: row["observed"] for row in self.result["synthetic_file_replay"]["checks"]}
        self.assertEqual(replay["attempt_count"], 32)
        self.assertTrue(replay["byte_identical_score_replay"])
        self.assertEqual(sum(row["scored"] for case_id, row in replay.items() if case_id.startswith("noise_")), 32)
        self.assertEqual(len(self.result["leak_surface_whitelist"]["views"]), 8)
        self.assertEqual(len(self.result["leak_surface_whitelist"]["rejected_injections"]), 5)

    def test_saved_result_reproduces(self):
        self.assertEqual(checks.RESULT.read_bytes(), checks.report_bytes(self.result))


if __name__ == "__main__":
    unittest.main()
