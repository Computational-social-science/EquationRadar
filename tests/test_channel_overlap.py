"""Synthetic controls for the cross-microphone waveform measure."""

import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write

from bench_harness import channel_overlap as overlap
from scripts.conditional import align


class ChannelOverlapTests(unittest.TestCase):
    def test_planted_delayed_and_inverted_copy(self):
        rng = np.random.default_rng(912)
        source = rng.integers(-1000, 1001, 1000, dtype=np.int16)
        peer = np.zeros_like(source)
        peer[132:612] = -2 * source[100:580]
        self.assertAlmostEqual(overlap.max_similarity(source, [peer], 100), 1.)
        peer.fill(0)
        peer[133:613] = -2 * source[100:580]
        self.assertLess(overlap.max_similarity(source, [peer], 100), 0.60)

    def test_independent_and_unassessable_windows(self):
        rng = np.random.default_rng(719)
        a, b = rng.integers(-900, 901, (2, 600), dtype=np.int16)
        self.assertLess(overlap.max_similarity(a, [b], 0), 0.60)
        zero = np.zeros_like(a)
        self.assertIsNone(overlap.max_similarity(a, [zero], 0))
        self.assertIsNone(overlap.max_similarity(zero, [b], 0))
        self.assertIsNone(overlap.max_similarity(a, [b], 121))
        self.assertAlmostEqual(overlap.max_similarity(a, [zero, a], 120), 1.)

    def test_collisions_ties_and_alignment(self):
        starts = [0, 90_000, 90_000, 130_000, 600_000, 650_000]
        frames = [11, 9, 13, 21, 61, 62, 120]
        raw, isolated = overlap.mark_words(starts, frames, [0.13, 0.6, 0.3, None, 0.1, 0.05, 0.95])
        np.testing.assert_array_equal(raw, align(starts, frames))
        self.assertEqual(raw.tolist(), [True, False, True, True, False])
        self.assertEqual(isolated.tolist(), [False, False, False, True, False])

    def test_waveform_pipeline_with_shared_and_isolated_events(self):
        rng = np.random.default_rng(422)
        a, b, c = (np.zeros(7000, dtype=np.int16) for _ in range(3))
        a[:160] = 1
        c[:160] = 2
        a[3200:3680] = rng.integers(-900, 901, 480, dtype=np.int16)
        b[3224:3704] = 2 * a[3200:3680]  # Only peer to the shared event, no prior activity.
        c[6080:6560] = rng.integers(-900, 901, 480, dtype=np.int16)
        a[5980:6512] = rng.integers(-900, 901, 532, dtype=np.int16)  # unrelated sound
        # Gap after a's prior onset stays below the committed 150 ms rule.
        a[4160:4480] = 1
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / f"{i}.wav" for i in range(3)]
            for p, values in zip(paths, (a, b, c), strict=True):
                write(p, 16_000, values)
            raw, isolated, stats = overlap.assess(paths, [0, 200_000, 380_000])
            self.assertEqual(raw.tolist(), [[True, False], [False, False], [False, True]])
            self.assertEqual(isolated.tolist(), [[False, False], [False, False], [False, True]])
            self.assertEqual((stats["onsets"], stats["shared"], stats["unassessable"]), (2, 1, 0))
            with self.assertRaisesRegex(ValueError, "sorted integer"):
                overlap.assess(paths, [0, 200_000, 100_000])
            write(paths[2], 16000, np.zeros(len(a) - 1, dtype=np.int16))
            with self.assertRaisesRegex(ValueError, "same number"):
                overlap.assess(paths, [0, 200_000, 380_000])


if __name__ == "__main__":
    unittest.main()
