"""Sealed aggregate-only replay for the human speech study. Run as a module."""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import unicodedata

from bench_harness.sbc_words import SBC_ARCHIVE_SHA256, read_corpus
from scripts.verify_word_order import check_controls

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data/phase1"
SEAL = STORE / "speech_design.json"
OUTPUT = STORE / "speech.json"
BOUND = (
    "docs/zipf-protocol.md", "docs/sbc-transcription.md", "bench_harness/sbc_words.py",
    "bench_harness/word_order.py", "bench_harness/speech_summary.py",
    "scripts/verify_word_order.py", "scripts/measure_speech.py",
    "proofs/ZipfCoordinates.lean", "proofs/ConditionalOrder.lean",
    "proofs/ObservationRisk.lean", "data/phase1/order_controls.json",
)
LIMIT_SECONDS = 900
LIMIT_BYTES = 4 * 1024 ** 3


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise RuntimeError(reason)


def render(value: dict) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def design() -> dict:
    return {
        "study": "Z1-H",
        "source": "SBCSAE CHAT, UCSB, Parts 1–4",
        "archive_sha256": SBC_ARCHIVE_SHA256,
        "python": "3.11.11",
        "unicode": "14.0.0",
        "numpy": "2.2.6",
        "first": {"inclusive_ids": [1, 46], "seed": 301201},
        "reserved": {"inclusive_ids": [47, 60], "seed": 301202},
        "bootstrap_draws": 10000,
        "interval_quantiles": [0.0125, 0.9875],
        "direction": "fewer adjacent matches under observation than conditional expectation",
        "files_sha256": {name: sha(ROOT / name) for name in BOUND},
    }


def write_new(path: Path, data: dict) -> None:
    body = render(data)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(body)


def check_design() -> dict:
    pinned = json.loads(SEAL.read_text(encoding="utf-8"))
    require(design() == pinned, "Source or code does not match the sealed design.")
    return pinned


def peak_bytes() -> int:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Memory(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD),
                        ("peak", ctypes.c_size_t), ("rest", ctypes.c_size_t * 7)]

        get_handle = ctypes.windll.kernel32.GetCurrentProcess
        get_handle.restype = wintypes.HANDLE
        memory = Memory()
        memory.cb = ctypes.sizeof(memory)
        success = ctypes.windll.psapi.GetProcessMemoryInfo(
            wintypes.HANDLE(get_handle()), ctypes.byref(memory), memory.cb)
        require(bool(success), "Peak working set unavailable.")
        return int(memory.peak)

    import resource
    factor = 1 if sys.platform == "darwin" else 1024
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * factor


def check_budget(started: float) -> None:
    require(time.monotonic() - started < LIMIT_SECONDS, "Source-pass time budget exhausted.")
    require(0 < peak_bytes() < LIMIT_BYTES, "Source-pass working-set budget exhausted.")


def reverse_check(words, *, exact=False):
    """Price future adjacent hits of each released pair, moving backward in time.

    This independent calculation has no forward stock moment or lag history.
    At a free slot, both particular copies survive with probability (B-2)/B.
    At a debut, charge the remaining value to all new same-type ordered pairs.
    """
    frequencies = Counter(words)
    steps = []
    seen = set()
    stock = 0
    for w in words:
        if w in seen:
            require(stock > 0, "Nonpositive pool.")
            steps.append((stock, 0))
            stock -= 1
        else:
            seen.add(w)
            released = frequencies[w] - 1
            steps.append((0, released))
            stock += released
    require(stock == 0, "Incomplete inventory.")
    expected = Fraction() if exact else 0.0
    future = expected
    next_pool = 0
    for pool, released in reversed(steps):
        if pool:
            future *= Fraction(max(0, pool - 2), pool) if exact else max(0, pool - 2) / pool
            if next_pool:
                require(next_pool + 1 == pool, "Nonconsecutive pool sizes.")
                future += Fraction(1, pool * next_pool) if exact else 1 / (pool * next_pool)
        else:
            expected += released * (released - 1) * future
            if next_pool:
                expected += Fraction(released, next_pool) if exact else released / next_pool
        next_pool = pool
    return expected


