"""Frozen, post-audit speaker comparison on the original Z1-H speech archive."""

from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import time
from zipfile import ZipFile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench_harness.sbc_words import SBC_ARCHIVE_SHA256, _members, _parse_recording
from scripts import measure_bounds as original
from scripts.measure_speech import ROOT, STORE, check_budget, peak_bytes, render, require, sha, write_new
from scripts.speaker_inference import summarize
from scripts.speaker_pairs import feasibility, measure_record, summarize_support
from scripts.verify_speaker import CONTROL, small_controls

STUDY = "Z1-H.speaker"
DESIGN = STORE / "speaker_design.json"
SUPPORT = STORE / "speaker_support.json"
OUTPUT = STORE / "speaker.json"
PRIVATE = ROOT / "local/validation/speech-position"
FILES = (
    "docs/speaker-protocol.md", "docs/speech-pilot.md", "proofs/SpeakerOrder.lean",
    "bench_harness/speaker_order.py", "bench_harness/speaker_support.py",
    "bench_harness/position_bins.py", "scripts/speaker_reference.py", "scripts/speaker_cases.py",
    "scripts/verify_speaker.py", "scripts/speaker_pairs.py", "scripts/speaker_inference.py",
    "scripts/measure_speaker.py", "tests/test_speaker_order.py", "tests/test_speaker_cases.py",
    "tests/test_speaker_reference.py", "tests/test_speaker_support.py", "tests/test_position_bins.py",
    "tests/test_speaker_study.py", "data/phase1/boundary_bounds_design.json",
    "data/phase1/boundary_bounds.json", "data/phase1/speaker_controls.json",
)


def design():
    require(sha(original.OUTPUT) == "cb31e1374ba846c2164b39ef77b2c89eafb79e38c43a78702164bf388efaa6fb"
            and original.design() == json.loads(original.DESIGN.read_bytes()), "Prior study changed.")
    require(not original.strict.RESULT.exists(), "The stopped strict analysis acquired results.")
    require(sha(CONTROL) == "9edf20e1b3dd87409312746412e61ad46b36bdeddf611d92406363daf9de736e",
            "Enumeration changed.")
    return {
        "study": STUDY, "baseline_commit": "805a11fa12d82f1495a21251c9f208e4c51543d3",
        "archive_sha256": SBC_ARCHIVE_SHA256, "source": "human speech only",
        "scope": "exploratory after the original set summaries were seen",
        "positions": 10, "min_witness_recordings_per_direction": 2,
        "files_sha256": {path: sha(ROOT / path) for path in FILES},
    }


def controls():
    original.controls()
    small_controls()
    for fault in (False, True):
        mark = b"6_5" if fault else b"6_7"
        raw = (b"@Begin\n*P:\tA A B\x150_5\x15 A B B\x15" + mark
               + b"\x15\n*Q:\tB A A\x158_12\x15\n*P:\tB B A A\x1512_15\x15\n@End")
        sample = _parse_recording("synthetic", raw)
        require(bool(original.audit_marks(raw, sample)["affected_recordings"]) == fault,
                "The planted time error was misclassified.")
        data = measure_record(sample, raw, fault)
        require(len(data.bins) == 10 and sum(x["pairs"] for x in data.bins) == 12
                and sum(x["matches"] for x in data.bins) == 6, "Planted position counts changed.")
        require((data.m2.exact is None) == fault, "An uncertain recording was imputed.")


def group_records(archive, members, limits, started):
    for n in range(limits[0], limits[1] + 1):
        check_budget(started)
        rid = f"SBC{n:03d}"
        raw = archive.read(members[f"SBCSAE/{rid}.cha"])
        record = _parse_recording(rid, raw)
        yield record, raw, original.audit_marks(raw, record)


def source_pass(path, *, support=None):
    pinned = original.strict._check_runtime()
    baseline = json.loads(original.strict.ORIGINAL.read_bytes())["sets"]
    sealed = json.loads(original.OUTPUT.read_bytes())["sets"]
    started = time.monotonic()
    require(path.stat().st_size == 1_358_376, "Unexpected source size.")
    blob = path.read_bytes()
    require(sha256(blob).hexdigest() == SBC_ARCHIVE_SHA256, "Unexpected source digest.")
    groups, matrices = {}, {}
    with ZipFile(BytesIO(blob)) as archive:
        members = _members(archive)
        for name, qc in original.QC.items():
            rows, audits, witnesses = [], [], []
            for item, raw, audit in group_records(archive, members, pinned[name]["inclusive_ids"], started):
                affected = bool(audit["affected_recordings"])
                audits.append(audit)
                witnesses.append(feasibility(item, raw, affected))
                if support is not None:
                    rows.append(measure_record(item, raw, affected))
            checks = {key: sum(a[key] for a in audits) for key in qc}
            require(checks == qc and len(witnesses) == baseline[name]["recording_count"],
                    "Quality inventory changed.")
            gate = summarize_support(witnesses)
            if support is None:
                groups[name] = gate
                continue
            require(gate == support["sets"][name], "Witness support changed.")
            groups[name], matrices[name] = summarize(
                rows, baseline[name], qc, sealed[name], gate, pinned[name]["seed"])
            check_budget(started)
    check_budget(started)
    print(f"Source pass {time.monotonic() - started:.3f} s, peak working set {peak_bytes()} bytes.")
    result = {"study": STUDY, "design_sha256": sha(DESIGN), "sets": groups}
    if support is not None:
        result["support_sha256"] = sha(SUPPORT)
        result["strict_status"] = "stopped_reversed_mark"
    return result, matrices


def private_inputs(matrices):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    for label, data in matrices.items():
        target = PRIVATE / (label + ".json")
        if target.exists():
            require(target.read_bytes() == render(data).encode("utf-8"), "Private matrix differs.")
        else:
            write_new(target, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    for flag in ("controls", "seal"):
        choice.add_argument("--" + flag, action="store_true")
    for flag in ("support", "write", "check", "prepare"):
        choice.add_argument("--" + flag, type=Path, metavar="ZIP")
    args = parser.parse_args()
    controls()
    if args.controls:
        return
    original.strict._check_runtime()
    if args.seal:
        write_new(DESIGN, design())
        print("Design SHA-256", sha(DESIGN))
        return
    require(design() == json.loads(DESIGN.read_bytes()), "Speaker protocol changed.")
    if args.support:
        require(not OUTPUT.exists() and not SUPPORT.exists(), "Support is already sealed.")
        result, _ = source_pass(args.support)
        write_new(SUPPORT, result)
        print("Witness SHA-256", sha(SUPPORT))
        return
    if args.write and OUTPUT.exists():
        raise FileExistsError("Existing speaker result. Use --check.")
    gate = json.loads(SUPPORT.read_bytes())
    require(gate["study"] == STUDY and gate["design_sha256"] == sha(DESIGN),
            "Wrong support manifest.")
    result, matrices = source_pass(args.write or args.check or args.prepare, support=gate)
    if args.write:
        write_new(OUTPUT, result)
    else:
        require(OUTPUT.read_bytes() == render(result).encode("utf-8"), "Speaker replay differs.")
    if args.write or args.prepare:
        private_inputs(matrices)
    print("Speaker comparison SHA-256", sha(OUTPUT))


if __name__ == "__main__":
    main()
