"""Post-audit envelope for Z1-H. No time repair, no replacement of the strict result."""

from __future__ import annotations

import argparse
from decimal import Decimal, localcontext
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
import math
from pathlib import Path
import re
import time
from zipfile import ZipFile

from bench_harness.sbc_words import SBC_ARCHIVE_SHA256, _members, _parse_recording
from bench_harness.speech_boundaries import partition
from bench_harness.word_order import adjacent_expectations
from scripts import measure_boundaries as strict
from scripts.boundary_ranges import decision, report_set, uncertain_record, valid_record
from scripts.boundary_reference import _physical_tiers, _tokens
from scripts.boundary_tables import EPS, combine
from scripts.measure_speech import ROOT, STORE, check_budget, peak_bytes, render, require, sha, write_new
from scripts.uncertain_reference import reference_unknown
from scripts.verify_boundary_extrema import reference_vector, verify_extrema

STUDY = "Z1-H.boundary-bounds"
DESIGN = STORE / "boundary_bounds_design.json"
OUTPUT = STORE / "boundary_bounds.json"
PINNED = (
    "data/phase1/boundary_design.json", "docs/boundary-bounds.md", "proofs/BoundaryBounds.lean",
    "scripts/boundary_ranges.py", "scripts/uncertain_reference.py", "scripts/measure_bounds.py",
    "tests/test_boundary_bounds.py", "tests/test_uncertain_reference.py",
    "scripts/verify_boundary_extrema.py", "tests/test_boundary_extrema.py",
)
MARK = re.compile(rb"\x15([0-9]+)_([0-9]+)\x15")
QC = {
    "first": {"marks": 53400, "negative_duration": 1, "zero_duration": 24, "affected_recordings": 1},
    "reserved": {"marks": 16585, "negative_duration": 0, "zero_duration": 0, "affected_recordings": 0},
}


def design():
    require(sha(strict.DESIGN) == "289d9a2c9165aa8399d5b3be019549ff13a0796a12ca3a811cfc92e077f6d623"
            and strict.design() == json.loads(strict.DESIGN.read_bytes()), "Frozen design changed.")
    return {
        "study": STUDY,
        "strict_commit": "e3512f6acee001fbc7c0d610f52f39a1000cf37b",
        "strict_status": "stopped_reversed_mark",
        "quality_counts_before_bounds": QC,
        "files_sha256": {key: sha(ROOT / key) for key in PINNED},
    }


def audit_marks(raw, record):
    marks = [(int(a), int(b)) for a, b in MARK.findall(raw)]
    require(2 * len(marks) == raw.count(b"\x15") and len(marks) == record.audit["media_marks"],
            "Unexpected media syntax or location.")
    reversed_count = sum(end < start for start, end in marks)
    if reversed_count:
        # The stricter reader must still refuse this input. No timestamps are patched.
        try:
            partition(record, raw)
        except ValueError as exc:
            if str(exc) != "CHAT media mark ends before it starts":
                raise
        else:
            raise RuntimeError("The original gate accepted a reversed mark.")
        for _, body in _physical_tiers(raw):
            require(not _tokens(body.split("\x15")[-1]), "Unexpected unmarked words.")
    return {
        "marks": len(marks), "negative_duration": reversed_count,
        "zero_duration": sum(end == start for start, end in marks),
        "affected_recordings": int(reversed_count > 0),
    }


def unknown_cells(record):
    """Ignore all finer timestamps in an affected recording, keeping every pair."""
    cells = {k: [] for k in ("miss", "hit", "same", "change")}
    observed = dict.fromkeys(cells, 0)
    for words, tiers, codes, prob in zip(pairwise(record.words), pairwise(record.units),
                                         pairwise(record.speakers), adjacent_expectations(record.words),
                                         strict=True):
        require(0 <= prob <= 1, "Invalid conditional probability.")
        equal = words[0] == words[1]
        if tiers[0] == tiers[1]:
            require(codes[0] == codes[1], "Inconsistent tier.")
            key = "hit" if equal else "miss"
        else:
            key = "same" if codes[0] == codes[1] else "change"
        cells[key].append(prob)
        observed[key] += int(equal)
    return {key: {"opportunities": len(values), "observed_count": observed[key],
                  "m1_expected_count": math.fsum(values)} for key, values in cells.items()}


