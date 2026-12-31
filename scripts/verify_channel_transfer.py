"""Arithmetic replay of the published channel test without audio or scientific libraries."""
from hashlib import sha256
from itertools import product
import json
from math import fsum
from statistics import median
from pathlib import Path


def ensure(flag):
    if not flag:
        raise ValueError("Inconsistent transfer evidence")


def near(observed, expected):
    ensure(abs(observed - expected) < 1e-7)


def check_comparison(meeting, condition):
    result = meeting[condition]
    rows = result["assignments"]
    ensure(len(rows) == len(meeting["channel_map"]))
    effects = []
    for i, row in enumerate(rows):
        plus, minus = row["flagged"], row["unflagged"]
        ensure(i == row["rotation"] and plus["n"] + minus["n"] == meeting["eligible_pairs"])
        for cell in (plus, minus):
            ensure(0 <= cell["matches"] <= cell["n"] and 0 <= cell["expected"] <= cell["n"])
        if not plus["n"] or not minus["n"]:
            ensure(row["D"] is None)
            effects.append(None)
            continue
        delta = (plus["matches"]-plus["expected"])*minus["n"] - (minus["matches"]-minus["expected"])*plus["n"]
        effect = 10000 * delta / (plus["n"]*minus["n"])
        near(row["D"], effect)
        effects.append(effect)
    if None in effects:
        ensure(result["A"] is None and result["W"] is None)
        return {"A": None, "W": None}
    advantages = [effects[0]-other for other in effects[1:]]
    near(result["A"], fsum(advantages)/len(advantages))
    near(result["W"], min(advantages))
    return {"A": result["A"], "W": result["W"]}


def check_summary(summary, groups, values):
    ensure(len(groups) == 7)
    support = 0
    means = []
    for cohort, row in zip(groups, summary["groups"], strict=True):
        valid = {k: values[k] for k in cohort if values[k] is not None}
        ensure(cohort == row["meetings"] and row["supported"] == valid)
        ensure(bool(valid))
        support += len(valid)
        means.append(fsum(valid.values())/len(valid))
        near(row["mean"], means[-1])
    near(summary["median"], median(means))
    wins = sum(x > 1e-8 for x in means)
    losses = sum(x < -1e-8 for x in means)
    ensure(summary["positive"] == wins and summary["negative"] == losses and summary["ties"] == 7-wins-losses)
    scheduled = sum(map(len, groups))
    ensure(summary["n_scheduled"] == scheduled and summary["n_supported"] == support)
    ensure(summary["complete"] == (support == scheduled))
    tail = sum(sum(x) >= wins for x in product((0, 1), repeat=7))/128 if support == scheduled else None
    ensure(summary["p"] == tail)


def verify(root):
    phase = root/"data/phase1"
    design = (phase/"transfer_design.json").read_bytes()
    spec = json.loads(design)
    result = json.loads((phase/"transfer.json").read_bytes())
    ensure(sha256(design).hexdigest() == result["design"])
    for path, digest in spec["files"].items():
        ensure(sha256((root/path).read_bytes()).hexdigest() == digest)
    scope = result["scope"]
    records = result["meetings"]
    ensure(scope == spec["scope"] and result["calibration_reproduced"])
    ids = scope["calibration"] + sum(scope["held"], [])
    ensure(len(ids) == len(set(ids)) == 26 and set(ids) == set(records) and len(scope["calibration"]) == 4)
    ensure(scope["clean"] == [[k for k in g if k not in ("EN2005a","EN2006a")] for g in scope["held"]])
    for k, m in records.items():
        ensure(m["status"] == "measured" and m["channel_map"] == spec["recordings"][k]["channel_map"])
        counts = m["overlap"]
        ensure(counts["onsets"] == counts["isolated"] + counts["shared"] + counts["unassessable"])
        for u, v in zip(m["raw"]["assignments"], m["isolated"]["assignments"], strict=True):
            for field in ("n", "matches"):
                ensure(v["flagged"][field] <= u["flagged"][field])
                ensure(sum(u[s][field] for s in ("flagged","unflagged")) ==
                       sum(v[s][field] for s in ("flagged","unflagged")))
    advance = True
    for kind in ("raw", "isolated"):
        values = {k: check_comparison(m, kind) for k, m in records.items()}
        for panel, subset in (("all","held"), ("clean","clean")):
            report = result["panels"][kind][panel]
            for name in ("A", "W"):
                check_summary(report[name], scope[subset], {k: x[name] for k, x in values.items()})
            ensure(report["complete"] == (report["A"]["complete"] and report["W"]["complete"]))
            advance &= report["complete"] and report["A"]["p"] < .05 and report["W"]["median"] > 0
    return result, advance


if __name__ == "__main__":
    _, decision = verify(Path(__file__).resolve().parents[1])
    print("Verified meeting comparisons and 128 sign patterns. Advance to equation search:", decision)
