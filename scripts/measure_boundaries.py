"""Measure Z1-H boundary sensitivity. Only aggregate records may be written."""

from __future__ import annotations

import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import time
import unicodedata
from zipfile import ZipFile

from bench_harness.sbc_words import SBC_ARCHIVE_SHA256, _members, _parse_recording
from bench_harness.speech_boundaries import partition
from scripts.boundary_reference import reference_partition
from scripts.boundary_tables import ATOMS, EPS, combine, require_cell, summarize
from scripts.measure_speech import (
    OUTPUT as ORIGINAL, ROOT, STORE, check_budget, check_design, peak_bytes,
    render, require, sha, write_new,
)

DESIGN = STORE / "boundary_design.json"
RESULT = STORE / "boundaries.json"
CASES = ROOT / "tests/fixtures/word_boundary_cases.json"
STUDY = "Z1-H.boundaries"
PREVIOUS = "ee71cc404dd7077754fdfcb73f95384b63bd4c4d"
PINNED = (
    "docs/boundary-protocol.md", "proofs/BoundaryRefinement.lean",
    "bench_harness/speech_boundaries.py", "scripts/boundary_reference.py",
    "scripts/boundary_tables.py", "scripts/measure_boundaries.py",
    "tests/fixtures/word_boundary_cases.json",
    "data/phase1/speech_design.json", "data/phase1/speech.json",
)


def design():
    protocol = check_design()
    require(sha(ORIGINAL) == "a6ecdb1255720c52b0618204417520bd08a72f5b4626f49551012352435ce5d4",
            "The original aggregate differs from the prior release.")
    return {
        "study": STUDY,
        "baseline_commit": PREVIOUS,
        "archive_sha256": protocol["archive_sha256"],
        "reference_precisions": [28, 50],
        "files_sha256": {path: sha(ROOT / path) for path in PINNED},
    }


def verify_routes(record, raw):
    primary = partition(record, raw)
    low = reference_partition(record, raw, precision=28)
    high = reference_partition(record, raw, precision=50)
    require(set(primary) == set(low) == set(high) == set(ATOMS), "Incomplete partition.")
    require(combine(primary.values())["opportunities"] == max(0, len(record.words) - 1),
            "A pair changed eligibility.")
    with localcontext() as ctx:
        ctx.prec = 60
        gap, drift = Decimal(0), Decimal(0)
        for key in ATOMS:
            entry = primary[key]
            for column in ("opportunities", "observed_count"):
                require(entry[column] == low[key][column] == high[key][column],
                        "Reference integer counts disagree.")
            expected = high[key]["m1_expected_count"]
            coarse = low[key]["m1_expected_count"]
            require(coarse.is_finite() and expected.is_finite(), "Nonfinite reference.")
            gap = max(gap, abs(Decimal(entry["m1_expected_count"]) - expected))
            drift = max(drift, abs(coarse - expected))
    require(gap < Decimal(str(EPS)), "Forward and reverse expectations disagree.")
    require(drift < Decimal("1e-18"), "Reference precision check failed.")
    return primary, gap, drift


def check_truth(cells, truth):
    require(set(cells) == set(truth) == set(ATOMS), "Control inventory mismatch.")
    for key, cell in cells.items():
        require_cell(cell)
        n, hits, expected = truth[key]
        require((cell["opportunities"], cell["observed_count"]) == (n, hits)
                and abs(cell["m1_expected_count"] - float(Fraction(expected))) < 1e-10,
                "Constructed partition mismatch.")


def _must_reject(call, *args):
    try:
        call(*args)
    except (ValueError, RuntimeError):
        return
    raise RuntimeError("An invalid control passed.")


def controls():
    started = time.perf_counter()
    valid = rejected = shifts = 0
    for case in json.loads(CASES.read_text(encoding="utf-8")):
        raw = case["chat"].encode("utf-8")
        record = _parse_recording("synthetic", raw)
        if case["expected"] is None:
            _must_reject(partition, record, raw)
            _must_reject(reference_partition, record, raw)
            rejected += 1
            continue
        measured, _, _ = verify_routes(record, raw)
        check_truth(measured, case["expected"])
        valid += 1
        if measured["moved"]["opportunities"]:
            wrong = dict(measured, inside=combine([measured["inside"], measured["moved"]]),
                         moved=combine(()))
            _must_reject(check_truth, wrong, case["expected"])
            shifts += 1
    require(valid >= 4 and rejected >= 2 and shifts >= 1, "Missing controls.")
    print(f"Controls {valid} valid, {rejected} invalid, {shifts} wrong reassignments "
          f"caught in {time.perf_counter()-started:.3f} s.")


def _check_runtime():
    import numpy as np
    pinned = check_design()
    require(".".join(map(str, sys.version_info[:3])) == pinned["python"]
            and unicodedata.unidata_version == pinned["unicode"] and np.__version__ == pinned["numpy"],
            "Use the frozen speech runtime.")
    return pinned


def _group(archive, members, bounds, started):
    rows, gaps, drifts = [], [], []
    for i in range(bounds[0], bounds[1] + 1):
        check_budget(started)
        rid = f"SBC{i:03d}"
        raw = archive.read(members[f"SBCSAE/{rid}.cha"])
        record = _parse_recording(rid, raw)
        cells, gap, drift = verify_routes(record, raw)
        rows.append(cells)
        gaps.append(gap)
        drifts.append(drift)
    return rows, max(gaps), max(drifts)


def measure(source):
    pinned = _check_runtime()
    old = json.loads(ORIGINAL.read_text(encoding="utf-8"))
    started = time.monotonic()
    require(source.stat().st_size == 1_358_376, "Unexpected source size.")
    blob = source.read_bytes()
    require(sha256(blob).hexdigest() == SBC_ARCHIVE_SHA256, "Unexpected source digest.")
    groups, gaps, drifts = {}, [], []
    with ZipFile(BytesIO(blob)) as archive:
        members = _members(archive)
        for name in ("first", "reserved"):
            bounds = pinned[name]["inclusive_ids"]
            rows, gap, drift = _group(archive, members, bounds, started)
            groups[name] = summarize(rows, old["sets"][name])
            gaps.append(gap)
            drifts.append(drift)
            check_budget(started)
    print(f"Source pass {time.monotonic()-started:.3f} s, peak working set {peak_bytes()} bytes.")
    return {
        "study": STUDY, "design_sha256": sha(DESIGN), "sets": groups,
        "checks": {
            "recordings": sum(g["recording_count"] for g in groups.values()),
            "atom_comparisons": sum(g["recording_count"] for g in groups.values()) * len(ATOMS),
            "max_absolute_expected_count_gap": float(max(gaps)),
            "max_absolute_decimal_drift": float(max(drifts)),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--controls", action="store_true")
    mode.add_argument("--seal", action="store_true")
    mode.add_argument("--write", type=Path, metavar="ZIP")
    mode.add_argument("--check", type=Path, metavar="ZIP")
    args = parser.parse_args()
    controls()
    if args.controls:
        return
    if args.seal:
        write_new(DESIGN, design())
        print("Design SHA-256", sha(DESIGN))
        return
    require(design() == json.loads(DESIGN.read_text(encoding="utf-8")), "Boundary design changed.")
    if args.write and RESULT.exists():
        raise FileExistsError("A measurement exists. Replay it with --check.")
    result = measure(args.write or args.check)
    if args.write:
        write_new(RESULT, result)
    else:
        require(RESULT.read_bytes() == render(result).encode("utf-8"), "Boundary replay differs.")
    print("Boundary aggregate SHA-256", sha(RESULT))


if __name__ == "__main__":
    main()
