"""Offline speaker and word-position evidence. Never reconstruct missing rows."""

from __future__ import annotations

import csv
import hashlib
from html import escape
from io import StringIO
import json
import math

if __package__:
    from .position_vector import vector
else:
    from position_vector import vector

SPEAKER_SHA = "fb3ce5230410406d260a5b8a5b2d381800cbcee348cae2faca4c14d257a93eb8"
SUPPORT_SHA = "ca9b0145116e8f1112e5f359cb0b749efabbd5ae961d5f71c9730f30ae2e6126"
SCORE_SHA = "1898577ef0025305cd3fac96f8568b1f6a7fb5b12c821a85f26455d1d3ebc332"
SETS = ("first", "reserved")
ARMS = {"position": "Position and M2", "crossings": "Position, M2 and tier crossings"}
METHODS = {
    "mean": "Training mean", "m1": "M1 · word counts and debuts",
    "m2": "M2 · speaker counts and debuts", "linear_no_position": "OLS without position",
    "linear": "OLS", "pysr": "PySR", "aifeynman": "AI Feynman 2.0", "operon": "Operon",
}


def checked(path, expected):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError(f"Reviewed release differs for {path.name}.")
    return content


def artifact(root, name, expected):
    return json.loads(checked(root / "data/phase1" / name, expected))


def verify_manifest(root, name, expected):
    seal = artifact(root, name, expected)
    for path, digest in seal["files_sha256"].items():
        checked(root / path, digest)
    return seal


def ensure(ok):
    if not ok:
        raise ValueError("Inconsistent recording or position evidence.")


def agrees(x, y):
    ensure(math.isclose(x, y, abs_tol=1e-8, rel_tol=1e-12))


def speaker_input(root, baseline):
    result = artifact(root, "speaker.json", SPEAKER_SHA)
    support = artifact(root, "speaker_support.json", result["support_sha256"])
    design = verify_manifest(root, "speaker_design.json", result["design_sha256"])
    ensure(design["study"] == result["study"] == support["study"] == "Z1-H.speaker"
           and result["strict_status"] == "stopped_reversed_mark"
           and support["design_sha256"] == result["design_sha256"]
           and set(result["sets"]) == set(support["sets"]) == set(SETS))
    for key in SETS:
        group = result["sets"][key]
        one, prior = group["lags"]["1"], baseline[key]["lags"]["1"]
        bins, n = group["position_bins"], one["opportunities"]
        ensure(group["recording_count"] == baseline[key]["recording_count"]
               and group["word_count"] == baseline[key]["word_count"]
               and n == prior["opportunities"] == sum(b["pairs"] for b in bins)
               and one["observed_count"] == prior["observed_count"] == sum(b["matches"] for b in bins)
               and len(bins) == 10)
        for i, b in enumerate(bins, 1):
            ensure(b["bin"] == i and b["recordings"] == group["recording_count"]
                   and 0 <= b["matches"] <= b["pairs"] and 0 <= b["tier_crossing_fraction"] <= 1)
        delta = 10_000 * (one["observed_count"] - one["m2_expected_count"]) / n
        agrees(delta, one["deviation_vs_m2_per_10000"])
        agrees(delta - prior["deviation_vs_m1_per_10000"],
               group["paired_shift"]["deviation_m2_minus_m1_per_10000"])
        variation = support["sets"][key]
        for rule in ("tier", "segment"):
            limits = group["contributions_per_10000"][rule]
            for end in (0, 1):
                agrees(limits["within_unit"][end] + limits["across"][1-end], delta)
                agrees(limits["across_units_same_speaker"][end] + limits["across_speakers"][end],
                       limits["across"][end])
            for side in ("within", "across"):
                stats = variation[rule][side]
                ensure(0 <= stats["movable_pairs"] <= stats["pairs"] <= n
                       and stats["sufficient"] == (min(stats["increase"], stats["decrease"]) >= 2))
        adequate = all(variation[r][s]["sufficient"] for r in ("tier", "segment")
                       for s in ("within", "across"))
        ensure(variation["sufficient"] == adequate
               and adequate == (group["decision"] != "insufficient_variation"))
    return result["sets"], support["sets"]


def speaker_columns():
    return ["m2_total_per_10000", "m2_nominal_97_5_lower", "m2_nominal_97_5_upper",
            "paired_m2_minus_m1", "paired_nominal_97_5_lower", "paired_nominal_97_5_upper",
            "m2_within_lower", "m2_within_upper", "m2_across_lower", "m2_across_upper",
            "m2_omit_within_lower", "m2_omit_within_upper", "m2_omit_across_lower",
            "m2_omit_across_upper", "recordings_with_known_boundaries",
            "within_increase_recordings", "within_decrease_recordings",
            "across_increase_recordings", "across_decrease_recordings",
            "m2_sufficient_variation", "m2_joint_decision_in_set"]


