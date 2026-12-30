"""One offline word-order figure and its tables from reviewed recording-set aggregates."""

import csv
import hashlib
from io import StringIO
import json
import math

if __package__:
    from .boundary_ranges import decision, signed_ranges
    from .boundary_tables import EPS, RULES, check_baseline, combine, contribution, residual, views
else:
    from boundary_ranges import decision, signed_ranges
    from boundary_tables import EPS, RULES, check_baseline, combine, contribution, residual, views


BINS = (("within_unit", "Within one transcript unit"),
        ("across_units_same_speaker", "Across units, same speaker code"),
        ("across_speakers", "Speaker code changes"))
GROUPS = (("first", "Parts 1–3"), ("reserved", "Part 4"))


_BOUNDARY_STUDY = "Z1-H.boundary-bounds"
_STRICT_STATUS = "stopped_reversed_mark"
_REVIEWED_BOUNDS_SHA256 = "cb31e1374ba846c2164b39ef77b2c89eafb79e38c43a78702164bf388efaa6fb"


def signed(x):
    return f"{x:+.2f}".replace("-", "−")


def _validate_primary_rate(one, total, key):
    diff = 10000 * (one["observed_count"] - one["m1_expected_count"]) / total
    if not math.isfinite(diff) or not math.isclose(diff, one["deviation_vs_m1_per_10000"], abs_tol=1e-9):
        raise ValueError("Word-study primary rate disagrees with the counts.")
    low, high = one["bootstrap_interval_per_10000"]
    if not -50 <= low < high <= 50:
        raise ValueError("Revisit the figure range.")
    if key == "first" and not (diff > 0 and low > 0):
        raise ValueError("The first set needs a positive primary gap and interval.")
    if key == "reserved" and not low < 0 < high:
        raise ValueError("The reserved set needs an interval that crosses zero.")


def _validate(record, design):
    if record["study"] != "Z1-H":
        raise ValueError("Word study has the wrong identifier.")
    if record["design_sha256"] != hashlib.sha256(design).hexdigest():
        raise ValueError("Word study has the wrong design.")
    groups = record["sets"]
    if groups.keys() != {key for key, _ in GROUPS}:
        raise ValueError("Word study has the wrong recording sets.")
    for key, count, decision in (("first", 46, "contradicts"), ("reserved", 14, "unresolved")):
        group = groups[key]
        parts = group["lag_one_partitions"]
        coverage = parts["coverage"]
        one = group["lags"]["1"]
        total = one["opportunities"]
        if group["recording_count"] != count or group["direction"] != decision:
            raise ValueError("Recheck the interpretation of the word study.")
        if type(total) is not int or total <= 0 or total != group["word_count"] - count:
            raise ValueError("Word study has an invalid primary denominator.")
        if (coverage["status"] != "complete" or coverage["fraction"] != 1
                or coverage["opportunities"] != total or coverage["classified_opportunities"] != total
                or sum(parts[k]["opportunities"] for k, _ in BINS) != total):
            raise ValueError("Word study has incomplete or inconsistent partition coverage.")
        for col in ("observed_count", "m1_expected_count"):
            if not math.isclose(sum(parts[k][col] for k, _ in BINS), one[col], abs_tol=1e-9):
                raise ValueError("Word-study contributions do not reconcile.")
        _validate_primary_rate(one, total, key)
    return groups


def _csv(groups):
    cols = ("opportunities", "observed_count", "m0_expected_count", "m1_expected_count",
            "observed_rate_per_10000", "m0_rate_per_10000", "m1_rate_per_10000",
            "deviation_vs_m1_per_10000")
    buf = StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["release", "recordings", "lag_words", "role", *cols, "lower_97_5", "upper_97_5"])
    for k, label in GROUPS:
        for lag, row in groups[k]["lags"].items():
            writer.writerow([label, groups[k]["recording_count"], lag, "primary" if lag == "1" else "descriptive",
                             *(row[col] for col in cols), *row.get("bootstrap_interval_per_10000", ("", ""))])
    return buf.getvalue()


def _limits(values, label):
    if (not isinstance(values, list) or len(values) != 2
            or not all(type(x) in (int, float) and math.isfinite(x) for x in values)
            or values[0] > values[1]):
        raise ValueError(f"Invalid {label} limits.")
    return values


def _check_omission(omissions):
    if not isinstance(omissions, dict) or omissions.keys() != set(RULES):
        raise ValueError("Missing or unexpected recording-omission rules.")
    for rule in RULES:
        sides = omissions[rule]
        if not isinstance(sides, dict) or sides.keys() != {"within", "across"}:
            raise ValueError("Missing or unexpected recording-omission contributions.")
        for side in sides:
            _limits(sides[side], f"{rule} {side} recording-omission")


