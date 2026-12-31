"""Synthetic tests of the AMI NXT word view and meeting orderings."""

from decimal import Decimal
import unittest

from bench_harness.ami_words import ordered, parse_channel


_STEM = "EN0000a.A"


def _xml(body: str = "", encoding: str = "UTF-8") -> bytes:
    return (
        f'<?xml version="1.0" encoding="{encoding}"?>'
        '<nite:root xmlns:nite="http://nite.sourceforge.net/">'
        f"{body}</nite:root>"
    ).encode(encoding)


def _word(element_id: str, text: str, attributes: str = 'starttime="1" endtime="2"') -> str:
    return f'<w nite:id="{element_id}" {attributes}>{text}</w>'


def _pointer(fragment: str, stream: str = f"{_STEM}.words.xml") -> str:
    return f'<nite:child href="{stream}#{fragment}"/>'


def _segment(child: str, start: str = "1", end: str = "2") -> str:
    return (
        '<segment nite:id="EN0000a.sync.3" channel="0" '
        f'transcriber_start="{start}" transcriber_end="{end}">{child}</segment>'
    )


class AMIWordsTests(unittest.TestCase):
    def test_inclusive_ranges_and_all_audit_counts(self):
        words = _xml(
            _word("w9,part", "Cafe\u0301 / can’t: &amp;+KEEP ٣")
            + '<vocalsound nite:id="marker"/>'
            + _word("w2", ".", 'punc="true" trunc="true"')
            + _word("w1,part", "TRUNCATED", 'trunc="true" starttime="3" endtime="2"')
            + _word("middle", "---")
            + _word("w0", "Finish", 'starttime="4.10" endtime="4.1"')
            + _word("alone", "UNLINKED", 'starttime="4" endtime="3"')
            + _word("alone-trunc", "UNLINKED-TRUNCATED", 'trunc="true"')
            + _word("single", "XX", 'starttime="7" endtime="6"')
            + _word("last", "NO-TIME", "")
        )
        segments = _xml(
            _segment(_pointer("id(single)"), start="7.01", end="7")
            + _segment(_pointer("id(w9,part)..id(w0)"), start="0.1")
        )
        entries, audit = parse_channel(_STEM, words, segments)
        self.assertEqual(entries, (
            (Decimal("1"), "A", 0, 0, 1, Decimal("0.1"), "Café"),
            (Decimal("1"), "A", 0, 1, 1, Decimal("0.1"), "can’t"),
            (Decimal("1"), "A", 0, 2, 1, Decimal("0.1"), "KEEP"),
            (Decimal("1"), "A", 0, 3, 1, Decimal("0.1"), "٣"),
            (Decimal("4.10"), "A", 5, 0, 1, Decimal("0.1"), "Finish"),
            (Decimal("7"), "A", 8, 0, 0, Decimal("7.01"), "XX"),
        ))
        self.assertEqual(audit, {
            "elements": 10, "words": 9, "punct": 1, "truncated": 2,
            "unlinked": 3, "empty": 1, "pieces": 6, "segments": 2,
            "reversed_segments": 1, "reversed_words": 3,
        })
        self.assertTrue(all(type(count) is int for count in audit.values()))

    def test_declared_latin1_and_literal_flags(self):
        words = _xml(
            _word("w0", "É-é", 'starttime="0" endtime="0" punc="True" trunc="1"'),
            encoding="ISO-8859-1",
        )
        entries, audit = parse_channel(_STEM, words, _xml(_segment(_pointer("id(w0)"))))
        self.assertEqual(tuple(entry[-1] for entry in entries), ("É", "é"))
        self.assertEqual((audit["punct"], audit["truncated"]), (0, 0))

    def test_empty_streams(self):
        entries, audit = parse_channel(_STEM, _xml(), _xml())
        self.assertEqual(entries, ())
        self.assertEqual(len(audit), 10)
        self.assertTrue(all(count == 0 for count in audit.values()))

    def test_orderings_preserve_entries_and_internal_ties(self):
        a_words = _xml(
            _word("w0", "A0 A1")
            + _word("w1", "A2")
            + _word("w2", "A3", 'starttime="3" endtime="3"')
        )
        a_segments = _xml(
            _segment(_pointer("id(w2)"), start="0")
            + _segment(_pointer("id(w0)..id(w1)"), start="0")
        )
        b_stem = "EN0000a.B"
        b_words = _xml(
            _word("w0", "B0 B1")
            + _word("w1", "B2", 'starttime="0.9" endtime="2"')
            + _word("w2", "B3", 'starttime="2" endtime="3"')
        )
        b_segments = _xml(
            _segment(_pointer("id(w0)..id(w2)", stream=f"{b_stem}.words.xml"), start="0"),
        )
        a, _ = parse_channel(_STEM, a_words, a_segments)
        b, _ = parse_channel(b_stem, b_words, b_segments)
        shuffled = tuple(reversed(a + b))
        self.assertEqual(ordered(iter(shuffled)), (b[2], *a[:3], *b[:2], b[3], a[3]))
        self.assertEqual(
            ordered(shuffled, "reverse_tie"), (b[2], *b[:2], *a[:3], b[3], a[3]),
        )
        by_segment = ordered(shuffled, "segment")
        self.assertEqual(by_segment, (a[3], *a[:3], *b))
        self.assertIs(by_segment[0], a[3])
        with self.assertRaisesRegex(ValueError, "ordering"):
            ordered(a, "unrecognised")

    def test_rejects_bad_pointers_and_targets(self):
        words = _xml(_word("w0", "First") + '<gap nite:id="w1"/>' + _word("w2", "Last"))
        cases = (
            (_segment(""), "one NITE child"),
            (_segment(_pointer("id(w0)") + _pointer("id(w1)")), "one NITE child"),
            (_segment(_pointer("id(w0)..w2")), "Malformed AMI segment pointer"),
            (_segment(_pointer("id(w0)..id(w1)..id(w2)")), "Malformed AMI segment pointer"),
            (_segment(_pointer("id(w0)", "EN0000a.B.words.xml")), "wrong word stream"),
            (_segment(_pointer("id(w5)")), "Unknown AMI segment pointer target"),
            (_segment(_pointer("id(w0)..id(w5)")), "Unknown AMI segment pointer target"),
            (_segment(_pointer("id(w2)..id(w0)")), "Reversed AMI segment pointer range"),
            (
                _segment(_pointer("id(w0)..id(w1)")) + _segment(_pointer("id(w1)..id(w2)")),
                "Overlapping AMI segment pointers",
            ),
        )
        for body, error in cases:
            with self.subTest(error=error, body=body):
                with self.assertRaisesRegex(ValueError, error):
                    parse_channel(_STEM, words, _xml(body))

    def test_rejects_bad_word_times(self):
        segments = _xml(_segment(_pointer("id(w0)")))
        cases = (
            ('endtime="2"', "Missing time"),
            ('starttime="1"', "Missing time"),
            ('starttime="-0.1" endtime="2"', "Invalid AMI starttime"),
            ('starttime="1" endtime="NaN"', "Invalid AMI endtime"),
            ('starttime="Infinity" endtime="2"', "Invalid AMI starttime"),
            ('starttime="opaque" endtime="2"', "Invalid AMI starttime"),
        )
        for attributes, error in cases:
            with self.subTest(attributes=attributes):
                with self.assertRaisesRegex(ValueError, error):
                    parse_channel(_STEM, _xml(_word("w0", "Word", attributes)), segments)

    def test_rejects_bad_segment_times(self):
        words = _xml(_word("w0", "Word"))
        pointer = _pointer("id(w0)")
        cases = (
            (_segment(pointer, start="-1"), "Invalid AMI transcriber_start"),
            (_segment(pointer, end="sNaN"), "Invalid AMI transcriber_end"),
            (_segment(pointer).replace(' transcriber_end="2"', ""), "Missing AMI segment time"),
        )
        for body, error in cases:
            with self.subTest(body=body):
                with self.assertRaisesRegex(ValueError, error):
                    parse_channel(_STEM, words, _xml(body))

    def test_rejects_malformed_streams_and_word_ids(self):
        cases = (
            (b"<broken", "Malformed AMI word XML"),
            (b"<root/>", "Expected a NITE root"),
            (_xml(_segment(_pointer("id(w0)"))), "Unexpected element"),
            (_xml("<w>Word</w>"), "Missing or duplicate AMI word-stream ID"),
            (_xml("<gap/>"), "Missing or duplicate AMI word-stream ID"),
            (_xml(_word("w0", "First") + '<gap nite:id="w0"/>'), "Missing or duplicate AMI word-stream ID"),
        )
        for words, error in cases:
            with self.subTest(error=error, words=words):
                with self.assertRaisesRegex(ValueError, error):
                    parse_channel(_STEM, words, _xml())


if __name__ == "__main__":
    unittest.main()
