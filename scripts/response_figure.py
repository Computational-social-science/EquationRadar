"""Verify the sealed Chwirut1 distance summary and render its standalone SVG."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, fields
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))

from bench_harness.metrics import evaluate, parse_expression
from scripts.figure import GREEN, INK, ORANGE, label
from scripts.prepare_chwirut import CSV_SHA256

ROUTE = ROOT / "data" / "routes" / "chwirut1"
SUMMARY = ROUTE / "distance-summary.csv"
SUMMARY_SHA256 = "91c07cfb1e88d398cce5473c7ae517919ed51808a0dcc8fe6763b197c0937a9e"
DEVELOPMENT = "development"
HELDOUT = "held-out"
GRAY = "#506573"
GRID = "#d6e0e4"
SHADE = "#fcf1e9"
WIDTH, HEIGHT = 720, 535


@dataclass(frozen=True)
class Distance:
    distance: float
    split: str
    n: int
    mean: float
    min: float
    max: float
    predicted: float
    mse: float
    residual: float


def records():
    split, model, result = (
        json.loads((ROUTE / name).read_bytes())
        for name in ("split.json", "model.json", "result.json")
    )
    if split["input_sha256"] != CSV_SHA256 or result["status"] != "scored":
        raise ValueError("Expected the frozen Chwirut1 input and scored result.")
    if model["method"] != "operon" or model["method"] != result["method"]:
        raise ValueError("Expected the frozen Operon model.")
    if model["formula"] != result["formula"] or model["feature_map"] != {"x0": "x"}:
        raise ValueError("Model and result expression or feature map changed.")
    return split, parse_expression(model["formula"], ("x0",)), result["holdout"]


def group_specs(split):
    heldout_ids = set(split["holdout_group_ids"])
    return sorted(
        (group["key"][0], HELDOUT if group["id"] in heldout_ids else DEVELOPMENT, group["rows"])
        for group in split["groups"]
    )


def summarize(source, split, expression):
    if sha256(source).hexdigest() != CSV_SHA256:
        raise ValueError("Chwirut1 source CSV SHA-256 mismatch.")
    observations = list(csv.DictReader(io.StringIO(source.decode("ascii"))))
    specs = group_specs(split)
    if sorted(index for _, _, indices in specs for index in indices) != list(range(len(observations))):
        raise ValueError("The frozen split does not partition all input rows.")
    rows = []
    for distance, phase, indices in specs:
        if any(float(observations[index]["x"]) != distance for index in indices):
            raise ValueError(f"Frozen group row assignments changed at distance {distance:g}.")
        values = [float(observations[index]["y"]) for index in indices]
        count = len(values)
        mean = math.fsum(values) / count
        prediction = evaluate(expression, {"x0": distance})
        mse = math.fsum((prediction - value) ** 2 for value in values) / count
        rows.append(Distance(distance, phase, count, mean, min(values), max(values),
                             prediction, mse, prediction - mean))
    return rows


def encode_summary(rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    columns = [column.name for column in fields(Distance)]
    writer.writerow(columns)
    for row in rows:
        values = [getattr(row, column) for column in columns]
        writer.writerow(format(value, ".13g") if isinstance(value, float) else value
                        for value in values)
    return output.getvalue().encode("ascii")


def decode_summary(data):
    if sha256(data).hexdigest() != SUMMARY_SHA256:
        raise ValueError("Chwirut1 distance summary SHA-256 mismatch.")
    source = csv.DictReader(io.StringIO(data.decode("ascii")))
    numbers = [column.name for column in fields(Distance) if column.name not in {"split", "n"}]
    if source.fieldnames != [column.name for column in fields(Distance)]:
        raise ValueError("Unexpected distance summary fields.")
    return [Distance(split=row["split"], n=int(row["n"]),
                     **{column: float(row[column]) for column in numbers}) for row in source]


def near(observed, expected):
    return math.isclose(observed, expected, rel_tol=2e-12, abs_tol=2e-11)


def verify(rows, split, expression, holdout):
    specs = [(distance, phase, len(indices)) for distance, phase, indices in group_specs(split)]
    if [(row.distance, row.split, row.n) for row in rows] != specs:
        raise ValueError("Distance summary rows differ from the frozen split.")
    development = [row for row in rows if row.split == DEVELOPMENT]
    heldout = [row for row in rows if row.split == HELDOUT]
    if (len(development), sum(row.n for row in development)) != (17, 180):
        raise ValueError("Expected 180 development observations at 17 distances.")
    count = sum(row.n for row in heldout)
    if (len(heldout), count) != (holdout["groups"], holdout["rows"]) or (
        count != holdout["scores"]["total"] or count != holdout["scores"]["predicted"]
    ):
        raise ValueError("Held-out groups, observations or coverage differ from the frozen result.")
    for row in rows:
        prediction = evaluate(expression, {"x0": row.distance})
        valid = (row.min <= row.mean <= row.max
                 and near(row.predicted, prediction)
                 and near(row.residual, prediction - row.mean)
                 and row.mse + 2e-11 >= row.residual ** 2)
        if not valid:
            raise ValueError(f"Invalid distance summary at {row.distance:g}.")
    rmse = math.sqrt(math.fsum(row.mse for row in heldout) / len(heldout))
    if not near(rmse, holdout["group_balanced_rmse"]):
        raise ValueError("Group-balanced RMSE differs from the frozen result.")
    return rmse


def diamond(x, y, color):
    return (f'<path d="M{x:.3f} {y-5:.3f} l5 5 -5 5 -5 -5Z" fill="white" '
            f'stroke="{color}" stroke-width="2"/>')


def response_panel(rows, expression):
    left, right, top, bottom = 75, 686, 83, 292

    def x(distance):
        return left + (distance - 0.4) / 5.72 * (right - left)

    def y(response):
        return bottom - response / 100 * (bottom - top)

    heldout_start = x(4.5)
    parts = [
        label(24, 29, "a", 20, weight=700),
        label(49, 29, "Ultrasonic response by distance", 19, weight=700),
        f'<path d="M126 53h30" stroke="{GREEN}" stroke-width="3"/>',
        label(164, 58, "Frozen Operon fit", 14, color=GREEN, weight=700),
        f'<circle cx="319" cy="53" r="4" fill="{INK}"/>',
        label(331, 58, "Development mean", 14),
        diamond(480, 53, ORANGE),
        label(492, 58, "Held-out mean", 14, color=ORANGE),
        f'<rect x="{heldout_start:.3f}" y="{top}" width="{right-heldout_start:.3f}" '
        f'height="{bottom-top}" fill="{SHADE}"/>',
    ]
    for tick in (0, 25, 50, 75, 100):
        level = y(tick)
        parts.extend((f'<path d="M{left} {level:.3f}H{right}" stroke="{GRID}"/>',
                      label(left-9, round(level+5, 2), tick, 14, GRAY, anchor="end")))
    for tick in (0.5, 1, 2, 3, 4, 5, 6):
        position = x(tick)
        parts.extend((f'<path d="M{position:.3f} {bottom}v5" stroke="{GRAY}"/>',
                      label(round(position, 2), bottom+22, f"{tick:g}", 14, GRAY, anchor="middle")))

    for low, high, dashed in ((0.5, 4.25, False), (4.25, 6.0, True)):
        distances = [low + (high - low) * step / 100 for step in range(101)]
        points = " ".join(f"{x(distance):.3f},{y(evaluate(expression, {'x0': distance})):.3f}"
                          for distance in distances)
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        parts.append(f'<polyline id="fit-{"extrapolation" if dashed else "development"}" '
                     f'points="{points}" fill="none" stroke="{GREEN}" stroke-width="3"{dash}/>')

    for row in rows:
        position, level = x(row.distance), y(row.mean)
        upper, lower = y(row.max), y(row.min)
        heldout = row.split == HELDOUT
        color = ORANGE if heldout else INK
        marker = diamond(position, level, color) if heldout else (
            f'<circle cx="{position:.3f}" cy="{level:.3f}" r="4" fill="{color}" stroke="white"/>'
        )
        parts.append(
            f'<g class="observed {row.split}" data-distance="{row.distance:g}">'
            f'<title>Distance {row.distance:g} ({row.split}, n={row.n}). '
            f'Mean {row.mean:.4f}, range {row.min:g} to {row.max:g}.</title>'
            f'<path d="M{position:.3f} {upper:.3f}V{lower:.3f} M{position-3:.3f} {upper:.3f}h6 '
            f'M{position-3:.3f} {lower:.3f}h6" stroke="{color}" stroke-width="1.5"/>{marker}</g>'
        )
    parts.extend((
        f'<path d="M{left} {top}V{bottom}H{right}" fill="none" stroke="{GRAY}"/>',
        '<g transform="translate(25 188) rotate(-90)">'
        + label(0, 0, "Ultrasonic response", 15, anchor="middle") + '</g>',
        label((left+right)/2, 339, "Distance", 15, anchor="middle"),
        label(right, 107, "Held-out region", 14, ORANGE, anchor="end"),
        label(right, 70, "Bars show observed min–max", 13, GRAY, anchor="end"),
    ))
    return "".join(parts)


def residual_panel(heldout, rmse):
    left, right, top, bottom = 75, 686, 391, 470
    half_range = max(1, math.ceil(max(abs(row.residual) for row in heldout)))
    zero = (top + bottom) / 2
    scale = (bottom - top) / (2 * half_range)
    parts = [
        label(24, 370, "b", 20, weight=700),
        label(49, 370, "Held-out mean residuals", 19, weight=700),
        label(right, 370, f"Group-balanced RMSE {rmse:.2f}", 15, weight=700, anchor="end"),
        label(25, top+21, "Fit minus", 13, GRAY),
        label(25, top+36, "observed", 13, GRAY),
        label(25, top+51, "mean", 13, GRAY),
        f'<path d="M{left+23} {zero:.3f}H{right}" stroke="{GRAY}" stroke-width="1.5"/>',
        label(left+15, zero+5, "0", 14, GRAY, anchor="end"),
    ]
    step = (right - left - 16) / len(heldout)
    for index, row in enumerate(heldout):
        position = left + 16 + (index + 0.5) * step
        level = zero - row.residual * scale
        signed = f"{row.residual:+.2f}".replace("-", "−")
        parts.extend((
            f'<g class="residual" data-distance="{row.distance:g}">'
            f'<path d="M{position:.3f} {zero:.3f}V{level:.3f}" '
            f'stroke="{ORANGE}" stroke-width="2"/>{diamond(position, level, ORANGE)}'
            + label(round(position, 2), round(level-10 if row.residual >= 0 else level+19, 2),
                    signed, 15, ORANGE, 700, "middle") + "</g>",
            label(round(position, 2), 506, f"{row.distance:g}", 14, GRAY, anchor="middle"),
        ))
    parts.append(label((left+right+16)/2, 528, "Held-out distance", 15, anchor="middle"))
    return "".join(parts)


def vector():
    """Render Chwirut1 without the local row-level observations or solver dependencies."""
    split, expression, holdout = records()
    rows = decode_summary(SUMMARY.read_bytes())
    rmse = verify(rows, split, expression, holdout)
    heldout = [row for row in rows if row.split == HELDOUT]
    residuals = "; ".join(f"{row.residual:+.2f} at distance {row.distance:g}" for row in heldout)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="response-title response-desc" '
        'font-family="Arial,Helvetica,sans-serif">'
        '<title id="response-title">NIST Chwirut1 ultrasonic response and held-out residuals</title>'
        '<desc id="response-desc">Panel a shows the frozen Operon fit and measured response means '
        'with observed minimum and maximum at each distance. Filled circles mark 17 development '
        'distances (180 measurements). Open diamonds mark the five highest, held-out distances '
        '(34 measurements) in the shaded region. The dashed fit extends beyond the last development '
        'distance. Panel b shows fit minus observed mean at each held-out distance. '
        f'Residuals are {residuals}. Group-balanced root mean squared error is {rmse:.2f}.'
        '</desc><rect width="100%" height="100%" fill="white"/>'
        + response_panel(rows, expression) + residual_panel(heldout, rmse) + '</svg>\n'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="path to the verified Chwirut1 CSV")
    parser.add_argument("--write", action="store_true", help="regenerate the distance summary")
    args = parser.parse_args()
    if bool(args.source) != args.write:
        parser.error("--source and --write must be supplied together.")
    split, expression, holdout = records()
    data = (encode_summary(summarize(args.source.read_bytes(), split, expression))
            if args.write else SUMMARY.read_bytes())
    rows = decode_summary(data)
    rmse = verify(rows, split, expression, holdout)
    if args.write:
        SUMMARY.write_bytes(data)
    print(f"{len(rows)} distances, {sum(row.n for row in rows)} observations, "
          f"held-out group-balanced RMSE {rmse:.12g}")


if __name__ == "__main__":
    main()
