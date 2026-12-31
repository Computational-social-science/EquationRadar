"""Reproduce the prospectively specified AMI analysis, publishing aggregates only."""

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import pairwise
import json
from math import fsum
from pathlib import Path
import platform
from statistics import median
import time
import unicodedata
from xml.etree import ElementTree

from bench_harness import ami_words, local_alignment as core
from scripts import alignment_reference, ami_groups, ami_reference
from scripts.alignment_inference import summarize
from scripts.measure_speech import ROOT, STORE, peak_bytes, render, require, sha, write_new

SEAL = STORE / "alignment_design.json"
RESULT = STORE / "alignment.json"
BOUND = (
    "bench_harness/ami_words.py", "bench_harness/local_alignment.py",
    "bench_harness/speaker_order.py", "bench_harness/sbc_words.py",
    "scripts/alignment_reference.py", "scripts/ami_reference.py", "scripts/ami_groups.py",
    "scripts/alignment_inference.py", "scripts/speaker_reference.py",
    "scripts/measure_speech.py", "scripts/measure_alignment.py",
    "tests/test_alignment_reference.py", "tests/test_ami_reference.py", "tests/test_ami_words.py",
    "tests/test_local_alignment.py", "tests/test_alignment_inference.py",
    "tests/test_measure_alignment.py", "proofs/LocalAlignment.lean", "docs/alignment-protocol.md",
)
VARIANTS = ("word", "casefold", "reverse_tie", "segment")


def design():
    require(platform.python_version() == "3.11.11" and unicodedata.unidata_version == "14.0.0",
            "Use the specified CPython and Unicode versions.")
    return {"study": "AMI-local-1", "source_sha256": ami_groups.ARCHIVE,
            "source": ami_groups.SOURCE, "seconds": 1800, "bytes": 4 * 1024 ** 3,
            "files": {f: sha(ROOT / f) for f in BOUND}}


def read_meeting(z, key, channels, audit):
    entries, ends = [], {}
    for channel in channels:
        stem = key + "." + channel
        w = z.read("words/" + stem + ".words.xml")
        s = z.read("segments/" + stem + ".segments.xml")
        data, stats = ami_words.parse_channel(stem, w, s)
        require(data == ami_reference.parse_channel(stem, w, s), "Channel readers disagree.")
        entries.extend(data)
        audit.update(stats)
        ends.update({(channel, i): Decimal(el.get("endtime")) for i, el in
                     enumerate(ElementTree.fromstring(w)) if el.tag == "w" and el.get("endtime")})
    return entries, ends


def timing(seq, ends):
    at = defaultdict(set)
    for row in seq:
        at[row[0]].add(row[1])
    seen = {(seq[0][1], seq[0][4])}  # channel and segment
    out = Counter()
    for a, b in pairwise(seq):
        label = (b[1], b[4])
        if a[1] == b[1] and a[4] != b[4]:
            out["flags"] += 1
            out["equal_starts"] += a[0] == b[0]
            out["cross_channel_tie"] += len(at[a[0]]) > 1 or len(at[b[0]]) > 1
            out["left_ends_after_right_start"] += ends[a[1], a[2]] > b[0]
            out["segment_reentry"] += label in seen
        seen.add(label)
    return out


def verify(actual, high, low, audit):
    p, c, s = actual
    q, rc, rs = high
    require(c == rc == low[1], "Support counts disagree.")
    drift = max(abs(float(b) - a) for a, b in zip(p, q, strict=True))
    precision = max(abs(a - b) for a, b in zip(q, low[0], strict=True))
    diff = max(abs(float(rs[k]) - s[k]) for k in core.TOTALS)
    require(drift <= 1e-10 and precision <= Decimal("1e-18") and diff <= 1e-8,
            "Reference arithmetic mismatch.")
    require(abs(c["break_matches"] - s["reference_breaks"] - s["composition"] - s["shift_0"])
            <= 1e-8 and abs(s["raw"] - s["expected"] - s["shift_0"]) <= 1e-8,
            "Decomposition failed.")
    audit["comparisons"] += 1
    audit["pair_checks"] += len(p)
    for key, value in (("max_pair", drift), ("max_precision", float(precision)), ("max_sum", diff)):
        audit[key] = max(audit[key], value)


def weight_share(speakers, units, weight):
    weights = []
    for a, b in core.runs(speakers):
        n = b - a - 1
        if n:
            m = sum(x != y for x, y in pairwise(units[a:b]))
            weights.append(m * (n - m) / n)
    require(abs(fsum(weights) - weight) < 1e-8, "Mixed support mismatch.")
    return max(weights) / weight if weight else None


def analyze(seq, fold, audit):
    words = [x[6].casefold() if fold else x[6] for x in seq]
    speakers = [x[1] for x in seq]
    units = [(x[1], x[4]) for x in seq]
    actual = core.evaluate(words, speakers, units)
    high = alignment_reference.evaluate(words, speakers, units)
    low = alignment_reference.evaluate(words, speakers, units, precision=28)
    verify(actual, high, low, audit)
    _, c, s = actual
    w = s["weight"]
    rates = {k: 10000 * s[k] / w if w else None
             for k in ("raw", "expected", *(f"shift_{d}" for d in core.OFFSETS))}
    rates["isolated"] = 10000 * s["isolated"] / c["isolated"] if c["isolated"] else None
    return c, s, rates, weight_share(speakers, units, w)


