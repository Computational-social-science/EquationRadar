"""Classify acoustic and transcript markers over identical eligible AMI pairs."""

import argparse
from collections import Counter
from dataclasses import dataclass
import json
from math import fsum
from pathlib import Path
import time

import numpy as np

from bench_harness import ami_words
from bench_harness.m2_sampler import draw
from bench_harness.speaker_order import speaker_order
from scripts import ami_groups, conditional, measure_alignment
from scripts.measure_speech import ROOT, peak_bytes, render, require, sha, write_new

CELLS = ("neither", "audio_only", "transcript_only", "both")
CONTRASTS = {"audio_only": (1, 0), "transcript_only": (2, 0), "paired": (1, 2), "both": (3, 0)}
GROUPS = 8
LIMIT_SECONDS = 900
LIMIT_BYTES = 4 * 1024 ** 3
BOUND = (
    "scripts/joint_boundary.py", "tests/test_joint_boundary.py",
    "docs/joint-boundary.md", "proofs/JointBoundary.lean",
    "scripts/joint_reference.py", "tests/test_joint_reference.py",
    "data/phase1/conditional_design.json", "data/phase1/conditional.json",
)


@dataclass(frozen=True)
class Recording:
    counts: dict
    adjusted: np.ndarray


def _design(catalog, audio):
    prior = conditional.design(catalog, audio)
    require(prior == json.loads(conditional.LOCK.read_bytes()), "Prior conditional inputs changed.")
    return {"study": "AMI-joint-1", "draws": conditional.REPS, "entropy": conditional.SEED,
            "seconds": LIMIT_SECONDS, "bytes": LIMIT_BYTES, "cells": list(CELLS),
            "files": {f: sha(ROOT / f) for f in BOUND}}


def design(manual, audio):
    with ami_groups.open_source(manual) as archive:
        return _design(ami_groups.inventory(archive), audio)


def partition(same, audio, transcript):
    same, audio, transcript = (np.asarray(x) for x in (same, audio, transcript))
    require(same.ndim == 1 and same.shape == audio.shape == transcript.shape
            and all(x.dtype.kind == "b" for x in (same, audio, transcript)), "Invalid pair masks.")
    codes = audio.astype(np.int8) + 2 * transcript.astype(np.int8)
    codes[~same] = -1
    return codes


def count_cells(matches, probability, codes):
    matches, probability, codes = map(np.asarray, (matches, probability, codes))
    require(matches.ndim == 2 and matches.shape[0] >= 1 and codes.ndim == 1
            and matches.shape[1:] == probability.shape == codes.shape
            and matches.dtype.kind == "b" and codes.dtype.kind == "i"
            and np.all((-1 <= codes) & (codes <= 3))
            and np.all((0 <= probability) & (probability <= 1)), "Invalid pair observations.")
    counts = {}
    adjusted = np.full((len(matches), len(CELLS)), np.nan)
    for i, key in enumerate(CELLS):
        places = codes == i
        n = int(places.sum())
        expectation = fsum(probability[places])
        repeats = np.count_nonzero(matches[:, places], axis=1)
        counts[key] = {"n": n, "matches": int(repeats[0]), "expected": expectation}
        if n:
            adjusted[:, i] = (repeats - expectation) * (10000 / n)
    return counts, adjusted


def _pairs(seq):
    speakers = [x[1] for x in seq]
    codes = dict.fromkeys(row[6] for row in seq)
    codes.update({word: i for i, word in enumerate(codes)})
    ids = [codes[row[6]] for row in seq]
    same = np.array([a == b for a, b in zip(speakers, speakers[1:])], dtype=bool)
    return ids, speakers, same


def record(seq, path, seed, reps=conditional.REPS):
    ids, speakers, same = _pairs(seq)
    probability = speaker_order(ids, speakers).probabilities
    masks = conditional.markers(seq, path, Counter())
    sims = draw(ids, speakers, reps, seed)
    for row in (sims[0], sims[-1]):
        conditional.validate_draw(ids, speakers, row)
    obs = np.asarray(ids)
    matches = np.vstack((obs[:-1] == obs[1:], sims[:, :-1] == sims[:, 1:]))
    del sims
    output = {}
    for key, marker in (("observed", "audio"), ("delayed", "delayed")):
        codes = partition(same, masks[marker], masks["transcript"])
        counts, adjusted = count_cells(matches, probability, codes)
        require(sum(x["n"] for x in counts.values()) == int(same.sum()), "Pair support changed.")
        require(sum(x["matches"] for x in counts.values()) == int(matches[0, same].sum()),
                "Pair matches changed.")
        output[key] = Recording(counts, adjusted)
    return output


def aggregate_counts(records):
    return {key: {"n": sum(r.counts[key]["n"] for r in records),
                  "matches": sum(r.counts[key]["matches"] for r in records),
                  "expected": fsum(r.counts[key]["expected"] for r in records)}
            for key in CELLS}


