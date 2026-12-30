"""Small controls with specified counts exercise the frozen decision and accounting."""

from copy import deepcopy
import unittest

from scripts.boundary_tables import ATOMS, combine, contribution, summarize, views, within_decision


def cell(n, y, p):
    return {"opportunities": n, "observed_count": y, "m1_expected_count": p}


def rows():
    return [
        dict(zip(ATOMS, items, strict=True)) for items in (
            [cell(6, 1, 2), cell(2, 1, .5), cell(3, 1, .25), cell(2, 0, .25)],
            [cell(4, 2, 1), cell(2, 0, 1.5), cell(2, 1, .5), cell(2, 1, 1)],
        )
    ]


def original():
    return {
        "recording_count": 2,
        "lags": {"1": cell(23, 7, 7)},
        "lag_one_partitions": {
            "within_unit": cell(14, 4, 5),
            "across_units_same_speaker": cell(5, 2, .75),
            "across_speakers": cell(4, 1, 1.25),
        },
    }


class BoundaryAccountingTests(unittest.TestCase):
    def test_three_decisions(self):
        a, b = rows()
        self.assertEqual(within_decision(a), "deficit_preserved")
        self.assertEqual(within_decision(b), "sign_reversal")
        self.assertEqual(summarize([a, b], original())["within_decision"], "unresolved")
        a["moved"] = cell(0, 0, 0)
        self.assertEqual(within_decision(a), "unresolved")
        self.assertIsNone(contribution(a["moved"], 11))

    def test_one_omission_at_a_time_uses_remaining_denominator(self):
        report = summarize(rows(), original())
        span = report["leave_one_out_per_10000"]
        self.assertEqual(span["segment"]["within"], [-10000 / 13, 1000])
        self.assertEqual(span["tier"]["across"], [5000 / 13, 500])
        self.assertEqual(report["atoms"]["moved"], cell(4, 1, 2))

    def test_moving_one_cell_changes_only_two_parts(self):
        a = rows()[0]
        before, after = views(a).values()
        self.assertEqual(before["within_unit"], cell(8, 2, 2.5))
        self.assertEqual(after["within_unit"], cell(6, 1, 2))
        self.assertEqual(after["across_units_same_speaker"], cell(5, 2, .75))
        self.assertEqual(after["across_speakers"], before["across_speakers"])
        self.assertEqual(combine(after.values()), combine(before.values()))

    def test_reject_corruption_even_when_total_matches(self):
        base = original()
        changed = deepcopy(base)
        changed["lag_one_partitions"]["within_unit"]["observed_count"] -= 1
        changed["lag_one_partitions"]["across_units_same_speaker"]["observed_count"] += 1
        with self.assertRaises(ValueError):
            summarize(rows(), changed)
        with self.assertRaises(ValueError):
            summarize(rows()[:1], base)

    def test_reject_nonfinite_and_impossible_cells(self):
        for value in (cell(0, 1, 0), cell(1, 0, float("nan")), cell(1, 0, 1.1)):
            with self.assertRaises(ValueError):
                views(dict(rows()[0], inside=value))
