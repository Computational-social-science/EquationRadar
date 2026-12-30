"""Check the publication inputs and the adjacent-pair boundary summary."""

from copy import deepcopy
import csv
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.word_finding import _boundary_sets, _point_limits, boundary_csv, word_material


ROOT = Path(__file__).resolve().parents[1]
PHASE = Path("data/phase1")
SOURCES = (
    "boundary_bounds.json",
    "boundary_bounds_design.json",
    "boundary_design.json",
    "speech.json",
    "speech_design.json",
)


class BoundaryPublicationTests(unittest.TestCase):
    def _copy_inputs(self, root):
        phase = root / PHASE
        phase.mkdir(parents=True)
        for name in SOURCES:
            (phase / name).write_bytes((ROOT / PHASE / name).read_bytes())
        return phase

    def test_rejects_changed_bytes_at_every_link(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            phase = self._copy_inputs(root)
            for name in SOURCES:
                path = phase / name
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                for publish in (word_material, boundary_csv):
                    with self.subTest(name=name, publish=publish.__name__):
                        with self.assertRaisesRegex(ValueError, f"digest mismatch for {name}"):
                            publish(root)
                path.write_bytes(original)

    def test_rejects_missing_reviewed_aggregate(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            phase = self._copy_inputs(root)
            (phase / "boundary_bounds.json").unlink()
            with self.assertRaises(FileNotFoundError):
                word_material(root)

    def test_refuses_a_strict_result_even_with_unchanged_bounds(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            phase = self._copy_inputs(root)
            (phase / "boundaries.json").write_text("{}", encoding="utf-8")
            for publish in (word_material, boundary_csv):
                with self.subTest(publish=publish.__name__):
                    with self.assertRaisesRegex(ValueError, "stopped strict"):
                        publish(root)

    def test_boundary_invariants(self):
        phase = ROOT / PHASE
        data = json.loads((phase / "boundary_bounds.json").read_bytes())
        design = json.loads((phase / "boundary_bounds_design.json").read_bytes())
        groups = json.loads((phase / "speech.json").read_bytes())["sets"]
        mutations = (
            ("first", "audit", {}),
            ("first", "recording_count", 45),
            ("first", "informative", False),
            ("first", "status", "exact"),
            ("first", "atoms", {}),
            ("first", "within_decision", "unresolved"),
            ("first", "within_residual_bounds", [-1, -2]),
            ("first", "within_residual_bounds", [float("-inf"), -2]),
            ("first", "within_residual_bounds", [-3, -3]),
            ("first", "leave_one_out_per_10000", None),
            ("first", "leave_one_out_per_10000", {"tier": {"within": [-1, 1]}}),
            ("reserved", "atoms", None),
            ("reserved", "within_residual_bounds", [-184, -184]),
        )
        for name, field, value in mutations:
            with self.subTest(name=name, field=field, value=value):
                record = deepcopy(data)
                record["sets"][name][field] = value
                with self.assertRaises(ValueError):
                    _boundary_sets(record, design, groups)
        for invalid in ([1, 0], [0, float("nan")], [None, None]):
            with self.subTest(omission=invalid):
                record = deepcopy(data)
                record["sets"]["first"]["leave_one_out_per_10000"]["segment"]["across"] = invalid
                with self.assertRaisesRegex(ValueError, "recording-omission"):
                    _boundary_sets(record, design, groups)
        record = deepcopy(data)
        record["checks"]["cell_comparisons"] = 239
        with self.assertRaisesRegex(ValueError, "coverage"):
            _boundary_sets(record, design, groups)

    def test_summary_has_coupled_endpoints_and_fixed_pair_totals(self):
        summary = boundary_csv(ROOT)
        self.assertNotIn("\r", summary)
        self.assertTrue(summary.endswith("\n"))
        reader = csv.DictReader(StringIO(summary))
        self.assertEqual(reader.fieldnames, [
            "recording_set", "recording_count", "boundary_rule", "status", "eligible_adjacent_pairs",
            "total_observed_minus_expected_per_10000",
            "within_lower_per_10000", "within_upper_per_10000",
            "across_lower_per_10000", "across_upper_per_10000",
            "omission_within_lower_per_10000", "omission_within_upper_per_10000",
            "omission_across_lower_per_10000", "omission_across_upper_per_10000",
            "m2_total_per_10000", "m2_nominal_97_5_lower", "m2_nominal_97_5_upper",
            "paired_m2_minus_m1", "paired_nominal_97_5_lower", "paired_nominal_97_5_upper",
            "m2_within_lower", "m2_within_upper", "m2_across_lower", "m2_across_upper",
            "m2_omit_within_lower", "m2_omit_within_upper", "m2_omit_across_lower", "m2_omit_across_upper",
            "recordings_with_known_boundaries", "within_increase_recordings", "within_decrease_recordings",
            "across_increase_recordings", "across_decrease_recordings",
            "m2_sufficient_variation", "m2_joint_decision_in_set",
        ])
        rows = list(reader)
        self.assertEqual(len(rows), 4)
        scenarios = [
            ("46", "Main tiers", "exact", "189241", -4.01, -4.01, 28.97, 28.97),
            ("46", "Timed segments", "bounded", "189241", -18.55, -17.13, 42.09, 43.51),
            ("14", "Main tiers", "exact", "58189", -18.62, -18.62, 18.21, 18.21),
            ("14", "Timed segments", "exact", "58189", -31.46, -31.46, 31.05, 31.05),
        ]
        for row, scenario in zip(rows, scenarios, strict=True):
            with self.subTest(scenario=scenario):
                self._check_row(row, scenario)

    def _check_row(self, row, scenario):
        count, rule, status, pairs, *rounded = scenario
        self.assertEqual(
            (row["recording_count"], row["boundary_rule"], row["status"],
             row["eligible_adjacent_pairs"]),
            (count, rule, status, pairs),
        )
        total = float(row["total_observed_minus_expected_per_10000"])
        self.assertAlmostEqual(total, 24.9610245971 if count == "46" else -0.4027890230)
        within_low, within_high, across_low, across_high = limits = [
            float(row[f"{side}_{end}_per_10000"])
            for side in ("within", "across") for end in ("lower", "upper")
        ]
        self.assertEqual([round(value, 2) for value in limits], rounded)
        self.assertAlmostEqual(within_low + across_high, total)
        self.assertAlmostEqual(within_high + across_low, total)
        omission = [
            float(row[f"omission_{side}_{end}_per_10000"])
            for side in ("within", "across") for end in ("lower", "upper")
        ]
        self.assertLess(omission[0], omission[1])
        self.assertLess(omission[1], 0)
        self.assertGreater(omission[2], 0)
        self.assertLess(omission[2], omission[3])

    def test_speaker_columns_include_every_boundary_and_paired_change(self):
        groups = json.loads((ROOT / PHASE / "speaker.json").read_bytes())["sets"]
        for row in csv.DictReader(StringIO(boundary_csv(ROOT))):
            key = "first" if row["recording_set"] == "Parts 1–3" else "reserved"
            rule = "tier" if row["boundary_rule"] == "Main tiers" else "segment"
            group = groups[key]
            one = group["lags"]["1"]
            n = int(row["eligible_adjacent_pairs"])
            total = 10_000 * (one["observed_count"] - one["m2_expected_count"]) / n
            self.assertAlmostEqual(float(row["m2_total_per_10000"]), total)
            paired = total - float(row["total_observed_minus_expected_per_10000"])
            self.assertAlmostEqual(float(row["paired_m2_minus_m1"]), paired)
            self.assertLess(float(row["paired_nominal_97_5_upper"]), 0)
            for side in ("within", "across"):
                label = "within_unit" if side == "within" else side
                for i, endpoint in enumerate(("lower", "upper")):
                    self.assertEqual(float(row[f"m2_{side}_{endpoint}"]),
                                     group["contributions_per_10000"][rule][label][i])
                    self.assertEqual(float(row[f"m2_omit_{side}_{endpoint}"]),
                                     group["boundaries"]["leave_one_out_per_10000"][rule][side][i])
                for action in ("increase", "decrease"):
                    self.assertEqual(row[f"{side}_{action}_recordings"], row["recordings_with_known_boundaries"])
            self.assertAlmostEqual(float(row["m2_within_lower"]) + float(row["m2_across_upper"]), total)
            self.assertAlmostEqual(float(row["m2_within_upper"]) + float(row["m2_across_lower"]), total)
            expected = 45 if key == "first" and rule == "segment" else group["recording_count"]
            self.assertEqual(int(row["recordings_with_known_boundaries"]), expected)
            self.assertEqual(row["m2_sufficient_variation"], "True")
            self.assertEqual(row["m2_joint_decision_in_set"], "both_signs_preserved")

    def test_missing_partition_differs_from_an_observed_zero_gap(self):
        empty_cell = {"opportunities": 0, "observed_count": 0, "m1_expected_count": 0}
        self.assertEqual(_point_limits(empty_cell, 10), (None, None))
        self.assertEqual(_point_limits({**empty_cell, "opportunities": 2}, 10), (0.0, 0.0))