def verify_unknown(record):
    measured = unknown_cells(record)
    require(combine(measured.values())["opportunities"] == max(0, len(record.words)-1),
            "Eligibility changed in a recording with uncertain boundaries.")
    low = reference_unknown(record, precision=28)
    high = reference_unknown(record, precision=50)
    with localcontext() as ctx:
        ctx.prec = 60
        gap, drift = Decimal(0), Decimal(0)
        for key, cell in measured.items():
            for col in ("opportunities", "observed_count"):
                require(cell[col] == low[key][col] == high[key][col], "Unknown integer counts differ.")
            x, y = low[key]["m1_expected_count"], high[key]["m1_expected_count"]
            require(x.is_finite() and y.is_finite(), "Nonfinite reference in unknown calculation.")
            gap = max(gap, abs(Decimal(cell["m1_expected_count"]) - y))
            drift = max(drift, abs(x - y))
    require(gap < Decimal(str(EPS)) and drift < Decimal("1e-18"), "Bound verification failed.")
    return uncertain_record(measured), gap, drift


def controls():
    strict.controls()
    # Same named counts A=4, B=2. The second B has four admissible positions.
    raw = b"@Begin\n*P:\tA B\x150_5\x15 B A\x156_5\x15\n*P:\tA\x156_8\x15\n*Q:\tA\x158_9\x15\n@End"
    record = _parse_recording("synthetic", raw)
    require(audit_marks(raw, record)["negative_duration"] == 1, "Defect missed.")
    answer, _, _ = verify_unknown(record)
    # The three uncertain within-tier weights are 0, +3/4, -1/2.
    require((answer.lower, answer.upper) == (-.5, .75), "Wrong planted extrema.")
    require(decision(-1, -1.5, -.25, informative=True) == "deficit_preserved", "Wrong stable sign.")
    require(decision(-1, .1, .75, informative=True) == "sign_reversal", "Wrong reversal.")
    require(decision(-1, -1.5, 0., informative=True) == "unresolved", "Zero must stay unresolved.")


def _measure_set(archive, members, limits, name, baseline, started):
    rows, audits, gaps, drifts, vectors = [], [], [], [], []
    for i in range(limits[0], limits[1] + 1):
        check_budget(started)
        rid = f"SBC{i:03d}"
        raw = archive.read(members[f"SBCSAE/{rid}.cha"])
        record = _parse_recording(rid, raw)
        audit = audit_marks(raw, record)
        if audit["affected_recordings"]:
            row, gap, drift = verify_unknown(record)
        else:
            cells, gap, drift = strict.verify_routes(record, raw)
            row = valid_record(cells)
        vectors.append(reference_vector(record, raw, affected=bool(audit["affected_recordings"])))
        rows.append(row)
        audits.append(audit)
        gaps.append(gap)
        drifts.append(drift)
    checks = {key: sum(r[key] for r in audits) for key in QC[name]}
    require(checks == QC[name], "Quality inventory changed.")
    report = report_set(rows, baseline, checks)
    errors = verify_extrema(vectors, report)
    return report, max(gaps), max(drifts), errors


def measure(source):
    pinned = strict._check_runtime()
    baseline = json.loads(strict.ORIGINAL.read_bytes())
    started = time.monotonic()
    require(source.stat().st_size == 1_358_376, "Unexpected source size.")
    blob = source.read_bytes()
    require(sha256(blob).hexdigest() == SBC_ARCHIVE_SHA256, "Unexpected source digest.")
    groups, gaps, drifts, certificates = {}, [], [], []
    with ZipFile(BytesIO(blob)) as archive:
        members = _members(archive)
        for name in QC:
            groups[name], gap, drift, errors = _measure_set(
                archive, members, pinned[name]["inclusive_ids"], name, baseline["sets"][name], started)
            certificates.append(errors)
            gaps.append(gap)
            drifts.append(drift)
            check_budget(started)
    print(f"Source pass {time.monotonic()-started:.3f} s, peak working set {peak_bytes()} bytes.")
    return {
        "study": STUDY, "design_sha256": sha(DESIGN), "strict_status": "stopped_reversed_mark",
        "sets": groups,
        "checks": {
            "recordings": sum(r["recording_count"] for r in groups.values()),
            "cell_comparisons": 4 * sum(r["recording_count"] for r in groups.values()),
            "max_absolute_expected_count_gap": float(max(gaps)),
            "max_absolute_decimal_drift": float(max(drifts)),
            "max_bound_error_matches": max(e[0] for e in certificates),
            "max_omission_error_per_10000": max(e[1] for e in certificates),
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
    require(not strict.RESULT.exists(), "Unexpected output for the stopped strict analysis.")
    if args.seal:
        write_new(DESIGN, design())
        print("Design SHA-256", sha(DESIGN))
        return
    require(design() == json.loads(DESIGN.read_bytes()), "Sensitivity manifest changed.")
    if args.write and OUTPUT.exists():
        raise FileExistsError("Existing analysis. Use --check.")
    result = measure(args.write or args.check)
    if args.write:
        write_new(OUTPUT, result)
    else:
        require(OUTPUT.read_bytes() == render(result).encode("utf-8"), "Replay differs.")
    print("Sensitivity SHA-256", sha(OUTPUT))


if __name__ == "__main__":
    main()
