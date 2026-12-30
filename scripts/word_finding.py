"""One offline figure generated from the single aggregate study record."""

import csv
import hashlib
from io import StringIO
import json
import math

BINS = (("within_unit", "Within one transcript unit"),
        ("across_units_same_speaker", "Across units, same speaker code"),
        ("across_speakers", "Speaker code changes"))
GROUPS = (("first", "Parts 1–3"), ("reserved", "Part 4"))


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


def _row(label, row, total, primary=False):
    delta = (row["observed_count"] - row["m1_expected_count"]) * 10000 / total
    start, extent = min(50, 50 + delta), abs(delta)
    mark = "z-deficit" if delta < 0 else "z-surplus"
    if primary:
        low, high = row["bootstrap_interval_per_10000"]
        bar = (f'<i class="z-ci" style="left:{low+50:.6f}%;width:{high-low:.6f}%"></i>'
               f'<i class="z-dot" style="left:{delta+50:.6f}%"></i>')
    else:
        bar = f'<i class="z-bar {mark}" style="left:{start:.6f}%;width:{extent:.6f}%"></i>'
    if extent > 50:
        raise ValueError("Revisit the contribution range.")
    css = "z-row z-whole" if primary else "z-row"
    return (f'<div class="{css}"><div>{label}<small>{row["observed_count"]:,} observed · '
            f'{row["m1_expected_count"]:,.2f} expected</small></div>'
            f'<div class="z-track" aria-hidden="true">{bar}</div>'
            f'<strong>{signed(delta)}</strong></div>')


def _plot(k, title, group):
    one = group["lags"]["1"]
    total = one["opportunities"]
    bins = group["lag_one_partitions"]
    rows = "".join(_row(label, bins[part], total) for part, label in BINS)
    low, high = one["bootstrap_interval_per_10000"]
    return f"""<div class="z-plot z-{k}" id="z-{k}" role="group" aria-label="{title}">
      <p class="z-units">{title} · {total:,} adjacent pairs · Difference per 10,000 pairs</p>
      <div class="z-row z-axis" aria-hidden="true"><span>Pair position</span>
        <div><span>−50</span><span>0</span><span>+50</span></div><span>Gap</span></div>
      {rows}
      {_row("All pairs", one, total, True)}
      <p class="z-interval">Overall 97.5% interval &nbsp; <b>{signed(low)} to {signed(high)}</b></p>
    </div>"""


def word_material(root):
    folder = root / "data/phase1"
    record = json.loads((folder / "speech.json").read_text(encoding="utf-8"))
    groups = _validate(record, (folder / "speech_design.json").read_bytes())
    first, reserved = (groups[key]["lags"]["1"] for key, _ in GROUPS)
    parts = groups["reserved"]["lag_one_partitions"]
    within = parts["within_unit"]
    deficit = within["m1_expected_count"] - within["observed_count"]
    offset = sum(parts[k]["observed_count"] - parts[k]["m1_expected_count"] for k, _ in BINS[1:])
    if not deficit > 0 or not offset > 0:
        raise ValueError("The sign of the release-specific finding changed.")
    figures = "".join(_plot(k, label, groups[k]) for k, label in GROUPS)
    out = f"""<section id="word-order" aria-labelledby="z-heading">
  <div class="z-story">
    <p class="kicker">Human speech · Zipf and word order</p>
    <h2 id="z-heading">A near-zero gap hides two opposing patterns</h2>
    <p>If every word keeps its count and first position, the frequency ranks and vocabulary growth curve stay fixed. Would people repeat a word immediately less often than expected under random order?</p>
    <p><b>The prediction failed.</b> In the first 46 recordings we found {first['deviation_vs_m1_per_10000']:.2f} extra repeats per 10,000 adjacent pairs. In the reserved 14, the gap was {signed(reserved['deviation_vs_m1_per_10000'])} and the interval crossed zero.</p>
    <p>In those 14 recordings, the shortfall of {deficit:.2f} repeats within transcript units nearly cancelled the excess of {offset:.2f} across units. These boundaries can reflect transcription choices.</p>
    <div class="z-links"><a href="outputs/equation-evaluation-scales.md">Findings and sources</a>
      <a href="docs/zipf-protocol.md">Methods</a><a href="data/phase1/speech-lags.csv" download>All six lags (CSV)</a>
      <a href="data/phase1/speech.json" download>Data (JSON)</a></div>
  </div>
  <figure>
    <fieldset class="z-select"><legend class="sr">Select a set of recordings</legend>
      <input type="radio" name="speech-set" id="z-a" aria-controls="z-first">
      <label for="z-a">Parts 1–3 · 46</label>
      <input type="radio" name="speech-set" id="z-b" aria-controls="z-reserved" checked>
      <label for="z-b">Part 4 · 14 reserved</label>
      {figures}
    </fieldset>
    <figcaption><b>Adjacent word repeats in the Santa Barbara Corpus.</b> Each bar contributes to the total using all eligible pairs in that set. The dot and line show the total and its 97.5% interval from 10,000 whole-recording resamples. No separate intervals were estimated for the bars. Rounded contributions can differ from the total.</figcaption>
  </figure>
</section>"""
    return out, _csv(groups)