def _check_boundary_result(result, group, quality, status):
    if result["recording_count"] != group["recording_count"]:
        raise ValueError("The boundary comparison changed a recording set.")
    if result["audit"] != quality:
        raise ValueError("Boundary audit disagrees with the frozen quality counts.")
    if result["informative"] is not True or result["status"] != status:
        raise ValueError("Unexpected boundary result status or insufficient coverage.")
    low, high = _limits(result["within_residual_bounds"], "within residual")
    expected = decision(residual(group["lag_one_partitions"]["within_unit"]), low, high,
                        informative=result["informative"])
    if result["within_decision"] != expected:
        raise ValueError("The reported boundary decision disagrees with the counts.")

    atoms = result["atoms"]
    if status == "bounded":
        if atoms is not None or not quality["affected_recordings"] or low == high:
            raise ValueError("A bounded result has unexpected evidence.")
    else:
        if not isinstance(atoms, dict) or quality["affected_recordings"]:
            raise ValueError("An exact result has unexpected evidence.")
        check_baseline(atoms, group)
        if not all(atoms[k]["opportunities"] for k in ("inside", "moved")):
            raise ValueError("An exact result lacks within-segment or reclassified pairs.")
        inside = residual(atoms["inside"])
        if low != high or abs(low - inside) >= EPS:
            raise ValueError("The exact result disagrees with its aggregate counts.")
    _check_omission(result["leave_one_out_per_10000"])


def _boundary_sets(record, design, groups):
    if (record["study"] != _BOUNDARY_STUDY or design["study"] != _BOUNDARY_STUDY
            or record["strict_status"] != _STRICT_STATUS or design["strict_status"] != _STRICT_STATUS
            or record["sets"].keys() != groups.keys()):
        raise ValueError("Unexpected boundary comparison.")
    sets = record["sets"]
    quality = design["quality_counts_before_bounds"]
    if quality.keys() != groups.keys():
        raise ValueError("Boundary audit has the wrong recording sets.")
    for key, status in (("first", "bounded"), ("reserved", "exact")):
        _check_boundary_result(sets[key], groups[key], quality[key], status)
    checks = record["checks"]
    count = sum(group["recording_count"] for group in groups.values())
    if checks["recordings"] != count or checks["cell_comparisons"] != 4 * count:
        raise ValueError("Boundary verification has incomplete recording or cell coverage.")
    for key, tolerance in (
        ("max_absolute_expected_count_gap", EPS),
        ("max_absolute_decimal_drift", 1e-18),
        ("max_bound_error_matches", EPS),
        ("max_omission_error_per_10000", EPS),
    ):
        if not 0 <= checks[key] < tolerance:
            raise ValueError(f"Boundary verification exceeds tolerance for {key}.")
    return sets


def _checked_bytes(path, expected):
    contents = path.read_bytes()
    if hashlib.sha256(contents).hexdigest() != expected:
        raise ValueError(f"Publication digest mismatch for {path.name}.")
    return contents


def _publication_inputs(root):
    folder = root / "data/phase1"
    try:
        (folder / "boundaries.json").lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValueError("Unexpected result for the stopped strict boundary comparison.")

    # Authenticate the reviewed aggregate first, then follow its frozen input digests.
    bounds = json.loads(_checked_bytes(folder / "boundary_bounds.json", _REVIEWED_BOUNDS_SHA256))
    design = json.loads(_checked_bytes(folder / "boundary_bounds_design.json", bounds["design_sha256"]))
    strict = json.loads(_checked_bytes(
        folder / "boundary_design.json", design["files_sha256"]["data/phase1/boundary_design.json"]
    ))
    pinned = strict["files_sha256"]
    record = json.loads(_checked_bytes(folder / "speech.json", pinned["data/phase1/speech.json"]))
    speech_design = _checked_bytes(folder / "speech_design.json", pinned["data/phase1/speech_design.json"])
    groups = _validate(record, speech_design)
    return groups, _boundary_sets(bounds, design, groups)


