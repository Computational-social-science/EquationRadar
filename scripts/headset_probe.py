"""One-meeting descriptive check of assigned headsets against cyclic mismatches."""

import argparse
from collections import Counter
import json
from math import fsum, isclose
from pathlib import Path
import time
from xml.etree import ElementTree as ET
import wave

import numpy as np

from bench_harness import ami_words
from bench_harness.ami_energy import frame_energy, onsets
from bench_harness.speaker_order import speaker_order
from scripts import ami_groups, conditional, joint_boundary, measure_alignment
from scripts.measure_speech import ROOT, STORE, peak_bytes, render, require, sha, write_new

MEETING = "EN2001a"
CHANNELS = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
JOINT_LOCK = STORE / "joint_design.json"
BOUND = ("scripts/headset_prefix.py", "scripts/headset_probe.py", "tests/test_headset_probe.py",
         "docs/joint-boundary.md", "proofs/JointBoundary.lean", "data/phase1/joint_design.json")


def channel_map(xml):
    found = [m for m in ET.fromstring(xml) if m.attrib.get("observation") == MEETING]
    require(len(found) == 1 and len(found[0]) == len(CHANNELS), "Wrong channel roster.")
    raw = {p.attrib.get("nxt_agent"): p.attrib.get("channel") for p in found[0]}
    require(raw == {k: str(v) for k, v in CHANNELS.items()}, "Unexpected AMI channel mapping.")
    return {k: int(v) for k, v in raw.items()}


def wave_samples(path):
    with wave.open(str(path), "rb") as stream:
        require((stream.getnchannels(), stream.getframerate(), stream.getsampwidth(),
                 stream.getcomptype()) == (1, 16000, 2, "NONE"), "Expected mono 16 kHz PCM16.")
        require(stream.getnframes() >= 160, "WAV contains no complete 10 ms frame.")
        return stream.getnframes()


def wave_paths(audio, headsets):
    return audio / f"{MEETING}.wav", tuple(headsets / f"{MEETING}.Headset-{i}.wav"
                                           for i in range(len(CHANNELS)))


def _design(archive, mix, tracks):
    mapping = channel_map(archive.read(ami_groups.METADATA))
    prior = json.loads(conditional.LOCK.read_bytes())
    pcm = wave_samples(mix)
    require(all(wave_samples(path) == pcm for path in tracks), "Channel lengths differ.")
    require(sha(mix) == prior["audio_sha256"][MEETING], "Mixed audio differs from the sealed input.")
    require(measure_alignment.design() == json.loads(measure_alignment.SEAL.read_bytes())
            and all(sha(ROOT / p) == digest for p, digest in prior["files"].items()),
            "Prior timing rules changed.")
    joint = json.loads(JOINT_LOCK.read_bytes())
    require(all(sha(ROOT / p) == digest for p, digest in joint["files"].items()),
            "Four-way design changed.")
    return {"meeting": MEETING, "channel_map": mapping, "samples": pcm, "sample_rate": 16000,
            "source": ami_groups.ARCHIVE, "track_archive": "https://openslr.org/16/",
            "mix_sha256": prior["audio_sha256"][MEETING],
            "track_sha256": [sha(path) for path in tracks],
            "seconds": joint_boundary.LIMIT_SECONDS, "bytes": joint_boundary.LIMIT_BYTES,
            "assignments": list(range(len(tracks))), "files": {p: sha(ROOT / p) for p in BOUND}}


def aligned_assignments(starts, speakers, frames, mapping):
    """Align to all starts, then select a track using the right word's speaker."""
    n = len(mapping)
    require(len(starts) == len(speakers) and len(frames) == n and len(starts) > 1
            and set(speakers) <= mapping.keys() and set(mapping.values()) == set(range(n))
            and all(a <= b for a, b in zip(starts, starts[1:])), "Invalid timing or roster.")
    right = np.array([mapping[s] for s in speakers[1:]])
    places = np.arange(len(right))
    independent = np.stack([conditional.align(starts, ticks) for ticks in frames])
    same = np.array([a == b for a, b in zip(speakers, speakers[1:])])
    return [same & independent[(right + shift) % n, places] for shift in range(n)]


def comparison(same, left, right, matches, probability, names):
    codes = joint_boundary.partition(same, left, right)
    counts, _ = joint_boundary.count_cells(matches[None, :], probability, codes)
    counts = dict(zip(names, counts.values(), strict=True))
    require(sum(row["n"] for row in counts.values()) == int(same.sum())
            and sum(row["matches"] for row in counts.values()) == int(matches[same].sum())
            and isclose(fsum(row["expected"] for row in counts.values()),
                        fsum(np.asarray(probability)[same]), rel_tol=0, abs_tol=1e-8),
            "Partition totals disagree.")
    return counts


