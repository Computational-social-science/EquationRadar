"""Build disjoint acoustic windows and seal an exploratory group split."""

import argparse
from bisect import bisect_left
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from bench_harness import ami_words, local_alignment as core
from bench_harness.ami_energy import frame_energy, onsets
from scripts import ami_groups, conditional, measure_alignment
from scripts.measure_speech import ROOT, STORE, require, sha, write_new

WORK = ROOT / "local/validation/peak-1"
DESIGN = STORE / "peak_design.json"
BIND = ("scripts/peak_score.py", "tests/test_peak_score.py", "bench_harness/native_fit.py",
        "bench_harness/metrics.py", "bench_harness/route_solvers.py",
        "docs/peak-study.md", "proofs/CellLoss.lean", "scripts/peak_cells.py",
        "tests/test_peak_cells.py", "scripts/acoustic_fit.py", "tests/test_acoustic_fit.py",
        "data/phase1/conditional.json", "data/phase1/conditional_design.json")


def design():
    return {"rules": {k: sha(ROOT/k) for k in BIND}, "seeds": [301211, 301212, 301213],
            "split": "AMI-equation-1/", "inputs": ["d", "t", "f"], "target": "y"}


def windows(speakers, labels):
    """Centres are indices of the right word. Select isolated full eight-word windows."""
    last = 0
    for a, b in core.runs(speakers):
        for j in range(a + 4, b - 3):
            if j in labels and j - 4 >= last and sum(k in labels for k in range(j-3, j+4)) == 1:
                yield j
                last = j + 4


def durations(starts, energy):
    events = onsets(energy)
    active = np.flatnonzero(energy > np.quantile(energy, .2, method="lower"))
    selected = {}
    for tick in events.tolist():
        t = tick * 10000
        i = bisect_left(starts, t)
        choices = [i] if i < len(starts) else []
        if i:
            choices.append(bisect_left(starts, starts[i-1]))
        dist, j = min((abs(starts[k] - t), k) for k in choices)
        if dist <= 100000:
            frames = tick - int(active[np.searchsorted(active, tick)-1]) - 1
            selected[j] = min(selected.get(j, (100001,)), (dist, tick, frames))
    require(sorted(j for j in selected if j) == (np.flatnonzero(conditional.align(starts, events))+1).tolist(),
            "Marker assignment changed.")
    return {j: item[2] for j, item in selected.items()}


def entries(words, speakers, labels):
    prefix = Counter()
    pointer = 0
    for j in windows(speakers, labels):
        start = j - 4
        prefix.update(words[pointer:start])
        pointer = start
        t = .175 if labels[j] < 20 else .25 if labels[j] < 30 else .45
        for d in range(-3, 4):
            left = words[j+d-1]
            freq = prefix[left] / max(1, start)
            f = .0005 if freq < .001 else .005 if freq < .01 else .03
            yield (d, t, f), int(left == words[j+d])


def cells(z, catalog, group, audio):
    n, matches = Counter(), Counter()
    for k in group:
        raw, _ = measure_alignment.read_meeting(z, k, catalog.members[k], Counter())
        seq = ami_words.ordered(raw)
        markers = durations([round(r[0]*1000000) for r in seq], frame_energy(audio / (k + ".wav")))
        for row, hit in entries([r[6] for r in seq], [r[1] for r in seq], markers):
            n[row] += 1
            matches[row] += hit
    require(sum(n.values()) > 0 and sum(n.values()) % 7 == 0, "Invalid complete windows.")
    return [[*k, n[k], matches[k]] for k in sorted(n)]


def prepare(manual, audio):
    require(json.loads(DESIGN.read_bytes()) == design(), "Pilot design mismatch.")
    r = json.loads(conditional.RESULT.read_bytes())
    require(r["transcript_rule"] and r["audio_rule"], "Prior measurement failed.")
    with ami_groups.open_source(manual) as z:
        cat = ami_groups.inventory(z)
        require(json.loads(conditional.LOCK.read_bytes()) == conditional.design(cat, audio),
                "Parent inputs changed.")
        groups = sorted(cat.clusters["natural"],
                        key=lambda g: sha256(("AMI-equation-1/" + min(g)).encode()).digest())
        panels = [sum(groups[2:], ()), *groups[:2]]
        require([len(g) for g in panels] == [16, 9, 1], "Unexpected split.")
        data = {name: cells(z, cat, group, audio)
                for name, group in zip(("train", "held_A", "held_B"), panels, strict=True)}
    WORK.mkdir(exist_ok=False)
    write_new(WORK / "cells.json", data)
    with (WORK/"train.csv").open("x", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["d", "t", "f", "y"])
        for d, t, f, n, k in data["train"]:
            writer.writerow([d, t, f, k/n])
    with (WORK/"features.csv").open("x", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["d", "t", "f"])
        for rows in data.values():
            writer.writerows(row[:3] for row in rows)
    for f in ("cells.json", "train.csv", "features.csv"):
        print(f, sha(WORK / f))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "prepare"))
    parser.add_argument("manual", type=Path, nargs="?")
    parser.add_argument("audio", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "freeze":
        require(not WORK.exists(), "Pilot already prepared.")
        write_new(DESIGN, design())
    else:
        prepare(args.manual, args.audio)


if __name__ == "__main__":
    main()