def summarize_contrast(groups, name, expected_groups=GROUPS):
    left, right = CONTRASTS[name]
    means = []
    meeting_count = []
    for group in groups:
        scores = [r.adjusted[:, left] - r.adjusted[:, right] for r in group
                  if r.counts[CELLS[left]]["n"] and r.counts[CELLS[right]]["n"]]
        meeting_count.append(len(scores))
        if scores:
            means.append(np.mean(scores, axis=0))
    result = {"supported": len(means) == expected_groups, "n_groups": len(means),
              "n_meetings": sum(meeting_count), "group_meetings": meeting_count,
              "observed": None, "positive": 0, "negative": 0, "group_values": [],
              "loo_min": None, "loo_max": None, "tail": None}
    if means:
        rows = np.stack(means)
        overall = np.median(rows, axis=0)
        obs = float(overall[0])
        result.update(observed=obs, group_values=rows[:, 0].tolist(),
                      positive=int(np.count_nonzero(rows[:, 0] > 1e-8)),
                      negative=int(np.count_nonzero(rows[:, 0] < -1e-8)))
        if len(means) > 1:
            dropped = [float(np.median(np.delete(rows[:, 0], i))) for i in range(len(means))]
            result.update(loo_min=min(dropped), loo_max=max(dropped))
        if result["supported"] and name != "both":
            samples = overall[1:]
            result["tail"] = (conditional.tail(np.abs(samples), abs(obs)) if name == "paired"
                              else conditional.tail(samples, obs))
    return result


def summarize(groups):
    return {"counts": aggregate_counts([r for group in groups for r in group]),
            "groups": [{"n_meetings": len(g), "counts": aggregate_counts(g)} for g in groups],
            "contrasts": {key: summarize_contrast(groups, key) for key in CONTRASTS}}


def _verify_totals(panels):
    prior = json.loads(conditional.RESULT.read_bytes())["natural"]
    for key, earlier, shared in (("observed", "audio", "shared"),
                                 ("delayed", "delayed", "delayed_shared")):
        counts = panels[key]["all"]["counts"]
        require(sum(row["n"] for row in counts.values()) == prior["timing"]["same_speaker_pairs"]
                and counts["both"]["n"] == prior["timing"][shared], "Prior pair counts disagree.")
        _verify_marker(counts, "audio_only", prior[earlier]["counts"])
        _verify_marker(counts, "transcript_only", prior["transcript"]["counts"])


def _verify_marker(counts, key, prior):
    require(counts[key]["n"] + counts["both"]["n"] == prior["flags"]
            and counts[key]["matches"] + counts["both"]["matches"] == prior["repeats"],
            "Prior marker counts or repeat totals disagree.")


def _measure(archive, catalog, audio, lock):
    start = time.monotonic()
    components = catalog.clusters["natural"]
    records = {}
    for meeting in sorted(k for g in components for k in g):
        seq, _ = measure_alignment.read_meeting(archive, meeting, catalog.members[meeting], Counter())
        seed = [conditional.SEED, *meeting.encode("ascii")]
        records[meeting] = record(ami_words.ordered(seq), audio / (meeting + ".wav"), seed)
        require(time.monotonic() - start < LIMIT_SECONDS and 0 < peak_bytes() < LIMIT_BYTES,
                "Execution budget exceeded.")
        if len(records) % 10 == 1:
            print("Natural meetings", len(records), round(time.monotonic() - start, 2), flush=True)
    panels = {}
    for key in ("observed", "delayed"):
        panels[key] = {
            "all": summarize([[records[k][key] for k in g] for g in components]),
            "clean": summarize([[records[k][key] for k in g if k not in ami_groups.ISSUES]
                                for g in components]),
        }
    _verify_totals(panels)
    print("Seconds", round(time.monotonic() - start, 2), "peak", peak_bytes(), flush=True)
    return {"design": sha(lock), "draws": conditional.REPS, "cells": list(CELLS), "panels": panels}


def _require_design(lock, spec):
    require(json.loads(lock.read_bytes()) == spec, "Source or design drift.")


def measure(manual, audio, lock):
    with ami_groups.open_source(manual) as archive:
        catalog = ami_groups.inventory(archive)
        _require_design(lock, _design(catalog, audio))
        return _measure(archive, catalog, audio, lock)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "write", "check"))
    parser.add_argument("manual", type=Path)
    parser.add_argument("audio", type=Path)
    parser.add_argument("lock", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action != "check":
        require(not args.output.exists(), "Existing result.")
    if args.action == "freeze":
        write_new(args.lock, design(args.manual, args.audio))
        print("Design", sha(args.lock))
        return
    result = measure(args.manual, args.audio, args.lock)
    if args.action == "write":
        write_new(args.output, result)
    else:
        require(render(result).encode("utf8") == args.output.read_bytes(), "Replay differs.")
    print("Aggregate", sha(args.output))


if __name__ == "__main__":
    main()