def marker_summary(cells):
    """Use the first of the two masks from an ordered four-cell comparison."""
    rows = tuple(cells.values())
    side = {}
    for name, indices in (("flagged", (1, 3)), ("unflagged", (0, 2))):
        side[name] = {k: sum(rows[i][k] for i in indices) for k in ("n", "matches", "expected")}
    flagged, unflagged = side["flagged"], side["unflagged"]
    if flagged["n"] and unflagged["n"]:
        rate = (flagged["matches"] - flagged["expected"]) / flagged["n"]
        baseline = (unflagged["matches"] - unflagged["expected"]) / unflagged["n"]
        side["adjusted_difference_per_10000"] = 10000 * (rate - baseline)
    else:
        side["adjusted_difference_per_10000"] = None
    return side


def _measure(archive, spec, mix, tracks):
    start = time.monotonic()
    catalog = ami_groups.inventory(archive)
    seq, _ = measure_alignment.read_meeting(archive, MEETING, catalog.members[MEETING], Counter())
    seq = ami_words.ordered(seq)
    words = [w[6] for w in seq]
    speakers = [w[1] for w in seq]
    starts = [round(w[0] * 1000000) for w in seq]
    require(0 <= starts[0] <= starts[-1] < (spec["samples"] // 160) * 10000,
            "Word timeline extends outside complete WAV frames.")
    same = np.array([a == b for a, b in zip(speakers, speakers[1:])])
    matches = np.array([a == b for a, b in zip(words, words[1:])])
    probability = speaker_order(words, speakers).probabilities
    flags = conditional.markers(seq, mix, Counter())
    frames = [onsets(frame_energy(path)) for path in tracks]
    assignments = aligned_assignments(starts, speakers, frames, spec["channel_map"])
    panels = {"mix_transcript": comparison(same, flags["audio"], flags["transcript"], matches,
                                          probability, joint_boundary.CELLS)}
    markers = {"mix": marker_summary(panels["mix_transcript"])}
    rotations = []
    marker_rotations = []
    for shift, individual in enumerate(assignments):
        cells = {
            "transcript": comparison(same, individual, flags["transcript"], matches, probability,
                                     joint_boundary.CELLS),
            "mix": comparison(same, individual, flags["audio"], matches, probability,
                              ("neither", "headset_only", "mix_only", "both")),
        }
        summary = marker_summary(cells["transcript"])
        mirror = marker_summary(cells["mix"])
        require(all(summary[k]["n"] == mirror[k]["n"]
                    and summary[k]["matches"] == mirror[k]["matches"]
                    and isclose(summary[k]["expected"], mirror[k]["expected"], rel_tol=0,
                                abs_tol=1e-8) for k in ("flagged", "unflagged")),
                "Headset marginals disagree across comparators.")
        if shift == 0:
            panels["own"] = cells
            markers["own"] = summary
        else:
            rotations.append({"rotation": shift, **cells})
            marker_rotations.append({"rotation": shift, **summary})
    panels["rotations"] = rotations
    markers["rotations"] = marker_rotations
    require(time.monotonic() - start < spec["seconds"] and 0 < peak_bytes() < spec["bytes"],
            "Execution budget exceeded.")
    return {"meeting": MEETING, "panels": panels, "markers": markers,
            "track_onsets": [len(f) for f in frames], "eligible_pairs": int(same.sum())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "write", "check"))
    parser.add_argument("manual", type=Path)
    parser.add_argument("audio", type=Path)
    parser.add_argument("headsets", type=Path)
    parser.add_argument("lock", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action != "check":
        require(not args.output.exists(), "Existing result.")
    mix, tracks = wave_paths(args.audio, args.headsets)
    with ami_groups.open_source(args.manual) as archive:
        spec = _design(archive, mix, tracks)
        if args.action == "freeze":
            write_new(args.lock, spec)
            print("Design", sha(args.lock))
            return
        require(json.loads(args.lock.read_bytes()) == spec, "Headset design or input drift.")
        record = {"design": sha(args.lock), **_measure(archive, spec, mix, tracks)}
    if args.action == "write":
        write_new(args.output, record)
    else:
        require(render(record).encode("utf8") == args.output.read_bytes(), "Replay differs.")
    print("Aggregate", sha(args.output))


if __name__ == "__main__":
    main()
