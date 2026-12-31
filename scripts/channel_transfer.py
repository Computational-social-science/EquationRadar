"""Test whether repetition contrasts distinguish the designated AMI headset."""

import argparse
from collections import Counter
from hashlib import file_digest
import json
from math import comb, isclose
from pathlib import Path
from statistics import mean, median
import time
from xml.etree import ElementTree as ET
import wave

import numpy as np

from bench_harness import ami_words
from bench_harness.speaker_order import speaker_order
from scripts import ami_groups, conditional, headset_probe, joint_boundary, measure_alignment
from scripts.measure_speech import ROOT, STORE, peak_bytes, render, require, sha, write_new

CALIBRATION = headset_probe.MEETING
HELD_COMPONENTS = 7
SECONDS = 1800
BYTES = 4 * 1024**3
TOLERANCE = 1e-8
KINDS = ("raw", "isolated")
BOUND = (
    "scripts/channel_transfer.py", "tests/test_channel_transfer.py",
    "bench_harness/channel_overlap.py", "tests/test_channel_overlap.py",
    "docs/channel-transfer.md", "proofs/ChannelTransfer.lean",
    "data/phase1/joint_design.json", "data/phase1/headset_design.json", "data/phase1/headset.json",
)


def channel_maps(xml, members):
    """Read the annotated agent-to-track map without assuming consecutive channels."""
    roster = {}
    for meeting in ET.fromstring(xml):
        key = meeting.attrib.get("observation")
        if key not in members:
            continue
        raw = [(p.attrib.get("nxt_agent"), p.attrib.get("channel", "")) for p in meeting]
        require(key not in roster and all(c.isascii() and c.isdecimal() for _, c in raw),
                "Duplicate meeting or invalid audio channel.")
        mapping = {agent: int(channel) for agent, channel in raw}
        require(len(raw) == len(mapping) == len(set(mapping.values()))
                and set(mapping) == set(members[key]) and len(mapping) >= 2,
                "Channel mapping is not one-to-one over the speaker roster.")
        roster[key] = mapping
    require(roster.keys() == members.keys(), "Missing meeting metadata.")
    return roster


def track_path(folder, key, track):
    return folder / f"{key}.Headset-{track}.wav"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def acquisition(folder, key, channels, samples):
    missing, invalid, hashes = [], [], {}
    for index in channels:
        path = track_path(folder, key, index)
        if not path.is_file():
            missing.append(index)
            continue
        hashes[str(index)] = digest(path)
        try:
            correct = headset_probe.wave_samples(path) == samples
        except (wave.Error, RuntimeError, EOFError):
            correct = False
        if not correct:
            invalid.append(index)
    return {"missing_channels": missing, "invalid_channels": invalid, "tracks": hashes}


def split(components):
    calibration = tuple(g for g in components if CALIBRATION in g)
    require(len(calibration) == 1, "Expected one component containing the calibration meeting.")
    held = tuple(g for g in components if g != calibration[0])
    require(len(held) == HELD_COMPONENTS, "Held component count changed.")
    clean = tuple(tuple(key for key in g if key not in ami_groups.ISSUES) for g in held)
    return {"calibration": calibration[0], "held": held, "clean": clean,
            "excluded": sorted(key for g in held for key in g if key in ami_groups.ISSUES)}


def _checked_prior(catalog, audio):
    prior = conditional.design(catalog, audio)
    require(json.loads(conditional.LOCK.read_bytes()) == prior, "Prior conditional inputs changed.")
    for f in ("joint_design.json", "headset_design.json"):
        old_design = json.loads((STORE / f).read_bytes())
        require(all(sha(ROOT / p) == h for p, h in old_design["files"].items()),
                f"Prior dependencies changed for {f}.")
    return prior


