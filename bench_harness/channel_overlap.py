"""Assess short-window waveform similarity among aligned headset microphones."""

from operator import index

import numpy as np
from scipy.io import wavfile

from bench_harness.ami_energy import ACTIVE_FRAMES, FRAME_SAMPLES, SAMPLE_RATE, frame_energy, onsets

WINDOW = FRAME_SAMPLES * ACTIVE_FRAMES
MAX_LAG = 32
SHARED_THRESHOLD = 0.60
FRAME_US = 10_000
TOLERANCE_US = 100_000


def max_similarity(source, peers, position):
    """Largest absolute normalized dot product over assessable peers and lags."""
    window = source[position:position + WINDOW].astype(np.float64)
    if len(window) != WINDOW:
        return None
    energy = window @ window
    if energy == 0:
        return None

    best = None
    for peer in peers:
        first = max(0, position - MAX_LAG)
        last = min(len(peer) - WINDOW, position + MAX_LAG)
        if first > last:
            continue
        samples = peer[first:last + WINDOW].astype(np.float64)
        prefix = np.concatenate(([0.0], np.cumsum(samples * samples)))
        peer_energy = prefix[WINDOW:] - prefix[:-WINDOW]
        valid = peer_energy > 0
        if not valid.any():
            continue
        numerators = np.correlate(samples, window, mode="valid")
        value = float(np.max(np.abs(numerators[valid]) / np.sqrt(energy * peer_energy[valid])))
        best = value if best is None else max(best, value)
    return None if best is None else min(best, 1.0)


def mark_words(starts, frames, similarities):
    """Pair masks on the complete word time line with the prior earliest-tie rule."""
    ticks = FRAME_US * np.asarray(frames, dtype=np.int64)
    # Unique times let both exact and nearest matches select the first word at a tie.
    times, first = np.unique(starts, return_index=True)
    right = np.searchsorted(times, ticks)
    before = np.clip(right - 1, 0, len(times) - 1)
    after = np.clip(right, 0, len(times) - 1)
    prior_distance = np.abs(ticks - times[before])
    next_distance = np.abs(ticks - times[after])
    closest = first[np.where(prior_distance <= next_distance, before, after)]
    mapped = np.minimum(prior_distance, next_distance) <= TOLERANCE_US
    words = np.zeros(len(starts), dtype=bool)
    words[closest[mapped]] = True
    isolated = words.copy()
    bad = np.array([v is None or v >= SHARED_THRESHOLD for v in similarities], dtype=bool)
    isolated[closest[mapped & bad]] = False
    return words[1:], isolated[1:]


def _pcm(path):
    rate, data = wavfile.read(path, mmap=True)
    if rate != SAMPLE_RATE or data.ndim != 1 or data.dtype.kind != "i" or data.dtype.itemsize != 2:
        raise ValueError("Expected 16 kHz mono PCM16 WAV.")
    return data


def assess(paths, starts):
    """Return raw and isolated pair masks and pre-alignment event summaries."""
    if len(paths) < 2:
        raise ValueError("At least two microphone tracks are required.")
    starts = np.array([index(t) for t in starts], dtype=np.int64)
    tracks = [_pcm(path) for path in paths]
    samples = len(tracks[0])
    if any(len(track) != samples for track in tracks):
        raise ValueError("Headset waveforms must cover the same number of samples.")
    if len(starts) < 2 or np.any(starts[1:] < starts[:-1]):
        raise ValueError("Expected sorted integer word starts.")
    if starts[0] < 0 or starts[-1] >= (samples // FRAME_SAMPLES) * FRAME_US:
        raise ValueError("Word timeline must fall within complete frames.")

    raw, isolated, scores = [], [], []
    for i, (path, track) in enumerate(zip(paths, tracks, strict=True)):
        frames = onsets(frame_energy(path))
        peers = tracks[:i] + tracks[i+1:]
        values = [max_similarity(track, peers, int(frame) * FRAME_SAMPLES) for frame in frames]
        raw_row, isolated_row = mark_words(starts, frames, values)
        raw.append(raw_row)
        isolated.append(isolated_row)
        scores.extend(values)

    defined = [value for value in scores if value is not None]
    shared = sum(value >= SHARED_THRESHOLD for value in defined)
    stats = {"onsets": len(scores), "shared": shared, "isolated": len(defined) - shared,
             "unassessable": len(scores) - len(defined),
             "median_max_similarity": float(np.median(defined)) if defined else None}
    return np.stack(raw), np.stack(isolated), stats
