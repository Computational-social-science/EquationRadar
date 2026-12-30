"""Recheck the two aggregate primary contrasts without the forward moment or percentile routines."""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path

from bench_harness.sbc_words import read_corpus
from scripts.measure_speech import OUTPUT, check_design, require, reverse_check


def percentile(ordered: list[float], position: int) -> float:
    lower, part = divmod((len(ordered) - 1) * position, 80)
    return ((80 - part) * ordered[lower] + part * ordered[lower + 1]) / 80


def estimate(rows: list[tuple[float, int]], seed: int) -> tuple[float, float, float]:
    """Weight each recording by its multiplicity within a resample."""
    import numpy as np

    random = np.random.Generator(np.random.PCG64(seed))
    m = len(rows)

    def contrast(weights):
        return 10000 * math.fsum(rows[i][0] * b for i, b in weights.items()) / sum(
            rows[i][1] * b for i, b in weights.items())

    draws = sorted(contrast(Counter(random.integers(m, size=m).tolist())) for _ in range(10_000))
    return contrast(dict.fromkeys(range(m), 1)), percentile(draws, 1), percentile(draws, 79)


def confirm(archive: Path) -> None:
    check_design()
    saved = json.loads(OUTPUT.read_text(encoding="utf-8"))["sets"]
    recordings = iter(read_corpus(archive))
    max_error = 0.0
    for name, size, seed in (("first", 46, 301201), ("reserved", 14, 301202)):
        rows = []
        for _ in range(size):
            words = next(recordings).words
            hits = sum(words[i] == words[i - 1] for i in range(1, len(words)))
            rows.append((hits - reverse_check(words), len(words) - 1))
        actual = estimate(rows, seed)
        one = saved[name]["lags"]["1"]
        target = (one["deviation_vs_m1_per_10000"], *one["bootstrap_interval_per_10000"])
        require(all(math.isfinite(x) for x in actual + target), "Nonfinite estimate")
        error = max(abs(a - b) for a, b in zip(actual, target, strict=True))
        max_error = max(max_error, error)
        require(error < 1e-9, "Independent primary recheck outside numeric tolerance")
    require(next(recordings, None) is None, "Additional recording")
    print(f"Two contrasts and four endpoints checked. Maximum absolute discrepancy {max_error:.4g} per 10,000.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    confirm(parser.parse_args().archive)
