"""Synthetic controls for the frozen SRBench common-cohort comparison."""

from copy import deepcopy
import unittest

from scripts import audit_srbench as audit
from scripts import paired_cohort as paired


LEFT, RIGHT = paired.METHODS


def opposing_rows(long_seeds=3):
    successes = {"a": {LEFT: (True, 0.999), RIGHT: (False, 0.9991)},
                 "b": {LEFT: (False, 1.0), RIGHT: (True, None)}}
    return [
        (paired.DOMAIN, equation, method, noise, seed, 0, symbolic, score, 1)
        for noise in paired.NOISE
        for equation, arms in successes.items()
        for seed in range(1, (long_seeds if equation == "a" else 1) + 1)
        for method, (symbolic, score) in arms.items()
    ]


def indexed(rows, equations=2, seeds=3):
    return audit.index(rows, groups={paired.DOMAIN: equations}, methods=paired.METHODS,
                       noise=paired.NOISE, seeds=seeds)


class PairedCohort(unittest.TestCase):
    def test_unequal_seed_weights_and_joint_counts(self):
        record = paired.from_cells(indexed(opposing_rows()))
        cohort = record["cohort"]
        self.assertEqual(cohort["seeds_by_equation"], {"a": [1, 2, 3], "b": [1]})
        self.assertEqual(cohort["seed_count_distribution"], {"1": 1, "3": 1})
        self.assertEqual((cohort["equations"], cohort["keys"], cohort["excluded_keys"]),
                         (2, 4, 1156))
        for level in record["levels"]:
            symbolic, fit = (level["contrasts"][metric] for metric in ("symbolic", "fit"))
            for score, pooled in ((symbolic, 50.0), (fit, -50.0)):
                self.assertEqual(score["equal_weight_pp"], 0.0)
                self.assertEqual(score["pooled_pp"], pooled)
                self.assertEqual(score["bootstrap_95_pp"], [-100.0, 100.0])
                self.assertEqual(score["leave_one_out_pp"], [-100.0, 100.0])
                self.assertEqual((score["wins"], score["ties"], score["losses"]), (1, 0, 1))
            self.assertEqual(level["joint"][LEFT], {
                "both": 0, "symbolic_only": 3, "fit_only": 1, "neither": 0,
                "fit_only_fraction": 1.0,
            })
            self.assertEqual(level["joint"][RIGHT], {
                "both": 0, "symbolic_only": 1, "fit_only": 3, "neither": 0,
                "fit_only_fraction": 1.0,
            })
        self.assertFalse(record["reversal_preserved"])
        paired.verify(paired.encode(record))

    def test_repeated_seeds_have_no_effect_on_equation_weight(self):
        record = paired.from_cells(indexed(opposing_rows(6), seeds=6))
        symbolic = record["levels"][0]["contrasts"]["symbolic"]
        self.assertEqual(symbolic["equal_weight_pp"], 0.0)
        self.assertAlmostEqual(symbolic["pooled_pp"], 500 / 7)

    def test_one_missing_arm_excludes_seed_at_every_level(self):
        cells = indexed(opposing_rows())
        del cells[paired.DOMAIN, paired.NOISE[-1], RIGHT]["a", 3]
        record = paired.from_cells(cells)
        self.assertEqual(record["cohort"]["seeds_by_equation"], {"a": [1, 2], "b": [1]})
        for level in record["levels"]:
            self.assertEqual(level["counts_by_equation"]["a"][LEFT]["symbolic_only"], 2)
            self.assertEqual(level["counts_by_equation"]["a"][RIGHT]["fit_only"], 2)
            for method in paired.METHODS:
                joint = level["joint"][method]
                self.assertEqual(sum(joint[name] for name in paired.OUTCOME_NAMES), 3)

        noise_specific = deepcopy(record)
        extra_key_counts = noise_specific["levels"][0]["counts_by_equation"]["a"]
        extra_key_counts[LEFT]["symbolic_only"] += 1
        extra_key_counts[RIGHT]["fit_only"] += 1
        with self.assertRaisesRegex(ValueError, "wrong_common_seed_count"):
            paired.verify(paired.encode(noise_specific))

    def test_offline_rejects_pooled_substitution_and_incompatible_records(self):
        record = paired.from_cells(indexed(opposing_rows()))
        wrong = deepcopy(record)
        contrast = wrong["levels"][0]["contrasts"]["symbolic"]
        contrast["equal_weight_pp"] = contrast["pooled_pp"]
        with self.assertRaisesRegex(ValueError, "fixed_cohort_summary_drift"):
            paired.verify(paired.encode(wrong))

        wrong = deepcopy(record)
        counts = wrong["levels"][0]["counts_by_equation"]["a"][LEFT]
        counts["symbolic_only"] -= 1
        counts["neither"] += 1
        with self.assertRaisesRegex(ValueError, "fixed_cohort_summary_drift"):
            paired.verify(paired.encode(wrong))

        wrong = deepcopy(record)
        wrong["cohort"]["seeds_by_equation"]["a"][1] = 1
        with self.assertRaisesRegex(ValueError, "invalid_common_seeds"):
            paired.verify(paired.encode(wrong))

    def test_duplicate_and_empty_intersection(self):
        rows = opposing_rows()
        with self.assertRaisesRegex(ValueError, "duplicate_trial"):
            indexed([*rows, rows[0]])
        cells = indexed(rows)
        del cells[paired.DOMAIN, paired.NOISE[-1], RIGHT]
        with self.assertRaisesRegex(ValueError, "empty_common_cohort"):
            paired.from_cells(cells)

    def test_identical_outcomes_no_high_fits_and_degenerate_null(self):
        invalid = {1: float("inf"), 2: float("nan"), 3: float("-inf")}
        rows = [(*row[:6], True, invalid[row[4]], row[-1]) for row in opposing_rows()]
        record = paired.from_cells(indexed(rows))
        for level in record["levels"]:
            for joint in level["joint"].values():
                self.assertIsNone(joint["fit_only_fraction"])
                self.assertEqual(joint["symbolic_only"], 4)
            for contrast in level["contrasts"].values():
                self.assertEqual(contrast["bootstrap_95_pp"], [0.0, 0.0])
                self.assertEqual(contrast["leave_one_out_pp"], [0.0, 0.0])
                self.assertEqual((contrast["wins"], contrast["ties"], contrast["losses"]),
                                 (0, 2, 0))

    def test_nonzero_degenerate_intervals_and_reversal(self):
        rows = [(*row[:6], row[2] == LEFT, float(row[2] == RIGHT), row[-1])
                for row in opposing_rows()]
        record = paired.from_cells(indexed(reversed(rows)))
        self.assertEqual(paired.encode(record), paired.encode(paired.from_cells(indexed(rows))))
        self.assertTrue(record["reversal_preserved"])
        for level in record["levels"]:
            for metric, value in (("symbolic", 100.0), ("fit", -100.0)):
                contrast = level["contrasts"][metric]
                self.assertEqual(contrast["equal_weight_pp"], value)
                self.assertEqual(contrast["bootstrap_95_pp"], [value, value])
                self.assertEqual(contrast["leave_one_out_pp"], [value, value])

        neutral_level = [(*row[:6], False, row[7], row[-1]) if row[3] == paired.NOISE[-1]
                         else row for row in rows]
        self.assertFalse(paired.from_cells(indexed(neutral_level))["reversal_preserved"])

    def test_joint_partition_and_one_equation_diagnostics(self):
        outcomes = {1: (True, 1.0), 2: (True, 0.999), 3: (False, 1.0), 4: (False, None)}
        rows = [(*row[:6], *outcomes[row[4]], row[-1])
                for row in opposing_rows(4) if row[1] == "a"]
        record = paired.from_cells(indexed(rows, equations=1, seeds=4))
        for level in record["levels"]:
            for joint in level["joint"].values():
                self.assertEqual(joint, dict(both=1, symbolic_only=1, fit_only=1,
                                             neither=1, fit_only_fraction=0.5))
            for contrast in level["contrasts"].values():
                self.assertIsNone(contrast["bootstrap_95_pp"])
                self.assertIsNone(contrast["leave_one_out_pp"])