def inference(groups, field):
    values = [[row[2][field] for row in g] for g in groups]
    stats = summarize(values)
    if stats["missing"]:
        return stats
    # Independent convolution of the sign distribution and a second median calculation.
    law = [1.0]
    for _ in groups:
        law = [(x + y) / 2 for x, y in zip([0] + law, law + [0], strict=True)]
    means = sorted(fsum(g) / len(g) for g in values)
    n = sum(x > 1e-8 for x in means)
    k = next(i for i in range(len(law)) if sum(law[i:]) <= 0.05)
    require(abs(stats["median"] - median(means)) < 1e-8 and stats["positive"] == n
            and stats["k"] == k and abs(stats["lower"] - means[-k]) < 1e-8
            and abs(stats["p"] - sum(law[n:])) < 1e-12, "Sign check failed.")
    return stats


def aggregate(groups, detail=False):
    rows = [r for g in groups for r in g]
    counts = {key: sum(r[0][key] for r in rows) for key in core.COUNTS}
    weights = sorted(r[1]["weight"] for r in rows)
    unsupported = sum(not any(r[0]["mixed_runs"] > r[0]["flat_mixed_runs"] for r in g)
                      for g in groups)
    primary = inference(groups, "shift_0")
    out = {"meetings": len(rows), "counts": counts, "total_weight": fsum(weights),
           "weight_min_median_max": [min(weights), median(weights), max(weights)],
           "max_run_share": max((r[3] for r in rows if r[3] is not None), default=None),
           "unsupported_groups": unsupported, "primary": primary,
           "meets_rule": not unsupported and primary["passed"]}
    if detail:
        out["offsets"] = [inference(groups, f"shift_{d}")["median"] for d in core.OFFSETS]
        out["isolated"] = inference(groups, "isolated")
        out["raw"] = inference(groups, "raw")["median"]
        out["expected"] = inference(groups, "expected")["median"]
        if counts["breaks"]:
            scale = 10000 / counts["breaks"]
            comp = scale * fsum(r[1]["composition"] for r in rows)
            local = scale * fsum(r[1]["shift_0"] for r in rows)
            out["per_10000_breaks"] = {"composition": comp, "local": local, "total": comp + local}
    return out


def panel(z, catalog, name, audit, start):
    blocks = catalog.clusters[name]
    parsed, ambiguity = Counter(), Counter()
    records = {variant: {} for variant in VARIANTS}
    for group in blocks:
        for key in group:
            entries, ends = read_meeting(z, key, catalog.members[key], parsed)
            for variant in VARIANTS:
                order = "word" if variant == "casefold" else variant
                seq = ami_words.ordered(entries, order)
                require(seq == ami_reference.ordered(entries, order), "Ordering disagrees.")
                if variant == "word":
                    ambiguity.update(timing(seq, ends))
                records[variant][key] = analyze(seq, variant == "casefold", audit)
            require(time.monotonic() - start < 1800 and 0 < peak_bytes() < 4 * 1024 ** 3,
                    "Resource bound exceeded.")
            if len(records["word"]) % 10 == 1:
                print(name, len(records["word"]), round(time.monotonic() - start, 2), flush=True)
    out = {"reader": dict(parsed), "timing": dict(ambiguity)}
    for variant, rows in records.items():
        groups = [[rows[k] for k in block] for block in blocks]
        out[variant] = aggregate(groups, variant == "word")
    clean = [[records["word"][k] for k in block if k not in ami_groups.ISSUES] for block in blocks]
    out["omit_issues"] = aggregate(clean)
    require(ambiguity["flags"] == out["word"]["counts"]["breaks"], "Flag count differs.")
    return out


def measure(path):
    start = time.monotonic()
    audit = Counter()
    with ami_groups.open_source(path) as z:
        catalog = ami_groups.inventory(z)
        result = {"design": sha(SEAL), "inventory": catalog.audit}
        for name in ami_groups.PANELS:
            result[name] = panel(z, catalog, name, audit, start)
    result["verification"] = dict(audit)
    require(audit["comparisons"] == 138 * len(VARIANTS), "Incomplete measurement.")
    eligible = result["natural"]["word"]["meets_rule"]
    transfer = result["scenario"]["word"]["meets_rule"]
    result["natural_decision"] = "supported" if eligible else "unresolved"
    result["transfer_decision"] = ("supported" if transfer else "unresolved") if eligible else "descriptive"
    print("Elapsed", time.monotonic() - start, "peak bytes", peak_bytes())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--freeze", action="store_true")
    modes.add_argument("--write", type=Path)
    modes.add_argument("--check", type=Path)
    args = parser.parse_args()
    if args.freeze:
        require(not RESULT.exists(), "Outcomes already exist.")
        write_new(SEAL, design())
        print("Design", sha(SEAL))
        return
    require(design() == json.loads(SEAL.read_text(encoding="utf8")), "Sealed files changed.")
    if args.write:
        require(not RESULT.exists(), "Refusing to replace results.")
        write_new(RESULT, measure(args.write))
    else:
        require(RESULT.read_bytes() == render(measure(args.check)).encode(), "Replay differs.")
    print("Verified", sha(RESULT))


if __name__ == "__main__":
    main()
