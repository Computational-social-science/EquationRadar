import unittest

import numpy as np

from scripts import channel_reference as ref


class AudioReference(unittest.TestCase):
    def test_inverted_copy_and_no_copy(self):
        rng = np.random.default_rng(82349)
        x = rng.integers(-12000, 12000, 1800, dtype=np.int16)
        y = np.roll(-x, 32)
        self.assertAlmostEqual(ref.similarity([x, y], 0, 160), 1.0, places=12)
        self.assertLess(ref.similarity([x, np.roll(y, 1)], 0, 160), .60)
        self.assertIsNone(ref.similarity([x, x*0], 0, 160))

    def test_observation_slot(self):
        x = np.zeros(160*22, dtype=np.int16)
        x[:160] = 5
        x[-480:] = 10
        raw, screened, counts, score = ref.masks([x, -x], np.array([0, 190000]))
        self.assertEqual(raw, [{1}, {1}])
        self.assertEqual(screened, [set(), set()])
        self.assertEqual(counts["shared"], 2)
        self.assertAlmostEqual(score, 1)
