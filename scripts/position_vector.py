"""Render the checked Part 4 position-pilot aggregates as a standalone SVG."""

from __future__ import annotations

import math
from xml.etree.ElementTree import Element, SubElement, indent, tostring

ARMS = {"position": "Position and M2", "crossings": "Add tier crossings"}
SERIES = {
    "observed": ("Observed", "#122f41", "circle", ""),
    "linear": ("OLS", "#006b64", "square", "6 2"),
    "pysr": ("PySR", "#ac451c", "triangle", "2 2"),
    "aifeynman": ("AI Feynman 2.0", "#285894", "diamond", "5 2 1 2"),
    "operon": ("Operon", "#8b426c", "cross", "9 2"),
}
ERROR_ROWS = {
    "mean": "Training mean",
    "m1": "M1",
    "m2": "M2",
    "linear_no_position": "OLS without position",
    **{method: style[0] for method, style in SERIES.items() if method != "observed"},
}
FIRST_SEED = 301211
INK, DIM, GRID = "#17252d", "#44545d", "#dce3e7"
PROFILE_COLOR, RECORD_COLOR = "#605084", "#172e3e"
WIDTH, HEIGHT = 519, 353


def node(parent, tag, **attrs):
    return SubElement(parent, tag, {key.replace("_", "-"): str(value) for key, value in attrs.items()})


def label(parent, x, y, text, *, size=6.5, anchor="start", fill=INK, bold=False):
    node(parent, "text", x=x, y=y, font_size=size, text_anchor=anchor, fill=fill,
         font_weight="bold" if bold else "normal").text = text


