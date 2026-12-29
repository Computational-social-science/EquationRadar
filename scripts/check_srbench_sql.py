"""Alternative recount with SQL joins and flags reconstructed from source fields."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

DATA = Path(__file__).resolve().parents[1] / "data"
KEY = "ec4d843c511d957d3f97f2497045d94b71da4095da486eab4d1cfad4ef0a73ad"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def read_rows(db, source):
    from pyarrow import ipc
    import pyarrow as pa

    check(sha256(source.read_bytes()).hexdigest() == KEY, "source mismatch")
    cols = ["dataset", "algorithm", "target_noise", "random_state", "r2_test",
            "symbolic_error_is_zero", "symbolic_error_is_constant",
            "symbolic_fraction_is_constant", "simplified_symbolic_model",
            "symbolic_solution", "data_group"]
    db.execute("""CREATE TABLE trials (task, arm, noise, seed, r2, zero, offset, scale, model,
               recorded, domain, PRIMARY KEY(task, arm, noise, seed))""")
    with pa.memory_map(str(source), "r") as f:
        ipc_reader = ipc.open_file(f)
        for i in range(ipc_reader.num_record_batches):
            batch = ipc_reader.get_batch(i).select(cols)
            db.executemany("INSERT INTO trials VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                           zip(*(x.to_pylist() for x in batch.columns)))
    db.execute("""CREATE VIEW v AS SELECT *,
               ((zero OR offset OR scale) AND model IS NOT NULL AND model NOT IN ('0','nan')) AS sym,
               COALESCE(r2 > 0.999 AND r2 < 1e999,0) AS fit FROM trials""")
    check(db.execute("SELECT count(*) FROM v").fetchone()[0] == 69088, "input size")
    check(db.execute("""SELECT count(*) FROM v WHERE recorded != sym OR
                      (instr(task, 'feynman')>0) != (domain='Feynman')""").fetchone()[0] == 0,
          "authors' symbolic rule or target family differs")


def verify(db):
    with (DATA / "srbench_2021.csv").open(encoding="utf-8") as file:
        by_key = {(r["domain"], r["method"], float(r["noise"]), r["metric"]): r
                  for r in csv.DictReader(file)}
    db.execute("""CREATE TEMP TABLE overlap AS SELECT task, seed, noise FROM trials
        GROUP BY task, seed, noise HAVING COUNT(*)=14""")
    db.execute("CREATE INDEX overlap_index ON overlap(task, seed, noise)")
    rows = db.execute("""SELECT domain,arm,v.noise,count(*),sum(sym),sum(fit),
               count(o.task),sum(iif(o.task IS NULL,0,sym)),sum(iif(o.task IS NULL,0,fit))
               FROM v LEFT JOIN overlap o USING(task,seed,noise) GROUP BY domain,arm,v.noise""")
    count = 0
    for group, method, noise, n, sym, fit, m, a, b in rows:
        for metric, hits, joint in [("symbolic", sym, a), ("fit", fit, b)]:
            r = by_key.pop((group, method, noise, metric))
            planned = 1160 if group == "Feynman" else 140
            expect = (planned, n, hits, planned-n, m, joint)
            check(tuple(int(r[x]) for x in ("planned", "present", "hits", "missing", "shared_n",
                                             "shared_hits")) == expect, "group counts")
            for field, val in (("observed", hits/n), ("lower", hits/planned),
                               ("upper", 1-(n-hits)/planned)):
                check(abs(float(r[field])-val) < 1e-14, "group rates")
            count += 1
    check(count == 224 and not by_key, "group coverage")
    doc = json.loads((DATA / "srbench_2021_pairs.json").read_text(encoding="utf-8"))
    check(doc["sha256"] == KEY and len(doc["pairs"]) == 8, "pairs metadata")
    for p in doc["pairs"]:
        check((p["left"], p["right"]) == ("AIFeynman", "Operon"), "pair identity")
        params = (p["domain"], p["noise"])
        for metric, field in (("symbolic", "sym"), ("fit", "fit")):
            q = f"""SELECT count(*), count(DISTINCT a.task), sum(a.{field}), sum(b.{field}),
                 sum(a.{field} AND b.{field}), sum(a.{field} AND NOT b.{field}),
                 sum(NOT a.{field} AND b.{field}), sum(NOT a.{field} AND NOT b.{field})
                 FROM v a JOIN v b USING(task,seed,noise)
                 WHERE a.arm='AIFeynman' AND b.arm='Operon' AND a.domain=? AND a.noise=?"""
            z = p[metric]
            check(db.execute(q, params).fetchone() == (p["shared_n"], p["shared_targets"],
                  z["left_hits"], z["right_hits"], z["both"], z["left_only"],
                  z["right_only"], z["neither"]), "pair counts")
            q = f"""SELECT sum(iif(arm='AIFeynman',{field},-{field})),
                  sum(arm='AIFeynman'),sum(arm='Operon') FROM v
                  WHERE arm IN ('AIFeynman','Operon') AND domain=? AND noise=?"""
            diff, left, right = db.execute(q, params).fetchone()
            check((p["left_n"], p["right_n"]) == (left, right), "attempt totals")
            check(z["min_diff"] == diff+right-p["planned"]
                  and z["max_diff"] == diff+p["planned"]-left, "pair bounds")


def aggregate_by_target(db):
    """Reproduce the target-weighting step of the source notebook separately."""
    return db.execute("""WITH scores AS (SELECT arm, task, AVG(sym) as rate FROM v
         WHERE domain='Feynman' AND noise=0 AND arm IN ('GP-GOMEA','AIFeynman','Operon')
         GROUP BY arm, task)
         SELECT arm,COUNT(*),AVG(rate) FROM scores GROUP BY arm ORDER BY arm""").fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feather", type=Path)
    args = parser.parse_args()
    with sqlite3.connect(":memory:") as db:
        read_rows(db, args.feather)
        verify(db)
        print("Rebuilt flags and counts for 69,088 rows, 224 summaries and 8 paired panels")
        print("Noiseless Feynman, equal weight per available target", aggregate_by_target(db))


if __name__ == "__main__":
    main()
