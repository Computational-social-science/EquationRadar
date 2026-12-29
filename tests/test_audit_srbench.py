"""Controls for the public SRBench count audit."""

import unittest

from scripts import audit_srbench as a


class Counts(unittest.TestCase):
    def setUp(self):
        self.design = dict(groups={"x": 1}, methods=("a", "b"), noise=(.01,), seeds=3)
        self.rows = [
            ("x", "a0", "a", .01, 1, 0, True, .999, 1),
            ("x", "a0", "a", .01, 2, 0, True, .8, 1),
            ("x", "a0", "a", .01, 3, 0, True, 1., 1),
            ("x", "a0", "b", .01, 1, 0, False, 1., 1),
            ("x", "a0", "b", .01, 2, 0, False, 1., 1),
        ]

    def test_bounds_and_pairing(self):
        cells = a.index(self.rows, **self.design)
        s = a.summaries(cells, **self.design)
        self.assertEqual((s[1]["hits"], s[1]["shared_hits"]), (1, 0))
        self.assertEqual((s[2]["lower"], s[2]["upper"]), (0, 1/3))
        self.assertEqual((s[3]["present"], s[3]["shared_n"]), (2, 2))
        probe = a.pairs(cells, "x", .01, 3, "a", "b")
        self.assertEqual(probe["symbolic"]["left_only"], 2)
        self.assertEqual(probe["fit"]["right_only"], 2)
        self.assertEqual(probe["symbolic"]["min_diff"], 2)
        self.assertEqual(probe["fit"]["max_diff"], -1)

    def test_duplicate_or_wrong(self):
        for row in [self.rows[1], ("x", "b0", "b", .01, 3, 0, 1, 1., 1),
                    ("x", "a0", "b", .02, 3, 0, True, .2, 1)]:
            with self.assertRaises(ValueError):
                a.index([*self.rows, row], **self.design)

    def test_missing_cohort(self):
        s = a.summaries(a.index(self.rows[:3], **self.design), **self.design)
        self.assertEqual((s[2]["observed"], s[2]["lower"], s[2]["upper"]), (None, 0, 1))
        self.assertEqual(s[0]["shared_n"], 0)