def design(archive, catalog, audio, tracks):
    prior = _checked_prior(catalog, audio)
    components = catalog.clusters["natural"]
    members = {key: catalog.members[key] for group in components for key in group}
    maps = channel_maps(archive.read(ami_groups.METADATA), members)
    recordings = {}
    for key, mapping in sorted(maps.items()):
        samples = headset_probe.wave_samples(audio / f"{key}.wav")
        observed = acquisition(tracks, key, sorted(mapping.values()), samples)
        recordings[key] = {"channel_map": mapping, "samples": samples,
                           "mix_sha256": prior["audio_sha256"][key], **observed}
    calibration = recordings[CALIBRATION]
    expected = json.loads((STORE / "headset_design.json").read_bytes())
    require(calibration["channel_map"] == expected["channel_map"]
            and [h for _, h in sorted(calibration["tracks"].items(), key=lambda x: int(x[0]))]
            == expected["track_sha256"], "Calibration track recording changed or is unavailable.")
    return {"study": "AMI-channel-transfer-1", "seconds": SECONDS, "bytes": BYTES,
            "source": ami_groups.ARCHIVE, "versions": prior["versions"],
            "scope": split(components), "recordings": recordings,
            "files": {f: sha(ROOT / f) for f in BOUND}}


def assignments(masks, speakers, mapping, same):
    """Select rows from already-aligned masks using rotations of sorted mapped tracks."""
    order = {channel: i for i, channel in enumerate(sorted(mapping.values()))}
    n = len(order)
    require(masks.shape == (n, len(speakers)-1) and masks.dtype.kind == "b",
            "Unexpected aligned marker shape or type.")
    right = np.array([order[mapping[s]] for s in speakers[1:]], dtype=np.intp)
    places = np.arange(len(right))
    return [same & masks[(right + shift) % n, places] for shift in range(n)]


def score(marks, same, matches, probabilities, transcript):
    values = []
    for index, mark in enumerate(marks):
        counts = headset_probe.comparison(same, mark, transcript, matches, probabilities,
                                          joint_boundary.CELLS)
        summary = headset_probe.marker_summary(counts)
        values.append({"rotation": index, "flagged": summary["flagged"],
                       "unflagged": summary["unflagged"], "D": summary["adjusted_difference_per_10000"]})
    scores = [x["D"] for x in values]
    result = {"assignments": values, "A": None, "W": None}
    if all(x is not None for x in scores):
        own, *rotations = scores
        result.update(A=own-mean(rotations), W=own-max(rotations))
    return result


def _summary(values, components):
    groups = []
    for component in components:
        supported = {key: values[key] for key in component if values.get(key) is not None}
        groups.append({"meetings": list(component), "supported": supported,
                       "mean": mean(supported.values()) if supported else None})
    means = [g["mean"] for g in groups if g["mean"] is not None]
    positive = sum(x > TOLERANCE for x in means)
    negative = sum(x < -TOLERANCE for x in means)
    n_groups = len(means)
    n_supported = sum(len(g["supported"]) for g in groups)
    n_scheduled = sum(map(len, components))
    complete = n_groups == HELD_COMPONENTS and n_supported == n_scheduled
    p = sum(comb(n_groups, k) for k in range(positive, n_groups + 1))/2**n_groups if complete else None
    return {"median": median(means) if means else None, "positive": positive, "negative": negative,
            "ties": n_groups-positive-negative, "p": p, "complete": complete,
            "n_groups": n_groups, "n_scheduled": n_scheduled, "n_supported": n_supported, "groups": groups}


def summarize(meetings, components, kind):
    result = {outcome: _summary({k: m[kind][outcome] for k, m in meetings.items()
                                 if m.get(kind) is not None}, components)
              for outcome in ("A", "W")}
    return {"complete": all(r["complete"] for r in result.values()), **result}


