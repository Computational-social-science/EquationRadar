"""Known alignments and support failures on the actual meeting path."""

from collections import Counter
from decimal import Decimal
import unittest

from scripts import measure_alignment as m


def fixture(text, start):
    return [(Decimal(i), "A", i, 0, int(i >= start), Decimal(0), ch)
            for i, ch in enumerate(text)]


class Measurement(unittest.TestCase):
    def test_localized_and_displaced(self):
        # ABBA or ABAB with first positions fixed. Only ABBA repeats at slot 1.
        for pos, direction in [(2, 1), (3, -1)]:
            row = m.analyze(fixture("ABBA", pos), False, Counter())
            result = m.aggregate([[row]] * 8, True)
            self.assertEqual(result["meets_rule"], direction > 0)
            self.assertAlmostEqual(result["primary"]["median"], 5000 if pos == 2 else -2500)
            self.assertEqual(result["offsets"][3], result["primary"]["median"])
            self.assertEqual(result["counts"]["isolated"], 8 if pos == 2 else 0)

    def test_no_support(self):
        for text, pos in (("AAAA", 2), ("ABBA", 0)):
            row = m.analyze(fixture(text, pos), False, Counter())
            result = m.aggregate([[row]] * 8, True)
            self.assertFalse(result["meets_rule"])
            self.assertEqual(result["unsupported_groups"], 8)

    def test_corrupt_totals(self):
        seq = ("ABBA", "AAAA", "1122")
        actual = m.core.evaluate(*seq)
        expected = m.alignment_reference.evaluate(*seq)
        actual[2]["shift_1"] += 0.1
        with self.assertRaises(RuntimeError):
            m.verify(actual, expected, expected, Counter())

    def test_timing(self):
        seq = fixture("ABBA", 2)
        ends = {("A", i): Decimal(i + 2) for i in range(4)}
        self.assertEqual(m.timing(seq, ends)["left_ends_after_right_start"], 1)
