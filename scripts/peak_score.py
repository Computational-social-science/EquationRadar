"""Score the archived predictions on exactly the same occupied cells."""

from collections import Counter
import json
from math import fsum, isfinite
from statistics import median

from scripts.peak_cells import DESIGN, WORK, design
from scripts.measure_speech import STORE, require, sha, write_new

METHODS = ("pysr", "operon", "aifeynman")
BASES = ("pooled", "centre", "frequency", "centre_frequency")
PANELS = ("train", "held_A", "held_B")
RESULT = STORE / "peak_results.json"


def key(row, method):
    return (row[0] == 0 if "centre" in method else None,
            row[2] if "frequency" in method else None)


def baseline(train, rows, method):
    n, k = Counter(), Counter()
    for row in train:
        group = key(row, method)
        n[group] += row[3]
        k[group] += row[4]
    default = sum(k.values()) / sum(n.values())
    return [k[g] / n[g] if n[g] else default for g in (key(r, method) for r in rows)]


def score(rows, predictions):
    terms, grouped = [], []
    invalid = 0
    for (_, _, _, n, k), p in zip(rows, predictions, strict=True):
        require(0 <= k <= n and n > 0 and isfinite(p), "Invalid cell.")
        terms.append(k * (1 - p)**2 + (n - k) * p**2)
        grouped.append(n * (p-k/n)**2 + k*(n-k)/n)
        invalid += int(not 0 <= p <= 1)
    total = fsum(terms)
    require(abs(total - fsum(grouped)) <= 1e-9 * max(1, total), "Loss identity failed.")
    return {"mse": total / sum(r[3] for r in rows), "invalid": invalid}


def scored(data, record, predictions):
    if predictions is None:
        return {**record, "valid": False}
    offset = 0
    for name in PANELS:
        end = offset + len(data[name])
        record[name] = score(data[name], predictions[offset:end])
        offset = end
    require(offset == len(predictions), "Missing or extra predictions.")
    record["valid"] = all(record[name]["invalid"] == 0 for name in PANELS)
    record["predictions"] = predictions
    return record


def verdict(records):
    controls = [r for r in records if r["valid"] and r["method"] not in METHODS]
    limits = {p: min(r[p]["mse"] for r in controls) for p in PANELS[1:]}
    out = {}
    for method in METHODS:
        attempts = [r for r in records if r["method"] == method]
        require(sorted(r["seed"] for r in attempts) == [301211, 301212, 301213], "Unexpected jobs.")
        complete = [r for r in attempts if "held_B" in r]
        rates = {p: median(r[p]["mse"] for r in complete) if complete else None
                 for p in PANELS[1:]}
        valid = sum(r["valid"] for r in attempts)
        out[method] = {"complete": len(complete), "valid": valid, "median_loss": rates,
                       "advance": valid == 3 and all(rates[p] < bound for p, bound in limits.items())}
    return {"best_control": limits, "methods": out}


def main():
    require(design() == json.loads(DESIGN.read_bytes()), "Design changed.")
    data = json.loads((WORK/"cells.json").read_bytes())
    fits = json.loads((WORK/"fits.json").read_bytes())
    preds = json.loads((WORK/"predictions.json").read_bytes())
    require(fits["train_sha256"] == sha(WORK/"train.csv")
            and preds["features_sha256"] == sha(WORK/"features.csv"), "CSV mismatch.")
    rows = [row for p in PANELS for row in data[p]]
    records = [scored(data, {"method": name}, baseline(data["train"], rows, name)) for name in BASES]
    for run, pred in zip(fits["records"], preds["records"], strict=True):
        require((run["method"], run["seed"]) == (pred["method"], pred["seed"]), "Run mismatch.")
        fit = run["fit"]
        record = {"method": run["method"], "seed": run["seed"], "status": pred["status"],
                  "formula": fit.get("formula"), "seconds": fit["elapsed_s"],
                  "ast_nodes": run.get("ast_nodes")}
        records.append(scored(data, record, pred.get("values")))
    known = {tuple(r[:3]) for r in data["train"]}
    support = {name: {"cells": len(group), "absent": sum(tuple(r[:3]) not in known for r in group),
                      "windows": sum(r[3] for r in group)//7, "matches": sum(r[4] for r in group)}
               for name, group in data.items()}
    result = {"manifest": sha(DESIGN), "support": support, "cells": data, "records": records,
              "decision": verdict(records), "native": fits["budget_overrides"],
              "runtime_config": fits["runtime_config_sha256"],
              "hashes": {f: sha(WORK/f) for f in ("cells.json", "train.csv", "features.csv",
                                                  "fits.json", "predictions.json")}}
    write_new(RESULT, result)
    print(sha(RESULT))


if __name__ == "__main__":
    main()