def line(parent, x1, y1, x2, y2, *, stroke=GRID, width=0.5):
    node(parent, "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke, stroke_width=width)


def marker(parent, x, y, shape, color, *, size=2.2, fill="white"):
    attrs = {"stroke": color, "stroke_width": 0.8, "fill": fill}
    if shape == "circle":
        node(parent, "circle", cx=x, cy=y, r=size, **attrs)
    elif shape == "square":
        node(parent, "rect", x=x-size, y=y-size, width=2*size, height=2*size, **attrs)
    elif shape == "cross":
        line(parent, x-size, y-size, x+size, y+size, stroke=color, width=1)
        line(parent, x-size, y+size, x+size, y-size, stroke=color, width=1)
    else:
        points = [(x, y-size), (x+size, y+size), (x-size, y+size)]
        if shape == "diamond":
            points = [(x, y-size), (x+size, y), (x, y+size), (x-size, y)]
        node(parent, "polygon", points=" ".join(f"{a:.3f},{b:.3f}" for a, b in points), **attrs)


def profile(values):
    result = tuple(values)
    if len(result) != 10 or not all(math.isfinite(v) for v in result):
        raise ValueError("Expected ten finite Part 4 position means.")
    return result


def profiles(data, trials):
    bins = data["sets"]["reserved"]
    if [row["bin"] for row in bins] != list(range(1, 11)):
        raise ValueError("The Part 4 position bins must be ordered from 1 to 10.")
    observed = profile(row["observed"] for row in bins)
    by_arm = {arm: {"observed": observed} for arm in ARMS}
    scheduled = {(arm, method) for arm in ARMS for method in SERIES if method != "observed"}
    seen = set()
    for trial in trials:
        entry = trial["record"]
        key = (entry["arm"], entry["method"])
        if entry["seed"] != FIRST_SEED or key not in scheduled:
            continue
        if key in seen:
            raise ValueError("Duplicate Part 4 first-seed trial.")
        seen.add(key)
        if trial["status"] == "ok":
            arm, method = key
            by_arm[arm][method] = profile(trial["metrics"]["reserved"]["by_bin"])
    return by_arm


def error_rows(report, arm):
    for method, name in ERROR_ROWS.items():
        if method in report["controls"]:
            scores = report["controls"][method]["reserved"]
            count = None
        else:
            scores = report["arms"][arm][method]
            count = (scores["scored"], scores["planned"])
            if count[0] < count[1]:
                yield method, name, None, count
                continue
        values = tuple(scores[m] if count is None else scores[m]["median"]
                       for m in ("curve_rmse", "rmse"))
        if not all(math.isfinite(v) and v >= 0 for v in values):
            raise ValueError("Part 4 RMSE must be finite and nonnegative.")
        yield method, name, values, count


def ticks(lo, hi, intervals=4):
    """Choose rounded common limits, with finite padding for a flat profile."""
    if lo == hi:
        padding = max(1.0, abs(lo) * 0.05)
        lo, hi = lo - padding, hi + padding
    step = (hi - lo) / intervals
    power = 10.0 ** math.floor(math.log10(step))
    spacing = next(base * power for base in (1, 2, 2.5, 5, 10) if base * power >= step)
    return [index * spacing for index in range(math.floor(lo / spacing), math.ceil(hi / spacing) + 1)]


def number(value):
    value = 0.0 if value == 0 else value
    if abs(value) >= 1000 or 0 < abs(value) < 0.01:
        return f"{value:.3g}".replace("-", "−")
    return f"{value:.2f}".rstrip("0").rstrip(".").replace("-", "−")


def panel(parent, x, y, letter, heading):
    group = node(parent, "g", id=f"panel-{letter}")
    label(group, x, y, letter, size=8, bold=True)
    label(group, x+13, y, heading, size=7, bold=True)
    return group


def profile_panel(svg, offset, letter, arm, curves, scale):
    group = panel(svg, offset+10, 54, letter, ARMS[arm])
    left, right, top, bottom = offset+43, offset+239, 63, 134

    for tick in scale:
        y = round(bottom - (bottom-top) * (tick-scale[0]) / (scale[-1]-scale[0]), 3)
        line(group, left, y, right, y)
        label(group, left-5, y+2, number(tick), anchor="end", fill=DIM)
    line(group, left, bottom, right, bottom, stroke=DIM)
    xs = [round(left + (right-left) * k / 9, 3) for k in range(10)]
    for k, x in enumerate(xs, 1):
        line(group, x, bottom, x, bottom+2, stroke=DIM)
        label(group, x, bottom+10, str(k), anchor="middle", fill=DIM)

    # Draw all lines beneath the markers so a crossing cannot erase a point.
    marks = []
    for method in SERIES:
        if method not in curves:
            continue
        _, color, shape, dash = SERIES[method]
        ys = [round(bottom - (bottom-top) * (v-scale[0]) / (scale[-1]-scale[0]), 3)
              for v in curves[method]]
        points = list(zip(xs, ys, strict=True))
        attrs = {"stroke_dasharray": dash} if dash else {}
        series = node(group, "g", data_method=method)
        node(series, "polyline", points=" ".join(f"{x},{y}" for x, y in points), stroke=color,
             stroke_width=1, fill="none", **attrs)
        marks.append((method, points, shape, color))
    for method, points, shape, color in reversed(marks):
        series = node(group, "g", data_markers=method)
        for x, y in points:
            marker(series, x, y, shape, color, fill=color if method == "observed" else "white")

    label(group, (left+right)/2, 156, "Relative pair position bin", anchor="middle")
    missing = [style[0] for method, style in SERIES.items() if method not in curves]
    if missing:
        label(group, offset+10, 167, "No curve for " + ", ".join(missing), fill=DIM)


def error_panel(svg, offset, letter, arm, rows, scale):
    group = panel(svg, offset+10, 199, letter, ARMS[arm])
    left, right, top, bottom = offset+81, offset+187, 221, 312
    for tick in scale:
        x = round(left + (right-left) * tick / scale[-1], 3)
        line(group, x, top, x, bottom)
        label(group, x, bottom+9, number(tick), anchor="middle", fill=DIM)
    line(group, left, bottom, right, bottom, stroke=DIM)
    marker(group, offset+204, 206, "circle", PROFILE_COLOR, size=2.6)
    label(group, offset+204, 216, "10 means", anchor="middle", fill=PROFILE_COLOR, bold=True)
    marker(group, offset+240, 206, "square", RECORD_COLOR, size=1.45, fill=RECORD_COLOR)
    label(group, offset+240, 216, "140 rates", anchor="middle", fill=RECORD_COLOR, bold=True)
    for index, (method, name, values, count) in enumerate(rows):
        y = 227+11*index
        row = node(group, "g", data_method=method)
        label(row, offset+10, y+2, name)
        if values is None:
            label(row, offset+222, y+2, f"{count[0]}/{count[1]} scored", anchor="middle", fill=DIM)
            continue
        group_rmse, recording_rmse = values
        first, second = (round(left + (right-left) * v / scale[-1], 3) for v in values)
        line(row, first, y, second, y, stroke="#7c8a91", width=0.8)
        marker(row, first, y, "circle", PROFILE_COLOR, size=2.6)
        marker(row, second, y, "square", RECORD_COLOR, size=1.45, fill=RECORD_COLOR)
        label(row, offset+204, y+2, f"{group_rmse:.2f}", anchor="middle", fill=PROFILE_COLOR)
        label(row, offset+240, y+2, f"{recording_rmse:.2f}", anchor="middle", fill=RECORD_COLOR)
    label(group, (left+right)/2, 333, "RMSE", anchor="middle")


def vector(data, report, trials) -> str:
    """Compare reserved aggregate profiles and all-run recording errors."""
    curves = profiles(data, trials)
    values = [v for arm in curves.values() for series in arm.values() for v in series]
    rate_ticks = ticks(min(values), max(values))
    errors = {arm: list(error_rows(report, arm)) for arm in ARMS}
    upper = max(v for rows in errors.values() for _, _, values, _ in rows if values for v in values)
    error_ticks = ticks(0, upper or 1, intervals=3)

    svg = Element("svg", {
        "xmlns": "http://www.w3.org/2000/svg", "width": "183mm", "height": f"{183*HEIGHT/WIDTH:.3f}mm",
        "viewBox": f"0 0 {WIDTH} {HEIGHT}", "font-family": "Arial,Helvetica,sans-serif",
        "role": "img", "aria-labelledby": "position-title position-desc",
    })
    node(svg, "title", id="position-title").text = "Mean position profiles and recording error in Part 4"
    node(svg, "desc", id="position-desc").text = (
        "Panels a and b show observed and fitted equally weighted means across 14 recordings per position bin. "
        "The fitted profiles use only the first scheduled seed, 301211. Panels c and d compare the RMSE of "
        "the ten mean rates with the RMSE across all 140 recording-by-bin rows. For complete schedules each "
        "metric is the median across runs. Incomplete schedules show the number scored out of those planned. "
        "Rates and errors are measured in repeats per 10,000 adjacent pairs."
    )
    node(svg, "rect", width=WIDTH, height=HEIGHT, fill="white")
    label(svg, 10, 13, "Part 4 mean profiles across 14 recordings", size=7, bold=True)
    label(svg, 10, 24, "Unweighted means by bin, fits at seed 301211 · Repeats per 10,000 adjacent pairs", fill=DIM)
    for x, (name, color, shape, dash) in zip((13, 82, 133, 187, 274), SERIES.values(), strict=True):
        options = {"stroke_dasharray": dash} if dash else {}
        node(svg, "line", x1=x, y1=35, x2=x+15, y2=35, stroke=color, **options)
        marker(svg, x+7.5, 35, shape, color, fill=color if name == "Observed" else "white")
        label(svg, x+19, 37, name)

    for index, arm in enumerate(ARMS):
        profile_panel(svg, 258*index, "ab"[index], arm, curves[arm], rate_ticks)
    label(svg, 10, 185, "Part 4 errors in repeats per 10,000 adjacent pairs", size=7, bold=True)
    for index, arm in enumerate(ARMS):
        error_panel(svg, 258*index, "cd"[index], arm, errors[arm], error_ticks)
    label(svg, 10, 347, "RMSE for ten means and for 140 individual rates · Each column reports its median across all runs when complete", fill=DIM)
    indent(svg)
    return tostring(svg, encoding="unicode") + "\n"
