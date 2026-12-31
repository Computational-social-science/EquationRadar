"""Check observed joint cells independently of the forward sampler and marker code."""
import argparse
import json
from math import fsum
from pathlib import Path
from statistics import mean, median

import numpy as np
from scipy.io import wavfile

from scripts import ami_groups, ami_reference
from scripts.speaker_reference import reference_order

CELLS = ("neither", "audio_only", "transcript_only", "both")


def verify(ok):
    if not ok:
        raise ValueError("Joint reconstruction disagrees.")


def close(x, y):
    verify(abs(x-y) < 1e-7)


def events(levels):
    threshold = np.sort(levels)[(len(levels)-1)//5]
    onset = []
    gap = None
    for j, value in enumerate(levels):
        if value > threshold:
            if gap is not None and gap >= 15 and j+2 < len(levels) and min(levels[j+1:j+3]) > threshold:
                onset.append(j)
            gap = 0
        elif gap is not None:
            gap += 1
    return onset


def wave_events(path):
    rate, samples = wavfile.read(path, mmap=True)
    verify(rate == 16000 and samples.ndim == 1 and samples.dtype == np.int16)
    frames = samples[:len(samples)//160*160].reshape(-1, 160)
    power = np.einsum("ij,ij->i", frames, frames, dtype=np.int64)
    return events(power)


def assigned(starts, ticks):
    marks = set()
    for t in ticks:
        distance = np.abs(starts - t * 10000)
        i = int(distance.argmin())
        if distance[i] <= 100000:
            marks.add(i)
    return marks


def timeline(z, key, roster):
    entries = []
    for agent in roster:
        stem = key + "." + agent
        entries.extend(ami_reference.parse_channel(
            stem, z.read(f"words/{stem}.words.xml"), z.read(f"segments/{stem}.segments.xml")))
    seq = ami_reference.ordered(entries)
    starts = np.array([round(x[0]*1000000) for x in seq], dtype=np.int64)
    p = reference_order([x[6] for x in seq], [x[1] for x in seq]).probabilities
    return seq, starts, p


def rows(seq, p, marks, second=None):
    cells = {k: [0, 0, 0.] for k in CELLS}
    for i, (left, right) in enumerate(zip(seq, seq[1:]), 1):
        if left[1] != right[1]:
            continue
        flag = left[4] != right[4] if second is None else i in second
        key = (("neither", "audio_only"), ("transcript_only", "both"))[flag][i in marks]
        c = cells[key]
        c[0] += 1
        c[1] += int(left[6] == right[6])
        c[2] += float(p[i-1])
    return cells


def rate(c):
    return 10000*(c[1]-c[2])/c[0]


def check_counts(refs, result):
    for k in CELLS:
        n, hits, expected = [fsum(x[k][j] for x in refs) for j in range(3)]
        row = result[k]
        verify((n, hits) == (row["n"], row["matches"]))
        close(expected, row["expected"])


def check_summary(groups, report):
    for block, item in zip(groups, report["groups"], strict=True):
        check_counts(block, item["counts"])
    check_counts([m for block in groups for m in block], report["counts"])
    for key, contrast in report["contrasts"].items():
        a, b = ("audio_only", "transcript_only") if key == "paired" else (key, "neither")
        diff = [[rate(m[a])-rate(m[b]) for m in block if m[a][0] and m[b][0]] for block in groups]
        verify([len(xs) for xs in diff] == contrast["group_meetings"])
        averages = [mean(xs) for xs in diff if xs]
        for x, y in zip(averages, contrast["group_values"], strict=True):
            close(x, y)
        if not averages:
            verify(contrast["observed"] is None)
            continue
        close(median(averages), contrast["observed"])
        if len(averages) > 1:
            loo = [median(averages[:i]+averages[i+1:]) for i in range(len(averages))]
            close(min(loo), contrast["loo_min"])
            close(max(loo), contrast["loo_max"])


def main():
    parser = argparse.ArgumentParser()
    for name in ("manual", "audio", "result"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    published = json.loads(args.result.read_bytes())
    with ami_groups.open_source(args.manual) as z:
        roster = ami_groups.inventory(z)
        groups = roster.clusters["natural"]
        ref = {}
        for key in sorted(k for g in groups for k in g):
            seq, starts, p = timeline(z, key, roster.members[key])
            ticks = wave_events(args.audio / f"{key}.wav")
            for panel, shift in (("observed", 0), ("delayed", 100)):
                marks = assigned(starts, [t+shift for t in ticks])
                ref[panel, key] = rows(seq, p, marks)
    for panel, tables in published["panels"].items():
        for name, omit in (("all", set()), ("clean", ami_groups.ISSUES)):
            check_summary([[ref[panel, k] for k in g if k not in omit] for g in groups], tables[name])
    print("Reconstructed both timings, exclusions, cell counts, expectations and group differences.")


if __name__ == "__main__":
    main()
