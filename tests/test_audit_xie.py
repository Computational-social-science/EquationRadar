"""Planted successes, invalid inputs and replay checks for the supplement audit."""
from decimal import Decimal
import unittest

from scripts import audit_xie as a


class Audit(unittest.TestCase):
    def test_parsers(self):
        lines = ["Dataset group: sample", "Problem: t1", "Role: pysr", "ACC: 0.9",
                 "NMSE: 1e-3", "Token usage: 0", "Problem: t2", "Role: search controller",
                 "ACC: -1", "NMSE: N/A"]
        expected = {("sample", "t1", "PySR"): (Decimal("0.9"), Decimal("0.001"), 0),
                    ("sample", "t2", "LLM-PySR"): (-1, None, None)}
        self.assertEqual(a.parse_text(["\n".join(lines)]), expected)
        rows, pages = a.parse_layout([(1, lines[:4]), (2, lines[4:])])
        self.assertEqual(rows, expected)
        self.assertEqual(pages["sample", "t1", "PySR"], [1, 1, 2, 2])
        with self.assertRaises(ValueError):
            a.parse_layout([(1, lines + ["ACC: 0.89"])])
        with self.assertRaises(ValueError):
            a.parse_text(["\n".join(lines + ["ACC: 0.89"])])

    def test_pair_by_identity(self):
        r = a.contrast({"a": 1, "b": 0, "c": .5}, {"c": .5, "b": .25, "a": .25})
        self.assertEqual((r["higher"], r["lower"], r["tied"]), (1, 1, 1))
        self.assertAlmostEqual(r["mean_difference"], 1/6)
        self.assertEqual(r["leave_one_out_mean_range"], [-.125, .375])
        with self.assertRaises(ValueError):
            a.contrast({"a": 1}, {"b": 1})

    def test_sentinel(self):
        rows = {}
        for group, n in a.GROUPS.items():
            for problem in range(n):
                name = "III.19.51" if group == "ai_feynman" and problem == 0 else str(problem)
                for role in a.LABEL.values():
                    failed = name == "III.19.51" and role == "LLM-PySR"
                    rows[group, name, role] = ((-1, None, 74) if failed else
                                               (Decimal("0.5"), Decimal("0.25"), 0))
        a.validate(rows, rows.copy())
        results = a.aggregate(rows, "ai_feynman")
        self.assertEqual(results["common_n"], 73)
        sr = results["methods"]["LLM-PySR"]
        self.assertEqual(sr["acc"]["mean"], .5)
        self.assertEqual(sr["all_attempt_acc_bounds"], [36.5/74, 37.5/74])
        self.assertEqual(sr["tokens"]["mean"], 1)
        damaged = dict(rows)
        damaged["ai_feynman", "III.19.51", "LLM-PySR"] = (0, 0, 0)
        for secondary in (rows, damaged):
            with self.assertRaises(ValueError):
                a.validate(damaged, secondary)
        damaged.popitem()
        with self.assertRaises(ValueError):
            a.validate(damaged, damaged)

    def test_repeat(self):
        if not a.CSV.exists():
            self.skipTest("PDF extraction required before offline replay")
        raw = a.CSV.read_bytes()
        self.assertEqual(a.JSON.read_bytes(), a.make_summary(raw))
        with self.assertRaises(ValueError):
            a.read_rows(raw + raw.splitlines(keepends=True)[1])
