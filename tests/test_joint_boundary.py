"""Known, deliberately wrong and unsupported four-way controls."""

import unittest

import numpy as np

from scripts import joint_boundary as j


def plant():
    codes = j.partition(
        [True, True, False, True, True, True, True, True, True],
        [False, True, True, False, True, False, True, False, True],
        [False, False, True, True, True, False, False, True, True],
    )
    observed = [True, True, True, False, True, False, True, False, False]
    sample = [True, False, True, True, True, False, False, True, False]
    matches = np.array([observed] + [sample] * 19)
    probability = np.full(len(observed), 0.25)
    return codes, matches, probability


class Controls(unittest.TestCase):
    def test_exhaustive_same_opportunities(self):
        codes, matches, probability = plant()
        self.assertEqual(codes.tolist(), [0, 1, -1, 2, 3, 0, 1, 2, 3])
        counts, adjusted = j.count_cells(matches, probability, codes)
        self.assertEqual([row["n"] for row in counts.values()], [2] * 4)
        self.assertEqual([row["matches"] for row in counts.values()], [1, 2, 0, 1])
        self.assertEqual([row["expected"] for row in counts.values()], [.5] * 4)
        np.testing.assert_array_equal(adjusted[0], [2500, 7500, -2500, 2500])
        r = j.Recording(counts, adjusted)
        self.assertEqual(j.aggregate_counts([r, r])["audio_only"],
                         {"n": 4, "matches": 4, "expected": 1.})

    def test_direction_and_two_sided_pairing(self):
        codes, matches, probability = plant()
        counts, adjusted = j.count_cells(matches, probability, codes)
        groups = [[j.Recording(counts, adjusted)]] * 8
        report = j.summarize(groups)
        exclusive = report["contrasts"]["audio_only"]
        self.assertEqual(exclusive["observed"], 5000)
        self.assertEqual(exclusive["positive"], 8)
        self.assertEqual(exclusive["tail"]["p"], .05)
        self.assertEqual(exclusive["loo_min"], 5000)
        self.assertEqual(report["contrasts"]["transcript_only"]["tail"]["p"], 1.)
        paired = report["contrasts"]["paired"]
        self.assertEqual(paired["group_values"], [10000.] * 8)
        self.assertEqual(paired["tail"]["p"], 1.)
        self.assertIsNone(report["contrasts"]["both"]["tail"])

    def test_insufficient_support_stays_visible(self):
        codes, matches, probability = plant()
        usable = j.Recording(*j.count_cells(matches, probability, codes))
        unavailable = j.Recording(*j.count_cells(matches, probability,
                                                  np.where(codes == 1, -1, codes)))
        groups = [[usable, unavailable]] + [[usable]] * 6 + [[unavailable]]
        paired = j.summarize_contrast(groups, "paired")
        self.assertEqual(paired["group_meetings"], [1] * 7 + [0])
        self.assertEqual(paired["n_meetings"], 7)
        self.assertFalse(paired["supported"])
        self.assertIsNone(paired["tail"])
        self.assertEqual(j.summarize_contrast(groups, "transcript_only")["n_meetings"], 9)

    def test_bad_allocations_fail(self):
        with self.assertRaises(RuntimeError):
            j.partition([True], [True, False], [False])
        with self.assertRaises(RuntimeError):
            j.count_cells([[True, False]], [0., 1.], [0, 4])
        with self.assertRaises(RuntimeError):
            j.count_cells([[True, False]], [0., np.nan], [0, 3])

    def test_unequal_components_have_equal_weight(self):
        codes, matches, probability = plant()
        counts, adjusted = j.count_cells(matches, probability, codes)
        base = j.Recording(counts, adjusted)
        negative = j.Recording(counts, adjusted[:, [0, 2, 1, 3]])
        groups = [[base]] * 5 + [[negative] * 20] * 3
        result = j.summarize_contrast(groups, "paired")
        self.assertEqual(result["observed"], 10000.)
        self.assertEqual(result["n_meetings"], 65)


if __name__ == "__main__":
    unittest.main()
