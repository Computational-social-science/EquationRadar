"""Full-order Monte Carlo calibration and a separate waveform-based marker."""

import argparse
from bisect import bisect_left
from collections import Counter
import json
from pathlib import Path
import platform
import time

import numpy as np
import scipy
from scipy.stats import beta

from bench_harness import ami_words, local_alignment as core
from bench_harness.ami_energy import frame_energy, onsets
from bench_harness.m2_sampler import draw
from bench_harness.speaker_order import speaker_order
from scripts import ami_groups, measure_alignment as original
from scripts.measure_speech import ROOT, STORE, peak_bytes, render, require, sha, write_new

REPS = 1999
SEED = 2026123101
LOCK = STORE / "conditional_design.json"
RESULT = STORE / "conditional.json"
FILES = ("bench_harness/m2_sampler.py", "bench_harness/ami_energy.py", "scripts/conditional.py",
         "tests/test_conditional.py", "tests/test_m2_sampler.py", "tests/test_ami_energy.py",
         "proofs/ConditionalDraw.lean", "proofs/FramePower.lean", "docs/conditional.md",
         "data/phase1/alignment.json", "data/phase1/alignment_design.json")
MIRROR = "https://huggingface.co/datasets/ggfox00000/dia-AMICorpus-all/resolve/"
REV = "a249db53de253a3a0a864c93a51d613159dfec7c"


def design(catalog, audio):
    versions = [platform.python_version(), np.__version__, scipy.__version__]
    require(versions == ["3.11.11", "2.2.6", "1.15.3"], "Pinned Python, NumPy and SciPy required.")
    require(original.design() == json.loads(original.SEAL.read_bytes()), "Original design changed.")
    wav = {k: sha(audio / (k + ".wav")) for g in catalog.clusters["natural"] for k in g}
    return {"versions": versions, "draws": REPS, "entropy": SEED, "source": ami_groups.ARCHIVE,
            "waveform_template": MIRROR + REV + "/amicorpus/{k}/audio/{k}.Mix-Headset.wav",
            "audio_sha256": wav, "files": {f: sha(ROOT / f) for f in FILES}}


def align(starts, frames):
    """Match to the nearest start before any filtering. Ties go to the first index."""
    mask = np.zeros(len(starts), dtype=bool)
    for frame in frames:
        tick = 10000 * int(frame)
        right = bisect_left(starts, tick)
        candidates = []
        if right:
            candidates.append(bisect_left(starts, starts[right - 1]))
        if right < len(starts):
            candidates.append(right)
        i = min(candidates, key=lambda j: (abs(starts[j] - tick), j))
        if abs(starts[i] - tick) <= 100000:
            mask[i] = True
    return mask[1:]


def markers(seq, path, info):
    same = np.array([a[1] == b[1] for a, b in zip(seq, seq[1:])])
    text = same & np.array([a[4] != b[4] for a, b in zip(seq, seq[1:])])
    flags = {"transcript": text}
    if path is None:
        return flags
    starts = [round(x[0] * 1000000) for x in seq]
    power = frame_energy(path)
    require(0 <= starts[0] <= starts[-1] < len(power) * 10000, "Time axis outside audio.")
    events = onsets(power)
    info["frames"] += len(power)
    info["events"] += len(events)
    info["same_speaker_pairs"] += int(same.sum())
    for key, ticks in (("audio", events), ("delayed", events + 100),
                       ("short", onsets(power, quiet=10)), ("long", onsets(power, quiet=20))):
        flags[key] = same & align(starts, ticks)
    info["shared"] += int((text & flags["audio"]).sum())
    info["delayed_shared"] += int((text & flags["delayed"]).sum())
    return flags


def matrix(speakers, marks):
    """Every row of coefficients acts on real pair slots within mixed runs."""
    weights = np.zeros((len(marks), 7))
    total = 0.0
    mixed = 0
    for a, b in core.runs(speakers):
        segment = marks[a:b-1]
        n = len(segment)
        s = int(segment.sum())
        if 0 < s < n:
            mixed += 1
            total += s * (n - s) / n
            centered = segment - s / n
            for j, shift in enumerate(core.OFFSETS):
                weights[a:b-1, j] = np.roll(centered, shift)
    return weights * (10000 / total) if total else None, mixed


def validate_draw(ids, speakers, sample):
    def signature(row):
        first = {}
        for i, x in enumerate(row):
            first.setdefault(x, i)
        return first, Counter(zip(speakers, row, strict=True))
    require(signature(ids) == signature(sample), "Sample violates conditioning.")


def one_record(words, speakers, masks, seed, counts, reps=REPS):
    ids = dict.fromkeys(words)
    ids.update({w: i for i, w in enumerate(ids)})
    obs = np.array([ids[w] for w in words], dtype=np.int32)
    prob = speaker_order(words, speakers).probabilities
    sims = draw(words, speakers, reps, seed)
    for i in (0, reps - 1):
        validate_draw(obs, speakers, sims[i])
    matches = np.vstack((obs[1:] == obs[:-1], sims[:, 1:] == sims[:, :-1]))
    result = {}
    for key, mask in masks.items():
        weights, mixed = matrix(speakers, mask)
        counts[key]["flags"] += int(mask.sum())
        counts[key]["repeats"] += int(matches[0, mask].sum())
        counts[key]["mixed_runs"] += mixed
        if weights is None:
            counts[key]["unsupported"] += 1
            result[key] = None
            continue
        relevant = np.flatnonzero(weights[:, 3])
        compact = weights[relevant]
        scores = matches[:, relevant].astype(float) @ compact - np.asarray(prob)[relevant] @ compact
        # Independent scalar measurement of the observation and the first random order.
        units = np.r_[0, mask.cumsum()].tolist()
        for i, row in enumerate((obs, sims[0])):
            _, sums = core.measure(row.tolist(), speakers, units, prob)
            reference = [10000 * sums[f"shift_{j}"] / sums["weight"] for j in core.OFFSETS]
            require(np.allclose(scores[i], reference, atol=1e-8, rtol=0), "Vector score disagrees.")
        result[key] = scores
    return result


