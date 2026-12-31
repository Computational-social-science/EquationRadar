"""Synthetic waveform witnesses and an independent scalar onset reference."""

from pathlib import Path
from random import Random
import struct
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from bench_harness.ami_energy import frame_energy, onsets


def wav(path, values, rate=16_000, channels=1):
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(struct.pack(f"<{len(values)}h", *values))


def scalar(values, q, quiet):
    threshold = sorted(values)[int(q * (len(values) - 1))]
    seen = False
    quiet_run = 0
    selected = []
    for i, value in enumerate(values):
        if value <= threshold:
            quiet_run += 1
            continue
        if seen and quiet_run >= quiet and i + 2 < len(values):
            if values[i + 1] > threshold and values[i + 2] > threshold:
                selected.append(i)
        seen = True
        quiet_run = 0
    return selected


class TestAcousticEnergy(unittest.TestCase):
    def test_complete_frames_and_wide_squares(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "signal.wav"
            values = [-32768] * 160 + [0, 17] * 80 + [309] * 159
            wav(path, values)
            result = frame_energy(path)
        self.assertEqual(result.dtype, np.int64)
        self.assertEqual(result.tolist(), [160 * 32768**2, 80 * 17**2])

    def test_invalid_waveforms(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "signal.wav"
            wav(path, [0] * 480, channels=2)
            with self.assertRaises(ValueError):
                frame_energy(path)
            wav(path, [0] * 480, rate=8_000)
            with self.assertRaises(ValueError):
                frame_energy(path)
            wav(path, [0] * 159)
            with self.assertRaises(ValueError):
                frame_energy(path)
            wav(path, [0] * 321)
            path.write_bytes(path.read_bytes()[:-2])
            with self.assertRaisesRegex(ValueError, "Truncated"):
                frame_energy(path)

    def test_leading_quiet_transients_and_cutoffs(self):
        values = [0] * 20 + [3] * 3 + [0] * 14 + [3] * 4
        values += [0] * 15 + [3] * 2 + [0] * 15 + [3] * 3 + [0] * 15 + [3] * 2
        self.assertEqual(onsets(values).tolist(), [73])
        self.assertEqual(onsets([7] * 23).tolist(), [])
        self.assertEqual(onsets([1, 0, 1, 1, 1], 0.0, 1).tolist(), [2])
        self.assertEqual(onsets([1, 0, 1, 1, 1], 1.0, 1).tolist(), [])

    def test_scalar_reference_and_invalid_energy(self):
        rng = Random(20261231)
        for _ in range(50):
            values = [rng.randrange(5) for _ in range(rng.randrange(1, 120))]
            for q in (0.0, 0.2, 0.63, 1.0):
                for quiet in (1, 4, 15):
                    self.assertEqual(onsets(values, q, quiet).tolist(), scalar(values, q, quiet))
        for bad in ([], [[1]], [-1], ["3"], [np.nan], [np.inf]):
            with self.assertRaises(ValueError):
                onsets(bad)
        with self.assertRaises(ValueError):
            onsets([1], quiet=0)
