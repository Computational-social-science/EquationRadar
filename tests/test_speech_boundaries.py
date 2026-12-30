"""Synthetic controls for the timestamp refinement of adjacent CHAT pairs."""

from dataclasses import replace
import unittest
from unittest.mock import patch

from bench_harness.sbc_words import _parse_recording
from bench_harness.speech_boundaries import partition


def _chat(body: str) -> bytes:
    return ("@UTF8\r\n@Begin\r\n" + body + "\r\n@End\r\n").encode("utf-8-sig")


def _counts(opportunities: int, observed: int, expected: float) -> dict:
    return {
        "opportunities": opportunities,
        "observed_count": observed,
        "m1_expected_count": expected,
    }


class SpeechBoundaryTests(unittest.TestCase):
    def test_planted_split_and_no_split_twin(self):
        rest = (
            "%com:\tignored words \x15bad mark\x15\r\n"
            "\tignored continuation\r\n"
            "*B:\tX &-um .\r\n"
            "*A:\ta b \x151_2\x15\r\n"
            "*B:\tb a \x151_2\x15"
        )
        split = _chat(
            "*A:\ta a\x1510_20\x15a \x1510_20\x15 [= skipped] \x150_0\x15\r\n"
            "\tb a \x159_13\x15\r\n" + rest
        )
        twin = _chat("*A:\ta a a\r\n\tb a \x159_13\x15\r\n" + rest)
        recording = _parse_recording("synthetic", split)
        twin_recording = _parse_recording("synthetic", twin)
        self.assertEqual(recording.words, tuple("aaabaabba"))
        self.assertEqual(twin_recording.words, recording.words)
        self.assertEqual(twin_recording.units, recording.units)
        self.assertEqual(twin_recording.speakers, recording.speakers)

        # The prefix aaab is fixed. Of the ten placements of two b's in the five
        # remaining slots, four match b at the next slot and four match at each
        # free/free adjacency. The two a/a prefix pairs are certain.
        split_expected = {
            "inside": _counts(4, 1, 2.2),
            "moved": _counts(2, 1, 1.0),
            "same": _counts(1, 1, 0.4),
            "change": _counts(1, 1, 0.4),
        }
        twin_expected = {
            **split_expected,
            "inside": _counts(6, 2, 3.2),
            "moved": _counts(0, 0, 0.0),
        }
        for record, raw, expected in (
            (recording, split, split_expected), (twin_recording, twin, twin_expected)
        ):
            with self.subTest(expected=expected):
                actual = partition(record, raw)
                self.assertEqual(actual.keys(), expected.keys())
                for atom, counts in expected.items():
                    self.assertEqual(actual[atom]["opportunities"], counts["opportunities"])
                    self.assertEqual(actual[atom]["observed_count"], counts["observed_count"])
                    self.assertAlmostEqual(
                        actual[atom]["m1_expected_count"], counts["m1_expected_count"], delta=1e-10
                    )

    def test_empty_singleton_and_zero_expectation(self):
        for body in ("*A:\tXXX [= comment] .", "*A:\tword \x150_000\x15"):
            with self.subTest(body=body):
                raw = _chat(body)
                record = _parse_recording("synthetic", raw)
                self.assertEqual(partition(record, raw), dict.fromkeys(
                    ("inside", "moved", "same", "change"), _counts(0, 0, 0.0)
                ))
        raw = _chat("*A:\tone two \x150_0\x15three \x150_0\x15")
        record = _parse_recording("synthetic", raw)
        self.assertEqual(partition(record, raw), {
            "inside": _counts(1, 0, 0.0),
            "moved": _counts(1, 0, 0.0),
            "same": _counts(0, 0, 0.0),
            "change": _counts(0, 0, 0.0),
        })

    def test_bad_or_missing_marks_fail_privately(self):
        marked = _chat("*A:\tfixtureword \x150_0\x15")
        record = _parse_recording("private-id", marked)
        for body, error in (
            ("*A:\tfixtureword \x150_0", "Malformed opaque annotation"),
            ("*A:\tfixtureword \x150_x\x15", "Malformed opaque annotation"),
            ("*A:\tfixtureword \x150020_0019\x15", "ends before it starts"),
            ("*A:\tfixtureword", "outside a marked segment"),
            ("*A:\t\x150_0\x15 fixtureword", "outside a marked segment"),
            ("*A:\tfixtureword [= \x15bad\x15] \x150_0\x15", "Invalid or unterminated"),
        ):
            with self.subTest(error=error):
                raw = _chat(body)
                if error != "Malformed opaque annotation":
                    record = _parse_recording("private-id", raw)
                with self.assertRaisesRegex(ValueError, error) as raised:
                    partition(record, raw)
                self.assertNotIn("fixtureword", str(raised.exception))
                self.assertNotIn("private-id", str(raised.exception))

    def test_disagreeing_words_speakers_units_and_audit_fail_privately(self):
        raw = _chat("*A:\tfixtureword \x150_0\x15\r\n\totherword \x150_1\x15")
        record = _parse_recording("private-id", raw)
        for changed in (
            replace(record, words=("otherword", "fixtureword")),
            replace(record, speakers=(0, 1)),
            replace(record, units=(0, 1)),
            replace(record, audit={**record.audit, "media_marks": 1}),
            replace(record, audit={**record.audit, "main_continuations": 0}),
        ):
            with self.assertRaisesRegex(ValueError, "differs from the frozen recording") as raised:
                partition(changed, raw)
            self.assertNotIn("fixtureword", str(raised.exception))
            self.assertNotIn("private-id", str(raised.exception))

    def test_annotation_across_a_mark_fails_privately(self):
        raw = _chat("*A:\tfixtureword [= before \x150_0\x15 after] \x150_0\x15")
        record = _parse_recording("private-id", raw)
        self.assertEqual(record.words, ("fixtureword",))
        with self.assertRaisesRegex(ValueError, "Malformed opaque annotation") as raised:
            partition(record, raw)
        self.assertNotIn("fixtureword", str(raised.exception))
        self.assertNotIn("private-id", str(raised.exception))

    def test_expectation_alignment_is_strict(self):
        raw = _chat("*A:\ta a \x150_1\x15")
        record = _parse_recording("synthetic", raw)
        for invalid in ((), (1.0, 1.0)):
            with patch("bench_harness.speech_boundaries.adjacent_expectations", return_value=invalid):
                with self.assertRaises(ValueError):
                    partition(record, raw)


if __name__ == "__main__":
    unittest.main()