def measure_meeting(archive, key, recording, tracks):
    from bench_harness.channel_overlap import assess

    result = {field: recording[field] for field in ("missing_channels", "invalid_channels", "channel_map")}
    if recording["missing_channels"] or recording["invalid_channels"]:
        status = "missing_tracks" if not recording["invalid_channels"] else "invalid_tracks"
        return {"status": status, **result, "eligible_pairs": None, "overlap": None,
                "raw": None, "isolated": None}
    mapping = recording["channel_map"]
    entries, _ = measure_alignment.read_meeting(archive, key, sorted(mapping), Counter())
    seq = ami_words.ordered(entries)
    speakers = [x[1] for x in seq]
    words = [x[6] for x in seq]
    starts = [round(x[0]*1000000) for x in seq]
    require(0 <= starts[0] <= starts[-1] < (recording["samples"]//160)*10000,
            "Word timeline exceeds complete WAV frames.")
    same = np.array([a == b for a, b in zip(speakers, speakers[1:])])
    matches = np.array([a == b for a, b in zip(words, words[1:])])
    transcript = same & np.array([a[4] != b[4] for a, b in zip(seq, seq[1:])])
    probabilities = speaker_order(words, speakers).probabilities
    paths = [track_path(tracks, key, i) for i in sorted(mapping.values())]
    raw, isolated, overlap = assess(paths, starts)
    result.update(status="measured", eligible_pairs=int(same.sum()), overlap=overlap)
    for kind, masks in zip(KINDS, (raw, isolated), strict=True):
        result[kind] = score(assignments(masks, speakers, mapping, same), same,
                             matches, probabilities, transcript)
    return result


def verify_calibration(record, previous):
    require(record["eligible_pairs"] == previous["eligible_pairs"], "Calibration eligible count changed.")
    expected = [previous["markers"]["own"], *previous["markers"]["rotations"]]
    for row, old in zip(record["raw"]["assignments"], expected, strict=True):
        require(isclose(row["D"], old["adjusted_difference_per_10000"], abs_tol=TOLERANCE, rel_tol=0),
                "Calibration contrast changed.")
        for side in ("flagged", "unflagged"):
            a, b = row[side], old[side]
            require((a["n"], a["matches"]) == (b["n"], b["matches"])
                    and isclose(a["expected"], b["expected"], abs_tol=TOLERANCE, rel_tol=0),
                    "Calibration pair records changed.")


def measure(archive, spec, tracks, lock, start):
    meetings = {}
    previous = json.loads((STORE / "headset.json").read_bytes())
    require(previous["design"] == sha(STORE / "headset_design.json"), "Calibration seal changed.")
    for key, recording in spec["recordings"].items():
        meetings[key] = measure_meeting(archive, key, recording, tracks)
        if key == CALIBRATION:
            verify_calibration(meetings[key], previous)
        require(time.monotonic() - start < SECONDS and 0 < peak_bytes() < BYTES,
                "Execution budget exceeded.")
        print(key, meetings[key]["status"], flush=True)
    scope = spec["scope"]
    panels = {kind: {"all": summarize(meetings, scope["held"], kind),
                     "clean": summarize(meetings, scope["clean"], kind)} for kind in KINDS}
    return {"design": sha(lock), "scope": scope, "calibration_reproduced": True,
            "meetings": meetings, "panels": panels}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "write", "check"))
    for name in ("manual", "audio", "tracks", "lock", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.action != "check":
        require(not args.output.exists(), "Existing result.")
    start = time.monotonic()
    with ami_groups.open_source(args.manual) as archive:
        spec = design(archive, ami_groups.inventory(archive), args.audio, args.tracks)
        if args.action == "freeze":
            require(time.monotonic() - start < SECONDS and 0 < peak_bytes() < BYTES,
                    "Execution budget exceeded.")
            write_new(args.lock, spec)
            print("Design", sha(args.lock))
            return
        require(json.loads(args.lock.read_bytes()) == json.loads(render(spec)), "Design or input drift.")
        result = measure(archive, spec, args.tracks, args.lock, start)
    if args.action == "write":
        write_new(args.output, result)
    else:
        require(render(result).encode("utf8") == args.output.read_bytes(), "Replay differs.")
    print("Aggregate", sha(args.output), "seconds", round(time.monotonic() - start, 2), "peak", peak_bytes())


if __name__ == "__main__":
    main()
