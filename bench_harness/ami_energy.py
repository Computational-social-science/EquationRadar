"""Read fixed 10 ms PCM energy and detect acoustic resumptions."""

from os import fspath
import operator
import wave

import numpy as np

FRAME_SAMPLES = 160
SAMPLE_RATE = 16_000
ACTIVE_FRAMES = 3


def frame_energy(path):
    """Return the sum of squared sample values in each complete 10 ms frame."""
    with wave.open(fspath(path), "rb") as source:
        if (source.getnchannels(), source.getframerate(), source.getsampwidth(),
                source.getcomptype()) != (1, SAMPLE_RATE, 2, "NONE"):
            raise ValueError("Expected 16 kHz mono PCM16 WAV.")
        samples = source.getnframes()
        if samples < FRAME_SAMPLES:
            raise ValueError("Recording has no complete energy frame.")
        energies = np.empty(samples // FRAME_SAMPLES, dtype=np.int64)
        for start in range(0, len(energies), 4096):
            stop = min(start + 4096, len(energies))
            count = (stop - start) * FRAME_SAMPLES
            payload = source.readframes(count)
            if len(payload) != 2 * count:
                raise ValueError("Truncated WAV data.")
            values = np.frombuffer(payload, dtype="<i2").astype(np.int64)
            frames = values.reshape(-1, FRAME_SAMPLES)
            energies[start:stop] = np.sum(frames * frames, axis=1)
        remainder = samples % FRAME_SAMPLES
        if len(source.readframes(remainder)) != 2 * remainder:
            raise ValueError("Truncated WAV data.")
    return energies


def onsets(energy, quantile=0.20, quiet=15):
    """Return the first frame of each sustained resumption after a quiet span.

    Frame energies at or below the lower empirical quantile count as quiet.
    Leading quiet frames require an earlier active frame to contribute.
    """
    levels = np.asarray(energy)
    if levels.ndim != 1 or not levels.size or levels.dtype.kind not in "uif":
        raise ValueError("Expected a nonempty numeric energy vector.")
    if not np.isfinite(levels).all() or (levels < 0).any():
        raise ValueError("Invalid frame energy.")
    quiet = operator.index(quiet)
    if quiet < 1 or not 0 <= quantile <= 1:
        raise ValueError("Invalid quiet duration or quantile.")
    threshold = np.quantile(levels, quantile, method="lower")
    active = np.flatnonzero(levels > threshold)
    after_pause = active[1:][np.diff(active) > quiet]
    candidates = after_pause[after_pause + ACTIVE_FRAMES <= levels.size]
    following = np.arange(1, ACTIVE_FRAMES)
    sustained = (levels[candidates[:, None] + following] > threshold).all(axis=1)
    return candidates[sustained]
