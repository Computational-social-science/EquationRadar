"""Synthetic coverage for the pinned CHAT word-view reader."""

import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZipFile

from bench_harness.sbc_words import _parse_recording, read_corpus


def _chat(body: str) -> bytes:
    return ("@UTF8\n@Begin\n" + body + "\n@End\n").encode()


class SBCRecordingTests(unittest.TestCase):
    def test_case_order_speakers_and_main_tier_continuations(self):
        raw = _chat(
            "*T01:\tSo <I said> [/] I said HELLO . \x151_30\x15\n"
            "\tWe kept talking . \x1531_40\x15\n"
            "%com:\tignored talk\n"
            "\talso ignored\n"
            "@Comment:\tignored header\n"
            "\tignored continuation\n"
            "*T02:\tX xxx yyy www &=gesture .\n"
            "*T02:\tHello .\n"
            "*T01:\tbye ."
        )
        record = _parse_recording("SBC001", raw)
        self.assertEqual(record.recording, "SBC001")
        self.assertEqual(
            record.words,
            ("So", "I", "said", "I", "said", "HELLO", "We", "kept", "talking", "Hello", "bye"),
        )
        self.assertEqual(record.speakers, (0,) * 9 + (1, 0))
        self.assertEqual(record.units, (0,) * 9 + (2, 3))
        self.assertEqual(record.audit["main_tiers"], 4)
        self.assertEqual(record.audit["main_continuations"], 1)
        self.assertEqual(record.audit["empty_main_tiers"], 1)
        self.assertEqual(record.audit["media_marks"], 2)
        self.assertEqual(record.audit["bracket_annotations"], 1)
        self.assertEqual(record.audit["placeholder_fields"], 4)
        self.assertTrue(all(type(value) is int for value in record.audit.values()))
        for private in ("HELLO", "talking", "T01", "T02"):
            self.assertNotIn(private, repr(record))

    def test_annotation_edges_and_unicode_words(self):
        record = _parse_recording("SBC002", _chat(
            "*SPK:\tCa\u23089fe\u0301: can't can\u2019t a\u0301\u0323:bc "
            "R2D2 \u0661\u0662 12:30 rock_n-roll 'quoted' . "
            "st:- wor- &+frag &~sound &-uh &=breath &{l=laugh word &}l=laugh "
            "pre(fill)post (0.6) [= secret texts] actual [: replacement] bad@unknown +/. "
            "pre\x151_2\x15post a\u2308b\u2309 c: d"
        ))
        self.assertEqual(record.words, (
            "Caf\u00e9", "can't", "can\u2019t", "\u1ea1\u0301bc",
            "R2D2", "\u0661\u0662", "12", "30", "rock", "n", "roll", "quoted",
            "word", "actual", "pre", "post", "ab", "c", "d",
        ))
        self.assertEqual(record.audit["overlap_marks"], 3)
        self.assertEqual(record.audit["parenthesized_fields"], 2)
        self.assertEqual(record.audit["fragment_fields"], 4)
        self.assertEqual(record.audit["opaque_fields"], 1)
        self.assertEqual(record.audit["prosodic_lengths"], 3)

    def test_malformed_records_fail_without_exposing_body(self):
        cases = (
            (b"\xff", "invalid UTF-8"),
            (b"@Begin\n*SPK:\tsecret\n", "CHAT envelope"),
            (_chat("\tsecret"), "Orphan CHAT continuation"),
            (_chat("*SPK secret"), "Malformed CHAT main tier"),
            (_chat("*SPK:\tOkay [unclosed secret"), "Malformed opaque annotation"),
            (_chat("*SPK:\tOkay \x15bad_media secret\x15"), "Malformed opaque annotation"),
            (_chat("untyped secret"), "Unrecognized CHAT tier"),
        )
        for raw, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message) as raised:
                    _parse_recording("SBC002", raw)
                self.assertNotIn("secret", str(raised.exception))


class SBCArchiveTests(unittest.TestCase):
    def _archive(self, path: Path, *, duplicate: bool = False, missing: bool = False):
        with ZipFile(path, "w") as archive:
            archive.writestr("__MACOSX/SBCSAE/._SBC001.cha", b"\xff")
            archive.writestr("SBCSAE/info.txt", b"\xff")
            for index in range(60, int(missing), -1):
                body = "*BBB:\tokay" if index == 2 else "*AAA:\tGood"
                archive.writestr(f"SBCSAE/SBC{index:03d}.cha", _chat(body))
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    archive.writestr("SBCSAE/SBC060.cha", _chat("*CCC:\tFine"))
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def test_archive_hash_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "substitute.zip")
            self._archive(path)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                next(read_corpus(path))

    def test_recordings_in_numeric_order_and_speaker_ids_reset(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "fixture.zip")
            digest = self._archive(path)
            with patch("bench_harness.sbc_words.SBC_ARCHIVE_SHA256", digest):
                recordings = list(read_corpus(path))
        self.assertEqual([r.recording for r in recordings], [f"SBC{i:03d}" for i in range(1, 61)])
        self.assertEqual(recordings[0].words, ("Good",))
        self.assertEqual(recordings[1].words, ("okay",))
        self.assertTrue(all(record.speakers == (0,) for record in recordings))

    def test_duplicate_and_missing_members_fail_before_yield(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "fixture.zip")
            for options, message in (
                ({"duplicate": True}, "duplicate SBCSAE"),
                ({"missing": True}, "missing an expected recording member"),
            ):
                with self.subTest(options=options):
                    digest = self._archive(path, **options)
                    with patch("bench_harness.sbc_words.SBC_ARCHIVE_SHA256", digest):
                        with self.assertRaisesRegex(ValueError, message):
                            next(read_corpus(path))


if __name__ == "__main__":
    unittest.main()
