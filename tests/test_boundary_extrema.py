"""Synthetic verification of boundary extrema and failure cases."""

from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
import unittest

from bench_harness.sbc_words import SBCRecording, _parse_recording
from scripts.verify_boundary_extrema import _Vector, reference_vector, verify_extrema


class BoundaryExtremaTests(unittest.TestCase):
    def test_reference_vectors(self):
        raw = (b"@UTF8\n@Begin\n*A:\ta a \x150_1\x15 b \x151_2\x15\n"
               b"*A:\tb \x152_3\x15\n*B:\ta \x153_4\x15\n@End")
        valid = _parse_recording("synthetic", raw)
        self.assertEqual(
            reference_vector(valid, raw, affected=False),
            _Vector(4, Decimal("0.5"), Decimal(0), Decimal(0), Decimal(0), 1, 1),
        )

        affected = SBCRecording("synthetic", tuple("abaabba"), (0, 0, 0, 0, 0, 1, 1),
                                (1, 1, 1, 1, 2, 4, 4), {})
        vector = reference_vector(affected, b"unusable timing data", affected=True)
        self.assertEqual((vector.pairs, vector.inside, vector.moved), (6, 0, 0))
        for got, expected in zip(
            (vector.total, vector.tier, vector.lower, vector.upper),
            ("0", "-0.2", "-0.8", "0.6"),
        ):
            self.assertLess(abs(got - Decimal(expected)), Decimal("1e-47"))

    def setUp(self):
        self.vectors = [
            _Vector(6, Decimal(1), Decimal(2), Decimal(-1), Decimal(-1), 2, 1),
            _Vector(4, Decimal(-1), Decimal(-1), Decimal(2), Decimal(2), 1, 1),
            _Vector(10, Decimal(3), Decimal(1), Decimal(-2), Decimal(4), 0, 0),
        ]
        self.summary = {
            "within_residual_bounds": [-1, 5],
            "leave_one_out_per_10000": {
                # Only removal of the affected recording attains tier-across -1000.
                "tier": {"within": [0, 1875], "across": [-1000, 20000 / 14]},
                "segment": {"within": [-1875, 60000 / 14], "across": [-40000 / 14, 4375]},
            },
        }

    def test_extrema_including_removal_of_the_only_affected_recording(self):
        bound_error, omission_error = verify_extrema(self.vectors, self.summary)
        self.assertEqual(bound_error, 0)
        self.assertLess(omission_error, 1e-11)

    def test_any_coverage_failure_requires_unavailable_omission_extrema(self):
        unavailable = {"within_residual_bounds": [-1, 5], "leave_one_out_per_10000": None}
        for field in ("inside", "moved"):
            vectors = [self.vectors[0], replace(self.vectors[1], **{field: 0}), self.vectors[2]]
            with self.subTest(field=field):
                self.assertEqual(verify_extrema(vectors, unavailable), (0.0, 0.0))
                with self.assertRaisesRegex(ValueError, "must be unavailable"):
                    verify_extrema(vectors, self.summary)

        single = {"within_residual_bounds": [-1, -1], "leave_one_out_per_10000": None}
        self.assertEqual(verify_extrema(self.vectors[:1], single), (0.0, 0.0))
        with self.assertRaisesRegex(ValueError, "are required"):
            verify_extrema(self.vectors, unavailable)

    def test_rejects_corruption_at_threshold_and_nonfinite(self):
        bad = deepcopy(self.summary)
        bad["within_residual_bounds"][0] = Decimal("-1.00000001")
        with self.assertRaisesRegex(ValueError, "disagrees"):
            verify_extrema(self.vectors, bad)

        bad = deepcopy(self.summary)
        bad["leave_one_out_per_10000"]["tier"]["across"][0] = -999
        with self.assertRaisesRegex(ValueError, r"tier\.across"):
            verify_extrema(self.vectors, bad)

        for nonfinite in (float("nan"), float("inf"), float("-inf")):
            bad["leave_one_out_per_10000"]["tier"]["across"][0] = nonfinite
            with self.assertRaisesRegex(ValueError, "Nonfinite"):
                verify_extrema(self.vectors, bad)

        vectors = [replace(self.vectors[0], tier=Decimal("NaN")), *self.vectors[1:]]
        with self.assertRaisesRegex(ValueError, "Nonfinite boundary reference"):
            verify_extrema(vectors, self.summary)


if __name__ == "__main__":
    unittest.main()
