import unittest

import numpy as np

from scripts.peak_cells import durations, entries, windows


class Windows(unittest.TestCase):
    def test_leakage(self):
        labels = {4: 16}
        a = list(entries("AAAABBBB", "XXXXXXXX", labels))
        b = list(entries("AAAAAAAA", "XXXXXXXX", labels))
        self.assertEqual([x for x, _ in a], [x for x, _ in b])
        self.assertEqual(a[3], ((0, .175, .0005), 0))
        self.assertEqual(b[3][1], 1)
        self.assertEqual(len(a), 7)

    def test_runs(self):
        self.assertEqual(list(windows("AAABBBBB", {4: 17})), [])
        self.assertEqual(list(windows("A"*20, {4: 15, 5: 18})), [])
        self.assertEqual(list(windows("A"*20, {4: 15, 11: 18})), [4])
        self.assertEqual(list(windows("A"*20, {4: 15, 12: 18})), [4, 12])

    def test_timing(self):
        energy = np.array([10]*10 + [0]*20 + [5]*20)
        self.assertEqual(durations([0, 300000, 500000], energy), {1: 20})
        self.assertEqual(durations([0, 500000], energy), {})

    def test_previous_words(self):
        rows = list(entries("BCDABCDEA", "X"*9, {5: 30}))
        self.assertEqual(rows[0][0], (-3, .45, .0005))
        self.assertEqual(rows[3][0], (0, .45, .03))
