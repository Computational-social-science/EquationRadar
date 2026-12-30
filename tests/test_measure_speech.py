"""Independent guards for archived word-count and order measurements."""

from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from scripts import measure_speech as m


class SpeechGuards(TestCase):
    def test_reversed_hand_cases(self):
        self.assertEqual(m.reverse_check("aaabbb", exact=True), 4)
        self.assertEqual(m.reverse_check("aababb", exact=True), Fraction(7, 3))
        self.assertEqual(m.reverse_check("aabbba", exact=True), Fraction(7, 3))
        self.assertEqual(m.reverse_check("abc", exact=True), 0)
        self.assertEqual(m.reverse_check("aaaa", exact=True), 3)

    def test_seal_rejects_changed_input(self):
        with TemporaryDirectory() as d, mock.patch.object(m, "SEAL", Path(d) / "seal.json"):
            seal = m.design()
            seal["reserved"]["seed"] = 0
            m.write_new(m.SEAL, seal)
            with self.assertRaisesRegex(RuntimeError, "sealed design"):
                m.check_design()
            with self.assertRaises(FileExistsError):
                m.write_new(m.SEAL, m.design())

    def test_limits(self):
        self.assertGreater(m.peak_bytes(), 0)
        with mock.patch.object(m, "peak_bytes", return_value=m.LIMIT_BYTES):
            with self.assertRaisesRegex(RuntimeError, "working-set"):
                m.check_budget(m.time.monotonic())
        with self.assertRaisesRegex(RuntimeError, "time budget"):
            m.check_budget(m.time.monotonic() - m.LIMIT_SECONDS - 1)
