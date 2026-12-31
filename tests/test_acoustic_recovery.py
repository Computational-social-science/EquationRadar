"""Checks for the narrow generalized symmetry branch correction."""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

import numpy as np

from scripts import acoustic_recovery as repair


class Recovery(unittest.TestCase):
    def test_absent_branch(self):
        with TemporaryDirectory() as folder:
            stats = Counter()
            self.assertEqual(repair.candidates(Path(folder), np.loadtxt, stats), ())
            self.assertEqual(stats["absent_generalized_symmetry_frontiers"], 1)

    def test_present_candidate(self):
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            (directory / repair.BRANCH).write_text("0 x0\n1 x1\n", encoding="utf-8")
            stats = Counter()
            out = repair.candidates(directory, np.loadtxt, stats)
            self.assertEqual(out.tolist(), [["0", "x0"], ["1", "x1"]])
            self.assertEqual(stats["absent_generalized_symmetry_frontiers"], 0)

    def test_other_failure_propagates(self):
        with TemporaryDirectory() as folder:
            error = FileNotFoundError("another path was not found")
            stats = Counter()
            with self.assertRaises(FileNotFoundError):
                repair.candidates(Path(folder), Mock(side_effect=error), stats)
            self.assertEqual(stats["absent_generalized_symmetry_frontiers"], 0)
