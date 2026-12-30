"""Synthetic controls for the independent fixed-cohort SQL checker."""

from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_fixed_sql as audit


LEVELS = (0.0, 0.001, 0.01, 0.1)
ARMS = ("AIFeynman", "Operon")


def cells(both, symbolic_only, fit_only, neither):
    return {
        "both": both, "symbolic_only": symbolic_only, "fit_only": fit_only, "neither": neither,
    }


def known_summary():
    """Hand-enumerated result for the four-key fixture."""
    return {
        "source": audit.SOURCE,
        "sha256": audit.KEY,
        "domain": "Feynman",
        "methods": list(ARMS),
        "planned_equations": 116,
        "planned_seeds_per_equation": 10,
        "bootstrap": {"draws": 20_000, "confidence": 0.95, "random_seed": 20261230},
        "cohort": {
            "equations": 2,
            "keys": 4,
            "excluded_keys": 1156,
            "seed_count_distribution": {"1": 1, "3": 1},
            "seeds_by_equation": {"three": [6, 7, 8], "one": [4]},
        },
        "levels": [
            {
                "noise": noise,
                "counts_by_equation": {
                    "three": {ARMS[0]: cells(0, 3, 0, 0), ARMS[1]: cells(0, 0, 3, 0)},
                    "one": {ARMS[0]: cells(0, 0, 1, 0), ARMS[1]: cells(0, 1, 0, 0)},
                },
                "joint": {
                    ARMS[0]: {**cells(0, 3, 1, 0), "fit_only_fraction": 1.0},
                    ARMS[1]: {**cells(0, 1, 3, 0), "fit_only_fraction": 1.0},
                },
                "contrasts": {
                    metric: {
                        "equal_weight_pp": 0.0,
                        "pooled_pp": pooled,
                        "bootstrap_95_pp": [-100.0, 100.0],
                        "leave_one_out_pp": [-100.0, 100.0],
                        "wins": 1,
                        "ties": 0,
                        "losses": 1,
                    }
                    for metric, pooled in (("symbolic", 50.0), ("fit", -50.0))
                },
            }
            for noise in LEVELS
        ],
        "reversal_preserved": False,
    }


class FixedSqlTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("""
            CREATE TABLE trials(task, seed, arm, noise, domain, recorded, r2)
        """)
        self.db.execute("""
            CREATE VIEW v AS SELECT *, recorded AS sym,
                coalesce(r2 > 0.999 AND r2 < 1e999, 0) AS fit FROM trials
        """)
        for task, seeds in (("three", (6, 7, 8)), ("one", (4,))):
            for seed in seeds:
                for noise in LEVELS:
                    for index, arm in enumerate(ARMS):
                        symbolic = int((task == "three") == (index == 0))
                        self.db.execute(
                            "INSERT INTO trials VALUES (?,?,?,?,?,?,?)",
                            (task, seed, arm, noise, "Feynman", symbolic, 0.999 if symbolic else 1.0),
                        )

    def test_known_table_and_estimates(self):
        cohort = audit.verify(self.db, known_summary())
        self.assertEqual((cohort["equations"], cohort["keys"]), (2, 4))

    def test_pooled_substitution_is_rejected(self):
        doc = known_summary()
        symbolic = doc["levels"][0]["contrasts"]["symbolic"]
        symbolic["equal_weight_pp"] = symbolic["pooled_pp"]
        with self.assertRaisesRegex(ValueError, "equal_weight_pp"):
            audit.verify(self.db, doc)

    def test_zero_difference_cannot_be_reported_with_a_positive_sign(self):
        doc = known_summary()
        doc["levels"][0]["contrasts"]["symbolic"]["equal_weight_pp"] = 1e-10
        with self.assertRaisesRegex(ValueError, "equal_weight_pp: sign differs"):
            audit.verify(self.db, doc)

    def test_out_of_scope_noise_and_arm_cannot_replace_a_missing_row(self):
        self.db.execute("UPDATE trials SET noise = .2 WHERE task = 'three' AND seed = 8"
                        " AND noise = .1 AND arm = 'Operon'")
        self.db.execute("""
            INSERT INTO trials VALUES ('three', 8, 'other', .1, 'Feynman', 0, 1.0),
                                      ('three', 8, 'Operon', .1, 'Other', 0, 1.0)
        """)
        seeds, counts = audit.sql_counts(self.db)
        self.assertEqual(seeds, {"one": [4], "three": [6, 7]})
        for level in LEVELS:
            self.assertEqual(counts[level]["three"][ARMS[0]], cells(0, 2, 0, 0))
            self.assertEqual(counts[level]["three"][ARMS[1]], cells(0, 0, 2, 0))

        doc = audit.summarize(seeds, counts)
        altered = deepcopy(doc)
        altered["cohort"]["seeds_by_equation"]["three"] = [6, 8]
        with self.assertRaisesRegex(ValueError, "seeds_by_equation"):
            audit.verify(self.db, altered)
        doc["levels"][0]["counts_by_equation"]["three"][ARMS[0]]["symbolic_only"] += 1
        with self.assertRaisesRegex(ValueError, "symbolic_only"):
            audit.verify(self.db, doc)

    def test_identical_outcomes_no_high_fits_and_one_equation(self):
        self.db.execute("DELETE FROM trials WHERE task = 'one'")
        self.db.execute("""
            UPDATE trials SET recorded = 0,
                r2 = CASE seed WHEN 6 THEN NULL WHEN 7 THEN ? ELSE 0.999 END
        """, (float("inf"),))
        doc = audit.summarize(*audit.sql_counts(self.db))
        for level in doc["levels"]:
            for method in ARMS:
                self.assertEqual(level["joint"][method], {
                    **cells(0, 0, 0, 3), "fit_only_fraction": None,
                })
            for metric in ("symbolic", "fit"):
                result = level["contrasts"][metric]
                self.assertEqual(result["equal_weight_pp"], 0.0)
                self.assertEqual(result["pooled_pp"], 0.0)
                self.assertIsNone(result["bootstrap_95_pp"])
                self.assertIsNone(result["leave_one_out_pp"])
                self.assertEqual((result["wins"], result["ties"], result["losses"]), (0, 1, 0))

    def test_duplicate_and_empty_intersection_are_rejected(self):
        self.db.execute("INSERT INTO trials SELECT * FROM trials LIMIT 1")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.sql_counts(self.db)
        self.db.execute("DELETE FROM trials WHERE arm = 'AIFeynman' AND noise = 0")
        with self.assertRaisesRegex(ValueError, "empty fixed cohort"):
            audit.sql_counts(self.db)

    def test_percentile_interpolation_and_constant_contrasts(self):
        self.assertEqual(audit.percentile([-3.0, -1.0, 2.0, 8.0], 0.25), -1.5)
        series = [[Fraction(0), Fraction(0)], [Fraction(1, 4), Fraction(1, 4)]]
        self.assertEqual(audit.bootstrap(series), [[0.0, 0.0], [25.0, 25.0]])
        self.assertTrue(audit.summarize(*self.positive_reversal())["reversal_preserved"])

    def positive_reversal(self):
        self.db.execute("DELETE FROM trials WHERE task = 'one'")
        return audit.sql_counts(self.db)


if __name__ == "__main__":
    unittest.main()