def upper(count, n):
    """One-sided exact 95% upper limit on the simulated exceedance probability."""
    return 1.0 if count == n else float(beta.ppf(0.95, count + 1, n - count))


def tail(samples, threshold):
    n = len(samples)
    b = int(np.count_nonzero(samples >= threshold - 1e-8))
    return {"exceedances": b, "p": (b + 1) / (n + 1), "upper95": upper(b, n)}


def summarize(groups):
    if any(not g or any(x is None for x in g) for g in groups):
        return {"supported": False, "passed": False}
    means = np.stack([np.mean(g, axis=0) for g in groups])
    overall = np.median(means, axis=0)
    obs, sims = overall[0], overall[1:]
    positive = (means[:, :, 3] > 1e-8).sum(axis=0)
    peak = tail(sims.max(axis=1), obs[3])
    return {"supported": True, "observed": obs.tolist(), "n_groups": len(groups),
            "positive": int(positive[0]), "group_values": sorted(means[:, 0, 3].tolist()),
            "zero": tail(sims[:, 3], obs[3]), "max7": peak,
            "positive_tail": tail(positive[1:], positive[0]),
            "null_sign_mean": float(np.mean(positive[1:])),
            "null_q025_q50_q975": np.quantile(sims, [.025, .5, .975], axis=0).tolist(),
            "passed": bool(obs[3] > 0 and obs[3] >= max(obs) - 1e-8 and peak["upper95"] < .05
                           and peak["p"] <= .05)}


def panel(source, catalog, name, audio, start):
    records = {}
    info = Counter()
    counts = {k: Counter() for k in ("transcript", "audio", "short", "long", "delayed")}
    blocks = catalog.clusters[name]
    for k in sorted(key for block in blocks for key in block):
        seq, _ = original.read_meeting(source, k, catalog.members[k], Counter())
        seq = ami_words.ordered(seq)
        path = audio / (k + ".wav") if name == "natural" else None
        masks = markers(seq, path, info)
        seed = [SEED, *k.encode("ascii")]
        records[k] = one_record([x[6] for x in seq], [x[1] for x in seq], masks, seed, counts)
        require(time.monotonic() - start < 1800 and 0 < peak_bytes() < 4 * 1024**3,
                "Execution budget exceeded.")
        if len(records) % 10 == 1:
            print(name, len(records), round(time.monotonic() - start, 2), flush=True)
    out = {"timing": dict(info)}
    for key in next(iter(records.values())):
        full = [[records[k][key] for k in g] for g in blocks]
        clean = [[records[k][key] for k in g if k not in ami_groups.ISSUES] for g in blocks]
        out[key] = {"counts": dict(counts[key]), "all": summarize(full), "clean": summarize(clean)}
    earlier = json.loads(original.RESULT.read_bytes())[name]
    text = out["transcript"]
    require(np.allclose(text["all"]["observed"], earlier["word"]["offsets"], atol=1e-8, rtol=0),
            "Frozen offsets changed.")
    for subset, old in (("all", "word"), ("clean", "omit_issues")):
        require(np.allclose(text[subset]["group_values"], earlier[old]["primary"]["means"],
                            atol=1e-8, rtol=0), "Component means differ from archived values.")
    return out


def passes(result):
    return all(result[set_name]["passed"] for set_name in ("all", "clean"))


def measure(source, catalog, audio):
    start = time.monotonic()
    output = {"design": sha(LOCK), "draws": REPS}
    for name in ami_groups.PANELS:
        output[name] = panel(source, catalog, name, audio, start)
    natural = output["natural"]
    output["transcript_rule"] = all(passes(output[p]["transcript"]) for p in ami_groups.PANELS)
    output["audio_rule"] = passes(natural["audio"])
    print("Seconds", time.monotonic() - start, "peak", peak_bytes())
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "write", "check"))
    parser.add_argument("manual", type=Path)
    parser.add_argument("audio", type=Path)
    args = parser.parse_args()
    with ami_groups.open_source(args.manual) as z:
        catalog = ami_groups.inventory(z)
        spec = design(catalog, args.audio)
        if args.action == "freeze":
            require(not RESULT.exists(), "Existing result.")
            write_new(LOCK, spec)
            print(sha(LOCK))
            return
        require(json.loads(LOCK.read_bytes()) == spec, "Source or design drift.")
        if args.action == "write":
            require(not RESULT.exists(), "Existing result.")
            write_new(RESULT, measure(z, catalog, args.audio))
        else:
            replay = measure(z, catalog, args.audio)
            require(render(replay).encode() == RESULT.read_bytes(), "Replay differs.")
    print("Aggregate", sha(RESULT))


if __name__ == "__main__":
    main()
