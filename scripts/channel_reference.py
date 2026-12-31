"""Independent held-group check via libsndfile and FFT-based cross-correlation."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
from xml.etree import ElementTree as ET

import numpy as np
from scipy import signal

from scripts import ami_groups
from scripts.joint_reference import assigned, close, events, rate, rows, timeline, verify


def similarity(tracks, i, start):
    x = tracks[i][start:start+480].astype(float)
    norm = np.linalg.norm(x)
    if not norm:
        return None
    best = -1.
    for k, samples in enumerate(tracks):
        if k == i:
            continue
        other = samples[max(0, start-32):start+512].astype(float)
        numer = signal.correlate(other, x, mode="valid", method="fft")
        denom = norm * np.linalg.norm(np.lib.stride_tricks.sliding_window_view(other, 480), axis=1)
        ratios = np.abs(numer[denom > 0]) / denom[denom > 0]
        if ratios.size:
            best = max(best, max(ratios))
    return None if best < 0 else float(min(1., best))


def masks(tracks, starts):
    counts = Counter()
    scores = []
    raw, screened = [], []
    for j, array in enumerate(tracks):
        frames = array[:len(array)//160*160].reshape(-1, 160)
        power = np.einsum("ij,ij->i", frames, frames, dtype=np.int64)
        ticks = events(power)
        excluded = []
        for t in ticks:
            score = similarity(tracks, j, t * 160)
            counts["onsets"] += 1
            if score is not None:
                scores.append(score)
            if score is None or score >= .60:
                excluded.append(t)
                counts["unassessable" if score is None else "shared"] += 1
            else:
                counts["isolated"] += 1
        marks = assigned(starts, ticks)
        raw.append(marks)
        screened.append(marks - assigned(starts, excluded))
    return raw, screened, counts, median(scores) if scores else None


def verify_rotation(seq, prob, roster, flags, record):
    channels = sorted(roster.values())
    verify(len(record["assignments"]) == len(channels))
    for shift, expected in enumerate(record["assignments"]):
        rotated = dict(zip(channels, flags[shift:] + flags[:shift], strict=True))
        actual = {j for j, word in enumerate(seq) if j in rotated[roster[word[1]]]}
        tab = rows(seq, prob, actual, set())
        for key, side in (("audio_only", "flagged"), ("neither", "unflagged")):
            verify(tab[key][:2] == [expected[side]["n"], expected[side]["matches"]])
            close(tab[key][2], expected[side]["expected"])
        if tab["audio_only"][0] and tab["neither"][0]:
            close(rate(tab["audio_only"]) - rate(tab["neither"]), expected["D"])
        else:
            verify(expected["D"] is None)


def check_one(z, k, roster, folder, result):
    import soundfile as sf

    seq, starts, prob = timeline(z, k, roster)
    tracks = []
    for i in sorted(roster.values()):
        samples, sr = sf.read(folder / f"{k}.Headset-{i}.wav", dtype="int16")
        verify(sr == 16000 and samples.ndim == 1)
        tracks.append(samples)
    raw, screened, counts, middle = masks(tracks, starts)
    for key in ("onsets", "shared", "unassessable", "isolated"):
        verify(counts[key] == result["overlap"][key])
    if middle is not None:
        close(middle, result["overlap"]["median_max_similarity"])
    verify_rotation(seq, prob, roster, raw, result["raw"])
    verify_rotation(seq, prob, roster, screened, result["isolated"])
    print(k, counts["onsets"], len(tracks), "assignments, both conditions", flush=True)


def main():
    import soundfile as sf

    parser = argparse.ArgumentParser()
    for field in ("manual", "tracks", "result"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    data = json.loads(args.result.read_bytes())
    print("SoundFile", sf.__version__, "libsndfile", sf.__libsndfile_version__)
    with ami_groups.open_source(args.manual) as z:
        groups = ami_groups.inventory(z).clusters["natural"]
        maps = {m.get("observation"): {a.get("nxt_agent"): int(a.get("channel")) for a in m}
                for m in ET.fromstring(z.read(ami_groups.METADATA)) if m.get("observation")[1] == "N"}
        for group in groups:
            if "EN2001a" not in group:
                k = min(group)
                check_one(z, k, maps[k], args.tracks, data["meetings"][k])


if __name__ == "__main__":
    main()