def speaker_fields(item, support, rule):
    one = item["lags"]["1"]
    pair = item["paired_shift"]
    limits = item["contributions_per_10000"][rule]
    omitted = item["boundaries"]["leave_one_out_per_10000"][rule]
    gate = support[rule]
    return [one["deviation_vs_m2_per_10000"], *one["bootstrap_interval_per_10000"],
            pair["deviation_m2_minus_m1_per_10000"], *pair["bootstrap_interval_per_10000"],
            *limits["within_unit"], *limits["across"], *omitted["within"], *omitted["across"],
            gate["certified_recordings"], gate["within"]["increase"], gate["within"]["decrease"],
            gate["across"]["increase"], gate["across"]["decrease"],
            support["sufficient"], item["decision"]]


def _check_score(values, position):
    ensure(set(values) == {"by_bin", "rmse", "mae", "curve_rmse", "between_recording_rmse", "outside"}
           and len(values["by_bin"]) == 10
           and all(math.isfinite(v) for v in values["by_bin"])
           and 0 <= values["outside"] <= position[0]["recordings"] * 10)
    agrees(values["rmse"]**2, values["curve_rmse"]**2 + values["between_recording_rmse"]**2)
    agrees(values["curve_rmse"]**2,
           math.fsum((p - b["observed"])**2 for p, b in zip(values["by_bin"], position, strict=True)) / 10)
    ensure(0 <= values["mae"] <= values["rmse"] + 1e-8)


def _verify_quartiles(numbers, reported):
    ordered = sorted(numbers)
    ensure(len(ordered) in (1, 5))
    for key, index in (("q1", 1), ("median", 2), ("q3", 3)):
        agrees(ordered[index if len(ordered) == 5 else 0], reported[key])


def _verify_groups(rows, report):
    for arm, methods in report["arms"].items():
        ensure(set(methods) == set(METHODS) - {"mean", "m1", "m2"})
        for method, group in methods.items():
            attempts = [r for r in rows if (r["record"]["arm"], r["record"]["method"]) == (arm, method)]
            successful = [r for r in attempts if r["status"] == "ok"]
            ensure(len(attempts) == group["planned"] and len(successful) == group["scored"])
            metrics = [r["metrics"]["reserved"] for r in successful]
            ensure(group["outside"] == sum(m["outside"] for m in metrics)
                   and group["outside_training"] == sum(r["metrics"]["first"]["outside"] for r in successful)
                   and group["scored_predictions"] == 140 * len(successful))
            _verify_quartiles([r["record"]["fit"]["elapsed_s"] for r in attempts], group["wall_sec_all_attempts"])
            for field in ("rmse", "mae", "curve_rmse", "between_recording_rmse"):
                if len(attempts) == len(successful):
                    _verify_quartiles([m[field] for m in metrics], group[field])
                else:
                    ensure(group[field] is None)
            for value in group["contrasts"].values():
                ensure(value["recordings"] == 14 and value["draws"] == 10000)
                agrees(value["difference"], value["left_rmse"] - value["right_rmse"])
                agrees(value["left_rmse"]**2, math.fsum(m["rmse"]**2 for m in metrics) / len(metrics))


