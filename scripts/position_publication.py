"""Offline speaker and word-position evidence. Never reconstruct missing rows."""

from __future__ import annotations

import hashlib
import json
import math

SPEAKER_SHA = "fb3ce5230410406d260a5b8a5b2d381800cbcee348cae2faca4c14d257a93eb8"
SETS = ("first", "reserved")


def checked(path, expected):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError(f"Reviewed release differs for {path.name}.")
    return content


def artifact(root, name, expected):
    return json.loads(checked(root / "data/phase1" / name, expected))


def verify_manifest(root, name, expected):
    seal = artifact(root, name, expected)
    for path, digest in seal["files_sha256"].items():
        checked(root / path, digest)
    return seal


def ensure(ok):
    if not ok:
        raise ValueError("Inconsistent recording or position evidence.")


def agrees(x, y):
    ensure(math.isclose(x, y, abs_tol=1e-8, rel_tol=1e-12))


def speaker_input(root, baseline):
    result = artifact(root, "speaker.json", SPEAKER_SHA)
    support = artifact(root, "speaker_support.json", result["support_sha256"])
    design = verify_manifest(root, "speaker_design.json", result["design_sha256"])
    ensure(design["study"] == result["study"] == support["study"] == "Z1-H.speaker"
           and result["strict_status"] == "stopped_reversed_mark"
           and support["design_sha256"] == result["design_sha256"]
           and set(result["sets"]) == set(support["sets"]) == set(SETS))
    for key in SETS:
        group = result["sets"][key]
        one, prior = group["lags"]["1"], baseline[key]["lags"]["1"]
        bins, n = group["position_bins"], one["opportunities"]
        ensure(group["recording_count"] == baseline[key]["recording_count"]
               and group["word_count"] == baseline[key]["word_count"]
               and n == prior["opportunities"] == sum(b["pairs"] for b in bins)
               and one["observed_count"] == prior["observed_count"] == sum(b["matches"] for b in bins)
               and len(bins) == 10)
        for i, b in enumerate(bins, 1):
            ensure(b["bin"] == i and b["recordings"] == group["recording_count"]
                   and 0 <= b["matches"] <= b["pairs"] and 0 <= b["tier_crossing_fraction"] <= 1)
        delta = 10_000 * (one["observed_count"] - one["m2_expected_count"]) / n
        agrees(delta, one["deviation_vs_m2_per_10000"])
        agrees(delta - prior["deviation_vs_m1_per_10000"],
               group["paired_shift"]["deviation_m2_minus_m1_per_10000"])
        variation = support["sets"][key]
        for rule in ("tier", "segment"):
            limits = group["contributions_per_10000"][rule]
            for end in (0, 1):
                agrees(limits["within_unit"][end] + limits["across"][1-end], delta)
                agrees(limits["across_units_same_speaker"][end] + limits["across_speakers"][end],
                       limits["across"][end])
            for side in ("within", "across"):
                stats = variation[rule][side]
                ensure(0 <= stats["movable_pairs"] <= stats["pairs"] <= n
                       and stats["sufficient"] == (min(stats["increase"], stats["decrease"]) >= 2))
        adequate = all(variation[r][s]["sufficient"] for r in ("tier", "segment")
                       for s in ("within", "across"))
        ensure(variation["sufficient"] == adequate
               and adequate == (group["decision"] != "insufficient_variation"))
    return result["sets"], support["sets"]


def speaker_columns():
    return ["m2_total_per_10000", "m2_nominal_97_5_lower", "m2_nominal_97_5_upper",
            "paired_m2_minus_m1", "paired_nominal_97_5_lower", "paired_nominal_97_5_upper",
            "m2_within_lower", "m2_within_upper", "m2_across_lower", "m2_across_upper",
            "m2_omit_within_lower", "m2_omit_within_upper", "m2_omit_across_lower",
            "m2_omit_across_upper", "recordings_with_known_boundaries",
            "within_increase_recordings", "within_decrease_recordings",
            "across_increase_recordings", "across_decrease_recordings",
            "m2_sufficient_variation", "m2_joint_decision_in_set"]


def speaker_fields(item, support, rule):
    one = item["lags"]["1"]
    pair = item["paired_shift"]
    limits = item["contributions_per_10000"][rule]
    omitted = item["boundaries"]["leave_one_out_per_10000"][rule]
    gate = support[rule]
    return [one["deviation_vs_m2_per_10000"], *one["bootstrap_interval_per_10000"],
            pair["deviation_m2_minus_m1_per_10000"], *pair["bootstrap_interval_per_10000"],
            *limits["within_unit"], *limits["across"], *omitted["within"], *omitted["across"],
            gate["certified_recordings"], gate["within"]["increase"], gate["within"]["decrease"],
            gate["across"]["increase"], gate["across"]["decrease"],
            support["sufficient"], item["decision"]]
