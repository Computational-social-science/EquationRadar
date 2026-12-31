import unittest

from scripts.peak_score import baseline, score, verdict, METHODS


class Brier(unittest.TestCase):
    def test_distinct_weights(self):
        rows = [[0, 1, .1, 8, 2], [1, 1, .2, 2, 2]]
        self.assertEqual(baseline(rows, rows, "pooled"), [.4, .4])
        self.assertEqual(baseline(rows, rows, "centre"), [.25, 1.])
        self.assertAlmostEqual(score(rows, [.25, 1.])["mse"], .15)
        self.assertEqual(score(rows, [-.1, 1.1])["invalid"], 2)
        with self.assertRaises(ValueError):
            score(rows, [0.])
        with self.assertRaises(RuntimeError):
            score(rows, [0., float("nan")])

    def test_advance(self):
        def row(name, seed, value):
            return {"method": name, "seed": seed, "valid": True,
                    "held_A": {"mse": value}, "held_B": {"mse": value}}
        records = [row("pooled", None, .2)] + [row(m, s, .1) for m in METHODS for s in range(301211, 301214)]
        self.assertTrue(verdict(records)["methods"]["pysr"]["advance"])
        records[1]["valid"] = False
        self.assertFalse(verdict(records)["methods"]["pysr"]["advance"])
        records[0]["held_A"]["mse"] = .1
        self.assertFalse(verdict(records)["methods"]["operon"]["advance"])