def _row(label, row, total, scale, primary=False):
    delta = contribution(row, total)
    bar, value = "", "—"
    if delta is not None:
        if abs(delta) > scale:
            raise ValueError("Revisit the contribution range.")
        value = signed(delta)
        x = 50 * delta / scale
        if primary:
            low, high = row["bootstrap_interval_per_10000"]
            left, width = 50 + 50 * low / scale, 50 * (high - low) / scale
            bar = (f'<i class="z-ci" style="left:{left:.6f}%;width:{width:.6f}%"></i>'
                   f'<i class="z-dot" style="left:{50+x:.6f}%"></i>')
        else:
            mark = "z-deficit" if delta < 0 else "z-surplus"
            bar = (f'<i class="z-bar {mark}" style="left:{50+min(0, x):.6f}%;'
                   f'width:{abs(x):.6f}%"></i>')
    css = "z-row z-whole" if primary else "z-row"
    missing = ' aria-label="Unavailable"' if delta is None else ""
    return (f'<div class="{css}"><div>{label}<small>{row["opportunities"]:,} pairs · '
            f'{row["observed_count"]:,} observed · {row["m1_expected_count"]:,.2f} expected</small></div>'
            f'<div class="z-track" aria-hidden="true">{bar}</div>'
            f'<strong{missing}>{value}</strong></div>')


def _range_row(label, limits, scale):
    low, high = limits
    left, width = 50 + 50 * low / scale, 50 * (high - low) / scale
    guide = ""
    if high < 0 or low > 0:
        near = high if high < 0 else low
        distance = 50 * near / scale
        guide = (f'<i class="z-guide" style="left:{50+min(distance, 0):.6f}%;'
                 f'width:{abs(distance):.6f}%"></i>')
    return (f'<div class="z-row z-range"><div>{label}<small>Possible range</small></div>'
            f'<div class="z-track" aria-hidden="true">{guide}<i class="z-band" '
            f'style="left:{left:.6f}%;width:{width:.6f}%"></i></div>'
            f'<strong class="z-range-value">{signed(low)} <span>to</span> {signed(high)}</strong></div>')


def _format_limits(limits):
    low, high = limits
    if low is None or high is None:
        return "Unavailable"
    return signed(low) if low == high else f"{signed(low)} to {signed(high)}"


def _summary(group, result, rule):
    """Keep the two sides of each split identical in the figure and export."""
    if rule == "segment":
        limits = signed_ranges(result, group)
        return limits["within_unit"], limits["across"]
    total = group["lags"]["1"]["opportunities"]
    tier = group["lag_one_partitions"]
    across = combine(tier[part] for part in ("across_units_same_speaker", "across_speakers"))
    return _point_limits(tier["within_unit"], total), _point_limits(across, total)


def _reading(group, result, rule):
    within, across = _summary(group, result, rule)
    if rule == "tier":
        note = ("A main tier includes one speaker line and its continuations. "
                "The finer rule divides the same text at time marks.")
    elif result["status"] == "bounded":
        note = ("One reversed time mark stopped the strict comparison. Hatched ranges allow "
                "every subdivision of that recording’s tiers. The lowest within value pairs with the highest across value.")
    else:
        moved = result["atoms"]["moved"]
        note = (f'{moved["opportunities"]:,} pairs cross a time mark within a tier. '
                f'They contain <b>{moved["observed_count"]:,} repeats</b> against '
                f'{moved["m1_expected_count"]:,.2f} expected. The total stays fixed.')
    return (f'<p class="z-balance"><b>Within {_format_limits(within)}</b>'
            f'<b>Across {_format_limits(across)}</b></p><p class="z-shift">{note}</p>')


def _influence(result, rule):
    limits = result["leave_one_out_per_10000"][rule]
    return (f'<details class="z-influence"><summary>What if we omit one recording?</summary>'
            f'<p>Within <b>{_format_limits(limits["within"])}</b> · '
            f'Across <b>{_format_limits(limits["across"])}</b> per 10,000 remaining pairs. '
            f'These extremes cover all single omissions and allowed splits. '
            f'They measure sensitivity to individual recordings.</p></details>')


