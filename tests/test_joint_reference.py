import unittest

import numpy as np

from scripts import joint_reference as r


class ReferenceTests(unittest.TestCase):
    def test_quiet_and_ties(self):
        sound = [0]*20+[2]+[0]*15+[1]*3+[0]*15+[3]*2
        self.assertEqual(r.events(np.array(sound)), [36])
        starts = np.array([10000, 30000, 30000])
        self.assertEqual(r.assigned(starts, [2, 3, 14]), {0, 1})

    def test_swapped_markers(self):
        seq = [(0, sp, 0, 0, seg, 0, word) for sp, seg, word in
               [("A", 1, "a"), ("A", 1, "a"), ("A", 2, "b"), ("B", 2, "b")]]
        src = r.rows(seq, [0, 0, 0], {1, 3})
        self.assertEqual(src["audio_only"], [1, 1, 0])
        self.assertEqual(src["transcript_only"], [1, 0, 0])
        other = r.rows(seq, [0, 0, 0], {2})
        bad = {k: dict(zip(("n", "matches", "expected"), v)) for k, v in other.items()}
        with self.assertRaises(ValueError):
            r.check_counts([src], bad)