def controls() -> None:
    from itertools import product
    from bench_harness.word_order import analyze

    oracle = json.loads((STORE / "order_controls.json").read_text(encoding="utf-8"))
    require(oracle == check_controls(), "Saved finite oracle failed.")
    for n in range(1, 9):
        for symbols in product(range(3), repeat=n):
            exact = analyze(symbols, [1], exact=True).lags[1].fixed_first
            require(reverse_check(symbols, exact=True) == exact, "Reverse expectation disagrees.")
    require(reverse_check("aaabbb", exact=True) != reverse_check("aababb", exact=True),
            "Ignoring first positions was not detected.")


def aggregate_check(records, report: dict) -> None:
    lag = report["lags"]["1"]
    observed = sum(sum(a == b for a, b in zip(d.words, d.words[1:])) for d in records)
    pairs = sum(len(d.words) - 1 for d in records)
    baseline = math.fsum(
        sum(k * (k - 1) for k in Counter(d.words).values()) / len(d.words) for d in records)
    reference = math.fsum(reverse_check(d.words) for d in records)
    require(report["recording_count"] == len(records), "Lost a recording.")
    require(report["word_count"] == pairs + len(records), "Word total mismatch.")
    require(observed == lag["observed_count"] and pairs == lag["opportunities"],
            "Adjacent pairs disagree.")
    for key, value in (("m0_expected_count", baseline), ("m1_expected_count", reference)):
        require(math.isclose(value, lag[key], rel_tol=1e-11, abs_tol=1e-9),
                "Aggregate adjacent expectation disagrees.")


def measure(archive: Path, pinned: dict) -> dict:
    import numpy as np
    from bench_harness.speech_summary import summarize_recordings

    require(".".join(map(str, sys.version_info[:3])) == pinned["python"]
            and unicodedata.unidata_version == pinned["unicode"] and np.__version__ == pinned["numpy"],
            "Use the sealed interpreter, Unicode tables and NumPy release.")
    start = time.monotonic()
    source = read_corpus(archive)
    sets = {}
    for key in ("first", "reserved"):
        lower, upper = pinned[key]["inclusive_ids"]
        group = []
        for number in range(lower, upper + 1):
            check_budget(start)
            record = next(source)
            require(record.recording == f"SBC{number:03d}", "Changed recording order.")
            require(len(record.words) > 32 and not record.audit["opaque_fields"],
                    "Unexpected exclusions or unavailable lags.")
            group.append(record)
        result = summarize_recordings(iter(group), pinned[key]["seed"])
        aggregate_check(group, result)
        sets[key] = result
        check_budget(start)
    require(next(source, None) is None, "Unexpected additional recording.")
    print(f"Source pass {time.monotonic()-start:.3f} s, peak working set {peak_bytes()} bytes.")
    return {
        "study": "Z1-H",
        "design_sha256": sha(SEAL),
        "unit": "one recording, retained word positions in CHAT file order",
        "sets": sets,
        "independent_adjacent_expectations_agree": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seal", action="store_true", help="write a new design before any source pass")
    mode.add_argument("--controls", action="store_true", help="finite and reverse checks only")
    mode.add_argument("--write", type=Path, metavar="ZIP", help="create aggregate report once")
    mode.add_argument("--check", type=Path, metavar="ZIP", help="replay against the published result")
    args = parser.parse_args()
    if args.seal:
        write_new(SEAL, design())
        print("Created design", sha(SEAL))
        return
    pinned = check_design()
    started = time.monotonic()
    controls()
    print(f"Verified 9,840 finite cases and reverse checks in {time.monotonic()-started:.3f} s.")
    if args.controls:
        return
    if args.write and OUTPUT.exists():
        raise FileExistsError("An aggregate record already exists. Use --check.")
    report = measure(args.write or args.check, pinned)
    if args.write:
        write_new(OUTPUT, report)
    else:
        require(OUTPUT.read_text(encoding="utf-8") == render(report),
                "Aggregate record differs. Do not overwrite it.")
    print("Aggregate SHA-256", sha(OUTPUT))


if __name__ == "__main__":
    main()