def position_input(root, groups):
    report = artifact(root, "position_summary.json", SCORE_SHA)
    design = verify_manifest(root, "position_design.json", report["design_sha256"])
    ledger = artifact(root, "position_fit_seal.json", report["ledger_sha256"])
    raw = checked(root / "data/phase1/position_trials.jsonl", report["trials_sha256"])
    trials = [json.loads(line) for line in raw.splitlines()]
    ensure(report["speech_sha256"] == SPEAKER_SHA and ledger["design_sha256"] == report["design_sha256"]
           and len(trials) == report["total_attempts"] == len(design["schedule"]) == 34
           and report["total_scored"] == sum(row["status"] == "ok" for row in trials)
           and set(report["arms"]) == set(ARMS))
    for key in SETS:
        ensure(groups[key]["matrix_sha256"] == report["matrix_sha256"][key])
        for trial in report["controls"].values():
            _check_score(trial[key], groups[key]["position_bins"])
        for field in ("m1", "m2"):
            for k, bin_ in enumerate(groups[key]["position_bins"]):
                agrees(bin_[field], report["controls"][field][key]["by_bin"][k])
    series = [{"method": "mean", "status": "ok", "arm": "both", "seed": None,
               **{key: report["controls"]["mean"][key]["by_bin"] for key in SETS}}]
    for trial, task, entry in zip(trials, design["schedule"], ledger["records"], strict=True):
        record = trial["record"]
        encoded = (json.dumps(record, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()
        ensure(hashlib.sha256(encoded).hexdigest() == entry["training_record_sha256"]
               and all(record[k] == value for k, value in task.items())
               and record["commit_sha"] == ledger["commit_sha"]
               and record["run_id"] == entry["run_id"] and record["fit"]["status"] == entry["status"]
               and record["train_sha256"] == ledger["train_sha256"] == groups["first"]["matrix_sha256"])
        for key, metrics in trial["metrics"].items():
            _check_score(metrics, groups[key]["position_bins"])
        ok = trial["status"] == "ok"
        ensure(ok == (set(trial["metrics"]) == set(SETS)))
        if not ok:
            expected = {"first"} if trial["status"] == "undefined_on_comparison" else set()
            ensure(set(trial["metrics"]) == expected)
        series.append({**{k: task[k] for k in ("arm", "method", "seed")}, "status": trial["status"],
                       **{key: trial["metrics"][key]["by_bin"] if ok else None for key in SETS}})
    _verify_groups(trials, report)
    data = {"sets": {key: groups[key]["position_bins"] for key in SETS}, "series": series}
    return data, report, trials


def position_csv(data, trials):
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["set", "position_bin", "start_fraction", "end_fraction", "recordings",
                     "eligible_pairs", "observed_matches", "mean_observed_per_10000",
                     "mean_m1_per_10000", "mean_m2_per_10000", "mean_tier_crossing_fraction",
                     "training_mean", *[t["record"]["run_id"] for t in trials]])
    for key, bins in data["sets"].items():
        for k, item in enumerate(bins):
            writer.writerow([key, k+1, k/10, (k+1)/10, item["recordings"], item["pairs"], item["matches"],
                             item["observed"], item["m1"], item["m2"], item["tier_crossing_fraction"],
                             *[line[key][k] if line[key] is not None else None for line in data["series"]]])
    return output.getvalue()


def score_csv(trials):
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    metrics = ("rmse", "mae", "curve_rmse", "between_recording_rmse", "outside")
    writer.writerow(["run_id", "arm", "method", "seed", "fit_status", "score_status", "failure",
                     "wall_sec", "limit_sec", "ast_nodes",
                     *[key+"_"+k for key in SETS for k in metrics]])
    for item in trials:
        r = item["record"]
        writer.writerow([r["run_id"], r["arm"], r["method"], r["seed"], r["fit"]["status"],
                         item["status"], r["fit"].get("reason", "" if item["status"] == "ok" else item["status"]),
                         r["fit"]["elapsed_s"],
                         r["wall_limit_sec"], r["ast_nodes"],
                         *[item["metrics"].get(key, {}).get(k) for key in SETS for k in metrics]])
    return output.getvalue()


def signed(value):
    return f"{value:+.2f}".replace("-", "−")


def _stat(field):
    if not field:
        return "Incomplete"
    return f'{field["median"]:.2f}'


def _contrast(pair):
    if pair is None:
        return "Unavailable"
    lo, hi = pair["interval_95"]
    return f'{signed(pair["difference"])} <span>({signed(lo)} to {signed(hi)})</span>'


def _performance(arm, report):
    entries = []
    for key, title in METHODS.items():
        if key in report["controls"]:
            item = report["controls"][key]["reserved"]
            values = [title, "Fixed", f'{item["rmse"]:.2f}', f'{item["curve_rmse"]:.2f}',
                      f'{item["mae"]:.2f}', f'{item["outside"]} / 140', "—"]
        else:
            item = report["arms"][arm][key]
            quartiles = item["rmse"]
            spread = (f' <span>({quartiles["q1"]:.2f}–{quartiles["q3"]:.2f})</span>'
                      if quartiles and item["planned"] > 1 else "")
            outside = (f'{item["outside"]} / {item["scored_predictions"]}'
                       if item["scored_predictions"] else "Unavailable")
            values = [title, f'{item["scored"]} / {item["planned"]}', _stat(quartiles)+spread,
                      _stat(item["curve_rmse"]), _stat(item["mae"]), outside,
                      _stat(item["wall_sec_all_attempts"])]
        cells = "".join(f"<td>{v}</td>" for v in values[1:])
        entries.append(f'<tr data-solver="{key}"><th scope="row">{values[0]}</th>{cells}</tr>')
    return f"""<div class="ep-panel" data-arm="{arm}">
    <div class="ep-scroll" tabindex="0" role="region" aria-label="{ARMS[arm]} on 14 recordings">
    <table class="ep-table"><caption>Part 4 comparison · {ARMS[arm]}</caption>
    <thead><tr><th scope="col">Method</th><th scope="col">Scored</th>
    <th scope="col">Recording RMSE (IQR)</th><th scope="col">Mean curve RMSE</th>
    <th scope="col">MAE</th><th scope="col">Out of range</th><th scope="col">Median time (s)</th></tr></thead>
    <tbody>{''.join(entries)}</tbody></table></div></div>"""


def _paired_tables(report):
    rows = []
    for name in report["arms"]["crossings"]:
        pair = report["crossings_minus_position"][name]
        omit = "Unavailable"
        if pair is not None:
            omit = " to ".join(map(signed, pair["omission_range"]))
        rows.append(f'<tr><th scope="row">{METHODS[name]}</th><td>{_contrast(pair)}</td>'
                    f'<td>{omit}</td></tr>')
    against = []
    for arm, methods in report["arms"].items():
        entries = []
        for name in ("pysr", "aifeynman", "operon"):
            row = methods[name]
            cells = "".join(f'<td>{_contrast(row["contrasts"].get(ref))}</td>'
                            for ref in ("mean", "m2", "linear"))
            follow = {"incomplete": "Incomplete", "invalid_rate": "Invalid rate",
                      "missing_comparator": "Missing comparator",
                      "independent_follow_up": "Test independently",
                      "no_consistent_gain": "No consistent gain"}[row["follow_up"]]
            entries.append(f'<tr><th scope="row">{METHODS[name]}</th>{cells}<td>{follow}</td></tr>')
        ols = methods["linear"]["contrasts"].get("linear_no_position")
        against.append(f"""<div class="ep-contrast" data-arm="{arm}">
        <div class="ep-scroll" tabindex="0" role="region" aria-label="{ARMS[arm]} contrasts">
        <table class="ep-table"><caption>{ARMS[arm]} · pooled RMSE difference (95% interval)</caption>
        <thead><tr><th>Solver</th><th>vs training mean</th><th>vs M2</th>
        <th>vs OLS</th><th>Follow-up</th></tr></thead><tbody>{''.join(entries)}</tbody></table></div>
        <p>Including position in OLS changed RMSE by {_contrast(ols)}.</p></div>""")
    return f"""<details class="ep-extra"><summary>Do the same recordings favour an extra input or a solver?</summary>
    <p>Negative differences favour the model with crossings in the first table and the named solver
    in the next. Each comparison pools squared errors across runs before taking a square root.
    The intervals resample all ten bins of each recording together in 10,000 paired draws.</p>
    <div class="ep-scroll" tabindex="0" role="region" aria-label="Crossing input contrasts">
    <table class="ep-table"><caption>Adding the tier crossing fraction · Part 4</caption>
      <thead><tr><th>Model</th><th>RMSE change (95% interval)</th><th>Single-omission range</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table></div>{''.join(against)}
    <p>These exploratory intervals condition on the fitted models. The follow-up rule
    also requires every scheduled score, predictions in range and consistent gains after every omission.</p>
    </details>"""


def _equations(trials):
    entries = []
    for trial in trials:
        rec = trial["record"]
        out = rec["fit"]
        seed = rec["seed"] if rec["method"] in ("pysr", "aifeynman", "operon") else 0
        variables = {"x0": "position", "x1": "M2 rate", "x2": "crossing fraction"}
        mapping = ", ".join(f"x{i} = {variables[v]}" for i, v in enumerate(rec["inputs"]))
        label = f'{ARMS[rec["arm"]]} · {seed}' if seed else ARMS[rec["arm"]]
        if trial["status"] == "ok":
            value = trial["metrics"]["reserved"]
            row_error = value["rmse"]
            curve = value["curve_rmse"]
            text = (f'{rec["ast_nodes"]} nodes · {out["elapsed_s"]:.2f} s · '
                    f'{value["outside"]} / 140 out of range · '
                    f'Part 4 RMSE {row_error:.2f} across rows and {curve:.2f} on the curve')
            if row_error:
                share = value["between_recording_rmse"]**2 / row_error**2
                text += f' · {100*share:.1f}% of squared error lies between recordings at the same bin'
        else:
            reason = escape(out.get("reason", trial["status"].replace("_", " ")))
            text = f'{reason} · {out["elapsed_s"]:.2f} s'
        expr = escape(out.get("formula", "No expression returned"))
        entries.append(f'<div class="ep-fit" data-arm="{rec["arm"]}" data-seed="{seed}">'
                       f'<h4>{METHODS[rec["method"]]} · {label}</h4>'
                       f'<samp>{expr}</samp><span>{mapping}</span><span>{text}</span></div>')
    return ('<details class="ep-extra"><summary>Inspect fitted equations and failed runs</summary>'
            '<p>Each equation uses the inputs listed below it. OLS ran once per input set. The seed '
            'selector changes the three search methods. Between-recording error is the variance of signed errors in each bin, averaged over bins. The trial file retains full precision.</p>'
            f'{"".join(entries)}</details>')


def _fallback(data):
    entries = []
    for b in data["sets"]["reserved"]:
        entries.append(f'<tr><th scope="row">{b["bin"]}</th><td>{b["pairs"]:,}</td>'
                       f'<td>{b["observed"]:.2f}</td><td>{b["m1"]:.2f}</td><td>{b["m2"]:.2f}</td></tr>')
    return f"""<noscript><div class="ep-scroll"><table class="ep-table">
      <caption>Mean repeats per 10,000 pairs · Part 4</caption>
      <thead><tr><th>Bin</th><th>Pairs</th><th>Observed</th><th>M1</th><th>M2</th></tr></thead>
      <tbody>{''.join(entries)}</tbody></table></div>
      <p>The downloadable profiles include every fitted curve. Enable scripts to inspect individual bins.</p>
      </noscript>"""


def _diagnostic(root, report):
    check = artifact(root, "position_support.json", SUPPORT_SHA)
    count = check["strictly_outside_training_range"]["x1"]["cells"]
    ensure(count == 1 and check["comparison_cells"] == 140)
    for arm, pool in check["arms"].items():
        for name, row in pool.items():
            recorded = report["arms"][arm][name]
            ensure((row["planned_runs"], row["scored_runs"]) == (recorded["planned"], recorded["scored"]))
            if row["scored_runs"] == row["planned_runs"]:
                agrees(math.sqrt(row["pooled_mse"]), recorded["contrasts"]["mean"]["left_rmse"])
            else:
                ensure(row["pooled_mse"] is None and row["x1_exterior_sse_share"] is None)
    changes = check["crossings_minus_position_pooled_mse"]
    for name, contrast in report["crossings_minus_position"].items():
        if contrast is None:
            ensure(changes[name] is None)
            continue
        entry = changes[name]
        agrees(entry["total"], entry["x1_exterior"] + entry["x1_complement"])
        agrees(entry["total"], contrast["left_rmse"] ** 2 - contrast["right_rmse"] ** 2)
        ensure(entry["x1_complement"] > 0)
    before, after = [check["arms"][arm]["operon"]["x1_exterior_sse_share"] for arm in ARMS]
    ensure(changes["operon"]["total"] < 0)
    return f"""<aside class="ep-insight" aria-label="Post hoc check of Operon errors">
      <strong>One bin in one recording accounts for Operon’s apparent gain.</strong>
      In Part 4, just one of 140 bins had an M2 value outside the training range.
      It accounted for {before:.1%} of Operon’s squared error across five seeds without the crossing
      fraction and {after:.1%} with it. For the other 139 rates together, adding crossings
      increased squared error in all four complete comparisons. This
      <a href="outputs/equation-evaluation-scales.md#how-much-did-one-unusual-bin-in-one-recording-matter">post hoc check</a>
      keeps every observation. <a href="data/phase1/position_support.json">Error contributions</a>
      </aside>"""


def material(root):
    groups = artifact(root, "speaker.json", SPEAKER_SHA)["sets"]
    data, report, trials = position_input(root, groups)
    packed = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    figure = vector(data, report, trials)
    view = (f'<script type="application/json" id="position-data">{packed}</script>'
            '<div id="position-viz"></div>' + _fallback(data)
            + '<div id="ep-scores">' + "".join(_performance(a, report) for a in ARMS)
            + '<p class="ep-foot">Scores always use Part 4. Each of its 14 recordings contributes ten '
              'position bins. The first error column scores all 140 rows. The second scores the ten Part 4 means. Smaller values indicate closer agreement. MAE is mean absolute error. '
              'All errors are in repeats per 10,000 pairs. Complete searches report medians over five seeds '
              'and the interquartile range for recording RMSE. Time includes startup and failed jobs. Missing fits receive no score. '
              'Out of range counts predictions below zero or above 10,000.</p>'
            + _paired_tables(report) + _equations(trials) + '</div>'
            + f'<div class="ep-print">{figure}</div>' + _diagnostic(root, report))
    return view, position_csv(data, trials), score_csv(trials), figure
