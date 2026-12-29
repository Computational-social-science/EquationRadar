"""Recount public SRBench outcomes by task, method, noise and trial key."""

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path

SOURCE = ("https://media.githubusercontent.com/media/cavalab/srbench/"
          "e5ded4715ed5721703353d3500a2fdb99004faf1/results/ground-truth_results.feather")
DIGEST = "ec4d843c511d957d3f97f2497045d94b71da4095da486eab4d1cfad4ef0a73ad"
N_BYTES = 79038794
DATA = Path(__file__).resolve().parents[1] / "data"
NOISE = (0., .001, .01, .1)
GROUPS = {"Feynman": 116, "Strogatz": 14}
COLUMNS = ["data_group", "dataset", "algorithm", "target_noise", "random_state",
           "feature_noise", "symbolic_solution", "r2_test", "training time (s)"]
METHODS = ("AFP", "AFP_FE", "AIFeynman", "BSR", "DSR", "EPLEX", "FEAT", "FFX",
           "GP-GOMEA", "ITEA", "MRGP", "Operon", "SBP-GP", "gplearn")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    import pyarrow.feather as feather
    require(path.stat().st_size == N_BYTES and sha256(path.read_bytes()).hexdigest() == DIGEST,
            "wrong_public_release")
    data = feather.read_table(path, columns=COLUMNS, memory_map=True, use_threads=False)
    require(data.num_rows == 69088, "release_row_count")
    for batch in data.to_batches(max_chunksize=4096):
        yield from zip(*(c.to_pylist() for c in batch.columns))


def index(rows, groups=GROUPS, methods=METHODS, noise=NOISE, seeds=10):
    panels = defaultdict(dict)
    targets, states = defaultdict(set), set()
    domains = {}
    for group, target, method, level, seed, xnoise, symbolic, r2, seconds in rows:
        require(group in groups and target and method in methods and level in noise
                and xnoise == 0 and type(seed) is int and type(symbolic) is bool,
                "invalid_trial")
        require(domains.setdefault(target, group) == group, "domain_changed")
        key = (target, seed)
        cell = panels[group, level, method]
        require(key not in cell, "duplicate_trial")
        targets[group].add(target)
        states.add(seed)
        fit = r2 is not None and math.isfinite(r2) and r2 > 0.999
        cell[key] = (symbolic, fit, seconds)
    require({k: len(v) for k, v in targets.items()} == groups and len(states) == seeds,
            "wrong_universe")
    return panels


def summaries(cells, groups=GROUPS, methods=METHODS, noise=NOISE, seeds=10):
    rows = []
    for group, targets in groups.items():
        for level in noise:
            planned = targets * seeds
            common = set.intersection(*(set(cells.get((group, level, m), ())) for m in methods))
            for method in methods:
                outcomes = cells.get((group, level, method), {})
                n = len(outcomes)
                require(n <= planned, "wrong_denominator")
                for i, metric in enumerate(("symbolic", "fit")):
                    hits = sum(row[i] for row in outcomes.values())
                    rows.append(dict(domain=group, noise=level, method=method, metric=metric,
                                     planned=planned, present=n, hits=hits, missing=planned-n,
                                     observed=(hits/n if n else None),
                                     lower=hits/planned, upper=(hits+planned-n)/planned,
                                     shared_n=len(common),
                                     shared_hits=sum(outcomes[k][i] for k in common)))
    return rows


def pairs(cells, group, level, planned, left="AIFeynman", right="Operon"):
    a, b = (cells[group, level, m] for m in (left, right))
    keys = sorted(set(a) & set(b))
    out = dict(domain=group, noise=level, left=left, right=right, planned=planned,
               left_n=len(a), right_n=len(b), shared_n=len(keys),
               shared_targets=len({k[0] for k in keys}))
    for i, metric in enumerate(("symbolic", "fit")):
        total_a, total_b = (sum(row[i] for row in arm.values()) for arm in (a, b))
        both = sum(a[k][i] and b[k][i] for k in keys)
        aa = sum(a[k][i] for k in keys)
        bb = sum(b[k][i] for k in keys)
        out[metric] = dict(left_hits=aa, right_hits=bb, both=both, left_only=aa-both,
                           right_only=bb-both, neither=len(keys)-aa-bb+both,
                           min_diff=total_a-total_b-(planned-len(b)),
                           max_diff=total_a-total_b+(planned-len(a)))
    return out


def export(cells):
    rows = summaries(cells)
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    contrasts = [pairs(cells, group, noise, count*10)
                 for group, count in GROUPS.items() for noise in NOISE]
    meta = dict(source=SOURCE, sha256=DIGEST, rows=sum(map(len, cells.values())),
                counts="AI Feynman minus Operon on the same dataset and seed. "
                       "Bounds are differences in counts over all planned trials.",
                pairs=contrasts)
    return {"srbench_2021.csv": out.getvalue(),
            "srbench_2021_pairs.json": json.dumps(meta, indent=2, allow_nan=False) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feather", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    files = export(index(read(args.feather)))
    for name, data in files.items():
        path = DATA / name
        raw = data.encode("utf-8")
        if args.write:
            path.write_bytes(raw)
        require(path.read_bytes() == raw, "SRBench summary drift")
        print(name, sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
