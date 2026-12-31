"""Keep the post-failure diagnostic entirely separate from the sealed pilot."""

import argparse
import json
from statistics import median

from scripts.acoustic_fit import predict, SEEDS
from scripts.peak_score import scored, WORK, RESULT
from scripts.measure_speech import ROOT, STORE, require, sha, write_new
from scripts.verify_peak import verified

OUTPUT = STORE / "acoustic_diagnostic.json"


def summarize(original, ledger):
    require(ledger["train_sha256"] == original["hashes"]["train.csv"], "Training changed.")
    require(ledger["budget_overrides"] == original["native"] and ledger["timeout_sec"] == 240,
            "Changed budget.")
    require(ledger["runtime_config_sha256"] == original["runtime_config"], "Runtime drift.")
    require(ledger["engineering_replay"]["guarded_read"] == "results_gen_sym.dat", "Guard drift.")
    require([r["seed"] for r in ledger["records"]] == list(SEEDS), "Wrong seeds.")
    estimates = predict(ledger, WORK / "features.csv")
    require(estimates["features_sha256"] == original["hashes"]["features.csv"], "Features changed.")
    output = []
    for run, pred in zip(ledger["records"], estimates["records"], strict=True):
        require(run["method"] == "aifeynman", "Wrong solver.")
        fit = run["fit"]
        info = fit.get("diagnostics", {})
        record = {"method": run["method"], "seed": run["seed"], "status": pred["status"],
                  "formula": fit.get("formula"), "seconds": fit["elapsed_s"],
                  "guard_events": info.get("absent_generalized_symmetry_frontiers"),
                  "exception": info.get("exception_site")}
        output.append(scored(original["cells"], record, pred.get("values")))
    losses = {}
    for name in ("held_A", "held_B"):
        values = [r[name]["mse"] for r in output if r["valid"]]
        losses[name] = median(values) if len(values) == len(SEEDS) else None
    return {"scope": "post-failure engineering diagnostic only", "sealed_result": sha(RESULT),
            "source": sha(ROOT/"scripts/acoustic_recovery.py"), "valid": sum(r["valid"] for r in output),
            "median_if_all_valid": losses, "records": output}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger", type=str)
    args = parser.parse_args()
    ledger = ROOT / args.ledger
    outcome = summarize(verified(), json.loads(ledger.read_bytes()))
    outcome["ledger_sha256"] = sha(ledger)
    write_new(OUTPUT, outcome)
    print("Diagnostic", sha(OUTPUT), outcome["valid"], outcome["median_if_all_valid"])


if __name__ == "__main__":
    main()
