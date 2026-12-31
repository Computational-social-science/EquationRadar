"""Planted channel mapping, tied timing and same-support checks."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from scripts import headset_probe as h


def metadata(mapping):
    elements = "".join(f'<speaker nxt_agent="{s}" channel="{c}"/>' for s, c in mapping)
    return f'<meetings><meeting observation="EN2001a">{elements}</meeting></meetings>'


class Controls(unittest.TestCase):
    def test_channel_metadata_and_corruption(self):
        self.assertEqual(h.channel_map(metadata(reversed(tuple(h.CHANNELS.items())))), h.CHANNELS)
        swapped = dict(h.CHANNELS, A=1, B=0)
        for mapping in (swapped.items(), list(h.CHANNELS.items())[:-1],
                        [("A", 0)] + list(h.CHANNELS.items())[0:4]):
            with self.assertRaisesRegex(RuntimeError, "channel"):
                h.channel_map(metadata(mapping))

    def test_align_before_channel_and_speaker_gates(self):
        starts = [0, 100_000, 100_000, 280_000, 480_000, 680_000, 800_000]
        speakers = list("AABBBAA")
        own, mismatched = h.aligned_assignments(
            starts, speakers, [[10, 68, 80], [10, 28, 48]], {"A": 0, "B": 1},
        )
        # At the A/B tie, the earlier global position receives both tracks' marks.
        # The A/B and B/A crossings are ineligible under either assignment.
        self.assertEqual(own.tolist(), [True, False, True, True, False, True])
        self.assertEqual(mismatched.tolist(), [True, False, False, False, False, False])
        with self.assertRaisesRegex(RuntimeError, "timing or roster"):
            h.aligned_assignments(starts, speakers, [[10], [10]], {"A": 0, "B": 0})

    def test_comparison_reconciles_cells_and_keeps_missing(self):
        same = np.array([True] * 4 + [False])
        matches = np.array([False, True, False, True, True])
        probability = [0.25] * 5
        mark = np.array([False, True, False, True, True])
        text = np.array([False, False, True, True, True])
        cells = h.comparison(same, mark, text, matches, probability,
                             ("neither", "headset_only", "transcript_only", "both"))
        self.assertEqual([v["n"] for v in cells.values()], [1] * 4)
        self.assertEqual(cells["both"], {"n": 1, "matches": 1, "expected": 0.25})
        status = h.marker_summary(cells)
        self.assertEqual(status["flagged"], {"n": 2, "matches": 2, "expected": 0.5})
        self.assertEqual(status["adjusted_difference_per_10000"], 10000.)
        absent = h.comparison(same, np.zeros(5, bool), text, matches, probability,
                              ("neither", "headset_only", "transcript_only", "both"))
        self.assertIsNone(h.marker_summary(absent)["adjusted_difference_per_10000"])

    def test_wave_header_rejects_wrong_channels(self):
        with TemporaryDirectory() as d:
            for n in (1, 2):
                p = Path(d) / f"track{n}.wav"
                with wave.open(str(p), "wb") as stream:
                    stream.setparams((n, 2, 16000, 0, "NONE", "not compressed"))
                    stream.writeframes(b"\x00" * (n * 2 * 160))
                if n == 1:
                    self.assertEqual(h.wave_samples(p), 160)
                else:
                    with self.assertRaisesRegex(RuntimeError, "PCM16"):
                        h.wave_samples(p)


if __name__ == "__main__":
    unittest.main()
