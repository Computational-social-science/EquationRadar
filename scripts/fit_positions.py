"""Fit anonymous numeric rows only. Commit the complete ledger before comparison."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench_harness.metrics import ast_complexity, parse_expression
from bench_harness.route_solvers import run_fit
from scripts import measure_speaker as speech
from scripts.measure_speech import ROOT, STORE, render, require, sha, write_new
from scripts.position_controls import controls, preflight

STUDY = "Z1-H.position"
DESIGN = STORE / "position_design.json"
SEAL = STORE / "position_fit_seal.json"
TRIALS = STORE / "position_trials.jsonl"
SUMMARY = STORE / "position_summary.json"
JOBS = speech.PRIVATE / "runs"
ARMS = ("position", "crossings")
NATIVE = ("pysr", "aifeynman", "operon")
SIMPLE = ("linear", "linear_no_position")
SEEDS = tuple(range(301211, 301216))
TIMEOUT = 2100
FILES = (
    "data/phase1/speaker_design.json", "data/phase1/position_controls.json",
    "docs/speech-pilot.md", "proofs/PositionLoss.lean", "bench_harness/metrics.py",
    "bench_harness/route_solvers.py",
    "bench_harness/route_worker.py", "bench_harness/native_fit.py",
    "bench_harness/position_scores.py", "scripts/position_reference.py",
    "scripts/fit_positions.py", "scripts/score_positions.py", "scripts/position_controls.py",
    "tests/test_position_reference.py", "tests/test_position_scores.py",
    "tests/test_position_pilot.py",
)


def digest(data):
    return sha256(render(data).encode("utf-8")).hexdigest()


def jobs():
    """Fix submission order, feature map and seed independently of the results."""
    plan = []

    def add(arm, method, seed):
        columns = ["x0", "x1"] if arm == "position" else ["x0", "x1", "x2"]
        if method == "linear_no_position":
            columns = columns[1:]
        plan.append({"run_id": f"{arm}-{method}-{seed}", "arm": arm, "method": method,
                     "seed": seed, "inputs": columns})

    for arm in ARMS:
        for method in SIMPLE:
            add(arm, method, SEEDS[0])
    for index, seed in enumerate(SEEDS):
        start = index % len(NATIVE)
        for arm in ARMS[::1 if index % 2 == 0 else -1]:
            for method in NATIVE[start:] + NATIVE[:start]:
                add(arm, method, seed)
    require(len({item["run_id"] for item in plan}) == len(plan) == 34, "Incomplete trial plan.")
    return plan


def design():
    require(speech.design() == json.loads(speech.DESIGN.read_bytes()), "Speaker seal changed.")
    return {
        "study": STUDY, "scope": "exploratory same-corpus reconstruction",
        "fit_rows": 460, "comparison_rows": 140, "bins": 10,
        "wall_limit_sec_per_fit": TIMEOUT, "numerical_threads_requested": 1,
        "seeds": list(SEEDS), "bootstrap_seed": 301229, "bootstrap_draws": 10_000,
        "schedule": jobs(), "files_sha256": {key: sha(ROOT / key) for key in FILES},
    }


def check_design():
    require(design() == json.loads(DESIGN.read_bytes()), "Position design changed.")


def read_matrix(label):
    """Read a single ordered table. Names and other metadata are never solver features."""
    require(label in ("first", "reserved"), "Unknown recording set.")
    manifest = json.loads(speech.OUTPUT.read_bytes())
    require(manifest["design_sha256"] == sha(speech.DESIGN)
            and manifest["support_sha256"] == sha(speech.SUPPORT), "Mixed speech releases.")
    raw = (speech.PRIVATE / f"{label}.json").read_bytes()
    require(sha256(raw).hexdigest() == manifest["sets"][label]["matrix_sha256"],
            "Changed ordering, input or outcome.")
    rows = json.loads(raw)
    require(len(rows) == (460 if label == "first" else 140), "Wrong number of rows.")
    for j, r in enumerate(rows):
        require(set(r) == {"x0", "x1", "x2", "y", "m1", "pairs", "matches", "crossed"}
                and r["x0"] == (j % 10 + .5) / 10 and 0 <= r["x2"] <= 1
                and all(0 <= r[k] <= 10_000 for k in ("y", "x1", "m1")),
                "Invalid position row.")
    return rows


def features(job, rows):
    return {f"x{k}": [r[key] for r in rows] for k, key in enumerate(job["inputs"])}


def job_envelope(job, train, commit):
    return {
        **job, "study": STUDY, "design_sha256": sha(DESIGN), "commit_sha": commit,
        "train_sha256": digest(train), "wall_limit_sec": TIMEOUT,
        "payload_sha256": digest({"features": features(job, train), "y": [r["y"] for r in train]}),
    }


def check_fit(fit, job, train, commit):
    for key, value in job_envelope(job, train, commit).items():
        require(fit[key] == value, "Run identity or training payload changed.")
    require(re.fullmatch("[0-9a-f]{40}", commit) is not None, "Missing source revision.")
    out = fit["fit"]
    require(out["status"] in ("ok", "failed", "timeout", "unavailable", "unsupported")
            and 0 <= out["elapsed_s"] < math.inf, "Unknown training outcome.")
    if out["status"] == "ok":
        require(out["elapsed_s"] <= TIMEOUT and out.get("implementation") and out.get("version"),
                "A successful solver exceeded its budget or lacks provenance.")
        expr = parse_expression(out["formula"], tuple(features(job, train)))
        require(fit["ast_nodes"] == ast_complexity(expr), "Formula complexity changed.")
    else:
        require(out.get("reason") and "formula" not in out and fit["ast_nodes"] is None,
                "A failed job cannot provide a model.")
    require(fit["resource_use"] == resources(out), "Actual budget record changed.")


def resources(out):
    return {"wall_clock_sec": out["elapsed_s"], "n_evals": None, "cpu_core_hours": None,
            "numerical_threads_requested": 1, "gpu_used": False, "gpu_vram_peak_gb": None,
            "llm_tokens_cost": 0, "external_api": False}


def fit_one(job, train, commit):
    columns = features(job, train)
    method = "linear" if job["method"] in SIMPLE else job["method"]
    out = run_fit(method, columns, [r["y"] for r in train], job["seed"], TIMEOUT)
    nodes = None
    if out["status"] == "ok":
        nodes = ast_complexity(parse_expression(out["formula"], tuple(columns)))
    return {**job_envelope(job, train, commit), "fit": out,
            "ast_nodes": nodes, "resource_use": resources(out)}


def commitment(fits, train, commit):
    require(len(fits) == len(jobs()), "Missing scheduled trials.")
    sealed = []
    for fit, job in zip(fits, jobs(), strict=True):
        check_fit(fit, job, train, commit)
        sealed.append({"run_id": job["run_id"], "status": fit["fit"]["status"],
                       "training_record_sha256": digest(fit)})
    return {
        "study": STUDY, "design_sha256": sha(DESIGN), "commit_sha": commit,
        "train_sha256": digest(train), "mean": math.fsum(r["y"] for r in train) / len(train),
        "records": sealed,
    }


def train_all(commit):
    require(re.fullmatch("[0-9a-f]{40}", commit) is not None, "Supply the frozen 40-digit Git ID.")
    require(not any(p.exists() for p in (SEAL, TRIALS, SUMMARY)), "Study already sealed.")
    require(os.environ.get("EQUATIONRADAR_RUNTIMES"), "Missing offline runtime configuration.")
    controls()
    preflight()
    train = read_matrix("first")
    JOBS.mkdir(parents=True, exist_ok=True)
    config = Path(os.environ["EQUATIONRADAR_RUNTIMES"])
    runtime_sha = sha(config)
    ledger = []
    for index, job in enumerate(jobs(), 1):
        tag = job["run_id"]
        marker = JOBS / (tag + ".start")
        target = JOBS / (tag + ".json")
        identity = {**job_envelope(job, train, commit), "runtime_config_sha256": runtime_sha}
        require(sha(config) == runtime_sha, "Runtime configuration changed.")
        if target.exists():
            require(json.loads(marker.read_bytes()) == identity, "Job identity changed on resume.")
            entry = json.loads(target.read_bytes())
        else:
            # A start marker without an outcome is an interruption. Never silently retry it.
            write_new(marker, identity)
            entry = fit_one(job, train, commit)
            write_new(target, entry)
        check_fit(entry, job, train, commit)
        ledger.append(entry)
        print(index, tag, entry["fit"]["status"], round(entry["fit"]["elapsed_s"], 3), flush=True)
    check_design()
    preflight()
    require({p.name for p in JOBS.iterdir()} ==
            {r["run_id"] + end for r in jobs() for end in (".json", ".start")},
            "Unexpected trial inventory.")
    write_new(SEAL, commitment(ledger, train, commit))
    print("Complete training ledger SHA-256", sha(SEAL))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seal", action="store_true")
    mode.add_argument("--train", metavar="DESIGN_COMMIT")
    mode.add_argument("--check-design", action="store_true")
    args = parser.parse_args()
    speech.original.strict._check_runtime()
    if args.seal:
        write_new(DESIGN, design())
        print("Position design SHA-256", sha(DESIGN))
    else:
        check_design()
        if args.train:
            train_all(args.train)


if __name__ == "__main__":
    main()