def _plot(key, title, group, rule, bins, result, scale, ranges=None):
    one = group["lags"]["1"]
    total = one["opportunities"]
    unit, plural, rule_label = (
        ("main tier", "tiers", "Main tiers") if rule == "tier"
        else ("timed segment", "segments", "Timed segments")
    )
    labels = (f"Within one {unit}", f"Across {plural}, same speaker code", "Speaker code changes")
    ranges = ranges or {}
    rows = "".join(
        _range_row(label, ranges[part], scale) if part in ranges and part != "across_speakers"
        else _row(label, bins[part], total, scale)
        for (part, _), label in zip(BINS, labels, strict=True)
    )
    low, high = one["bootstrap_interval_per_10000"]
    suffix = "" if rule == "tier" else "-segment"
    return f"""<div class="z-plot z-{key} z-{rule}" id="z-{key}{suffix}"
      role="group" aria-label="{title}, {rule_label}">
      <p class="z-units"><b>{title} · {rule_label}</b><span>Observed − expected per 10,000 pairs</span></p>
      {_reading(group, result, rule)}
      <div class="z-row z-axis" aria-hidden="true"><span>Pair position</span>
        <div><span>−{scale}</span><span>0</span><span>+{scale}</span></div><span>Gap</span></div>
      {rows}
      {_row("All pairs · unchanged", one, total, scale, True)}
      <p class="z-interval">Overall 97.5% interval <b>{signed(low)} to {signed(high)}</b></p>
      {_influence(result, rule)}
    </div>"""


def _plots(groups, sensitivity):
    ranges = signed_ranges(sensitivity["first"], groups["first"])
    displayed = (ranges["within_unit"], ranges["across_units_same_speaker"])
    maximum = max(abs(limit) for bounds in displayed for limit in bounds)
    scale = max(50, 10 * math.ceil(maximum / 10))
    for key, release in GROUPS:
        group, result = groups[key], sensitivity[key]
        title = f'{release} · {group["recording_count"]} recordings'
        if result["status"] == "bounded":
            bins = group["lag_one_partitions"]
            yield _plot(key, title, group, "tier", bins, result, scale)
            yield _plot(key, title, group, "segment", bins, result, scale, ranges)
        else:
            for rule, bins in views(result["atoms"]).items():
                yield _plot(key, title, group, rule, bins, result, scale)


def _figure(groups, sensitivity):
    figures = "".join(_plots(groups, sensitivity))
    return f"""<figure aria-labelledby="z-caption">
    <div class="z-controls">
      <fieldset class="z-select"><legend>Recording set</legend>
        <input type="radio" name="speech-set" id="z-a" autocomplete="off" aria-controls="z-first z-first-segment">
        <label for="z-a">Parts 1–3 · 46</label>
        <input type="radio" name="speech-set" id="z-b" autocomplete="off" aria-controls="z-reserved z-reserved-segment" checked>
        <label for="z-b">Part 4 · 14 reserved</label>
      </fieldset>
      <fieldset class="z-select"><legend>Boundary rule</legend>
        <input type="radio" name="speech-boundary" id="z-tier" autocomplete="off" aria-controls="z-first z-reserved" checked>
        <label for="z-tier">Main tiers</label>
        <input type="radio" name="speech-boundary" id="z-segment" autocomplete="off" aria-controls="z-first-segment z-reserved-segment">
        <label for="z-segment">Timed segments</label>
      </fieldset>
    </div>
    {figures}
    <figcaption><b id="z-caption">Adjacent repeats in the Santa Barbara Corpus.</b>
      All rows use the full set of adjacent pairs as the denominator. The two across rows
      contribute to the across total. The dot and line show the overall gap and its nominal
      97.5% interval from 10,000 whole-recording bootstrap samples. Rounding affects sums.
      One reversed time mark limits the finer comparison in Parts 1–3 to a range.</figcaption>
  </figure>"""


def word_material(root):
    groups, bounds = _publication_inputs(root)
    return _figure(groups, bounds), _csv(groups)


def _point_limits(cell, total):
    value = contribution(cell, total)
    return (value, value)


def boundary_csv(root):
    """Export each rule on the same full adjacent-pair denominator for each recording set."""
    groups, bounds = _publication_inputs(root)
    buf = StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([
        "recording_set", "recording_count", "boundary_rule", "status", "eligible_adjacent_pairs",
        "total_observed_minus_expected_per_10000",
        "within_lower_per_10000", "within_upper_per_10000",
        "across_lower_per_10000", "across_upper_per_10000",
        "omission_within_lower_per_10000", "omission_within_upper_per_10000",
        "omission_across_lower_per_10000", "omission_across_upper_per_10000",
    ])
    for key, label in GROUPS:
        group, result = groups[key], bounds[key]
        primary = group["lags"]["1"]
        total = primary["opportunities"]
        for rule, name in (("tier", "Main tiers"), ("segment", "Timed segments")):
            status = "exact" if rule == "tier" else result["status"]
            within, across = _summary(group, result, rule)
            omission = result["leave_one_out_per_10000"][rule]
            writer.writerow([label, group["recording_count"], name, status, total,
                             contribution(primary, total), *within, *across,
                             *omission["within"], *omission["across"]])
    return buf.getvalue()
