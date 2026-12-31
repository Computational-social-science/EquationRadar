"""Verify the released pilot without the recordings, solver runtimes or training logs."""

from hashlib import sha256
import json
from math import fsum, isclose
from pathlib import Path
from statistics import median

from bench_harness.metrics import evaluate, parse_expression

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("train", "held_A", "held_B")


def ensure(ok):
    if not ok:
        raise ValueError("Inconsistent acoustic score record.")


def validate(data):
    rows = [r for k in NAMES for r in data["cells"][k]]
    for name in NAMES:
        current = data["cells"][name]
        counts = [sum(r[3] for r in current if r[0] == d) for d in range(-3, 4)]
        ensure(counts == [data["support"][name]["windows"]] * 7)
        ensure(sum(r[4] for r in current) == data["support"][name]["matches"])
    train = data["cells"]["train"]
    for r in data["records"]:
        method = r["method"]
        if "predictions" not in r:
            ensure(not r["valid"] and r["status"] != "ok")
            continue
        expr = parse_expression(r["formula"], ("x0", "x1", "x2")) if r.get("formula") else None
        for (d, t, f, n, hits), p in zip(rows, r["predictions"], strict=True):
            if expr is not None:
                expected = evaluate(expr, {"x0": d, "x1": t, "x2": f})
            else:
                pool = [a for a in train if ("centre" not in method or (d == 0) == (a[0] == 0))
                        and ("frequency" not in method or a[2] == f)] or train
                expected = sum(a[4] for a in pool) / sum(a[3] for a in pool)
            ensure(isclose(expected, p, abs_tol=1e-12, rel_tol=1e-12))
        ensure(r["valid"] == all(0 <= p <= 1 for p in r["predictions"]))
        offset = 0
        for name in NAMES:
            losses = []
            for _, _, _, n, hits in data["cells"][name]:
                p = r["predictions"][offset]
                losses.extend((int(i < hits) - p)**2 for i in range(n))
                offset += 1
            ensure(isclose(fsum(losses)/len(losses), r[name]["mse"], abs_tol=1e-13))
    for name in NAMES[1:]:
        decision = data["decision"]
        threshold = min(r[name]["mse"] for r in data["records"]
                        if r["method"] not in decision["methods"] and r["valid"])
        ensure(threshold == decision["best_control"][name])
        for method, item in decision["methods"].items():
            runs = [r for r in data["records"] if r["method"] == method]
            vals = sorted(r[name]["mse"] for r in runs if name in r)
            ensure(len(runs) == 3 and len(vals) == item["complete"])
            ensure((median(vals) if vals else None) == item["median_loss"][name])
            ensure(item["valid"] == sum(r["valid"] for r in runs))
            ensure(item["advance"] == (item["valid"] == 3 and all(
                item["median_loss"][p] < decision["best_control"][p] for p in NAMES[1:])))


def verified(root=ROOT):
    phase = root / "data/phase1"
    data = json.loads((phase / "peak_results.json").read_bytes())
    seal = (phase / "peak_design.json").read_bytes()
    ensure(sha256(seal).hexdigest() == data["manifest"])
    for f, expected in json.loads(seal)["rules"].items():
        ensure(sha256((root/f).read_bytes()).hexdigest() == expected)
    validate(data)
    return data


if __name__ == "__main__":
    verified()
    print("All aggregate cells, predictions and expanded binary losses verified.")
