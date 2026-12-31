"""Synthetic positive and negative controls for the independent AMI reference."""

from decimal import Decimal
import unittest

from scripts.ami_reference import ordered, parse_channel


def _xml(content: str, encoding: str = "UTF-8") -> bytes:
    return (
        f'<?xml version="1.0" encoding="{encoding}"?>'
        '<n:root xmlns:n="http://nite.sourceforge.net/">'
        f"{content}</n:root>"
    ).encode(encoding)


def _segment(href: str, start: str = "2.25", segment_id: str = "s0") -> str:
    return (
        f'<segment n:id="{segment_id}" channel="0" transcriber_start="{start}">'
        f'<n:child href="{href}"/></segment>'
    )


def _link(first: str, last: str | None = None, stem: str = "synthetic.A") -> str:
    span = f"id({first})" if last is None else f"id({first})..id({last})"
    return f"{stem}.words.xml#{span}"


class AMIReferenceTests(unittest.TestCase):
    def test_xml_ordinals_inclusive_ranges_and_lexical_filter(self):
        words = _xml(
            '<w n:id="w90" starttime="4.50" endtime="4.00">Co-op</w>'
            '<disfmarker n:id="ignore,7"/>'
            '<w n:id="p90" punc="true">.</w>'
            '<w n:id="t90" trunc="true">Bro-</w>'
            '<gap n:id="g90"/>'
            '<vocalsound n:id="v90"/>'
            '<transformerror n:id="e90"/>'
            '<w n:id="w3,5" starttime="3.10">Don’t O&apos;Neil</w>'
            '<w n:id="unlinked">skip</w>'
            '<w n:id="third" starttime="7">LOWERcase</w>'
        )
        segments = _xml(
            _segment(_link("third"), "6", "s99")
            + _segment(_link("w90", "w3,5"), "2.25", "s2")
        )
        self.assertEqual(
            parse_channel("synthetic.A", words, segments),
            (
                (Decimal("4.50"), "A", 0, 0, 1, Decimal("2.25"), "Co"),
                (Decimal("4.50"), "A", 0, 1, 1, Decimal("2.25"), "op"),
                (Decimal("3.10"), "A", 7, 0, 1, Decimal("2.25"), "Don’t"),
                (Decimal("3.10"), "A", 7, 1, 1, Decimal("2.25"), "O'Neil"),
                (Decimal("7"), "A", 9, 0, 0, Decimal("6"), "LOWERcase"),
            ),
        )

    def test_declared_encoding_nfc_digits_marks_and_apostrophe_boundaries(self):
        for encoding, lexical, expected in (
            ("ISO-8859-1", "«Café» L&apos;Été", ("Café", "L'Été")),
            (
                "UTF-8",
                "\u0300Cafe\u0301_3٢ x\u0301ʼy 'Hi' a’’b a’\u0301c a’2 a²b",
                ("Café", "3٢", "x\u0301ʼy", "Hi", "a", "b", "a", "c", "a’2", "a", "b"),
            ),
        ):
            with self.subTest(encoding=encoding):
                words = _xml(f'<w n:id="w" starttime="0">{lexical}</w>', encoding)
                entries = parse_channel("synthetic.A", words, _xml(_segment(_link("w"))))
                self.assertEqual(tuple(entry[-1] for entry in entries), expected)
                self.assertEqual(tuple(entry[3] for entry in entries), tuple(range(len(expected))))

    def test_empty_streams_and_unlinked_words(self):
        self.assertEqual(parse_channel("synthetic.A", _xml(""), _xml("")), ())
        words = _xml('<w n:id="unused">unlinked</w>')
        self.assertEqual(parse_channel("synthetic.A", words, _xml("")), ())

    def test_rejects_bad_pointers_and_overlaps(self):
        words = _xml(
            '<w n:id="a" starttime="0">one</w><gap n:id="g"/>'
            '<w n:id="z" starttime="1">two</w>'
        )
        for href in (_link("missing"), _link("z", "a"), _link("a", stem="synthetic.B"), "malformed"):
            with self.subTest(href=href), self.assertRaises(ValueError):
                parse_channel("synthetic.A", words, _xml(_segment(href)))
        overlapping = _segment(_link("a", "g"), segment_id="s3") + _segment(_link("g", "z"))
        with self.assertRaisesRegex(ValueError, "overlapping"):
            parse_channel("synthetic.A", words, _xml(overlapping))

    def test_rejects_invalid_times_only_when_required(self):
        segment = _xml(_segment(_link("w")))
        for attribute in ("", 'starttime="NaN"', 'starttime="Infinity"', 'starttime="unknown"'):
            with self.subTest(attribute=attribute), self.assertRaisesRegex(ValueError, "starttime"):
                parse_channel("synthetic.A", _xml(f'<w n:id="w" {attribute}>valid</w>'), segment)
        words = _xml('<w n:id="w" starttime="1" endtime="0">valid</w>')
        with self.assertRaisesRegex(ValueError, "transcriber_start"):
            parse_channel("synthetic.A", words, _xml(_segment(_link("w"), "NaN")))

    def test_rejects_malformed_xml_and_structure(self):
        missing_link = '<segment n:id="s" transcriber_start="1"/>'
        duplicate_word_id = '<gap n:id="w"/><w n:id="w"/>'
        for words, segments in (
            (b'<broken>', _xml("")),
            (b'<root/>', _xml("")),
            (_xml(duplicate_word_id), _xml("")),
            (_xml('<w n:id="w"><nested/></w>'), _xml("")),
            (_xml(""), _xml(missing_link)),
        ):
            with self.subTest(words=words, segments=segments), self.assertRaises(ValueError):
                parse_channel("synthetic.A", words, segments)

    def test_orders_apply_tie_rules_without_reversing_within_channel(self):
        def entry(start, agent, index, piece, segment, segment_start, label):
            return Decimal(start), agent, index, piece, segment, Decimal(segment_start), label

        entries = (
            entry("2", "A", 4, 1, 2, "0", "A41"),
            entry("1", "B", 9, 0, 0, "0", "B90"),
            entry("2", "B", 6, 0, 0, "0", "B60"),
            entry("2", "A", 4, 0, 2, "0", "A40"),
            entry("2", "A", 7, 0, 1, "0", "A70"),
        )
        expected = {
            "word": ("B90", "A40", "A41", "A70", "B60"),
            "reverse_tie": ("B90", "B60", "A40", "A41", "A70"),
            "segment": ("A70", "A40", "A41", "B60", "B90"),
        }
        for order, labels in expected.items():
            with self.subTest(order=order):
                self.assertEqual(tuple(item[-1] for item in ordered(iter(entries), order)), labels)
        self.assertEqual(ordered([]), ())
        with self.assertRaises(ValueError):
            ordered(entries, "invalid")


if __name__ == "__main__":
    unittest.main()
