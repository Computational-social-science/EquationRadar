"""Build the AMI figure, sensitivity table and download from the sealed aggregate."""

from hashlib import sha256
import json

PANELS = ("natural", "scenario")
NAMES = ("Natural meetings", "Design tasks")
COLORS = ("#006b64", "#ab481b")
CHECKS = (("word", "Original order"), ("omit_issues", "Omit flagged meetings"),
          ("reverse_tie", "Reverse channel ties"), ("casefold", "Ignore case"),
          ("segment", "Order whole segments"), ("isolated", "Immediate neighbours"))


def signed(value):
    return f"{value:+.2f}".replace("-", "−")


def check_report(root):
    folder = root / "data/phase1"
    report = json.loads((folder / "alignment.json").read_text(encoding="utf8"))
    seal = (folder / "alignment_design.json").read_bytes()
    if sha256(seal).hexdigest() != report["design"]:
        raise ValueError("AMI design mismatch")
    for path, digest in json.loads(seal)["files"].items():
        if sha256((root / path).read_bytes()).hexdigest() != digest:
            raise ValueError("Sealed source changed " + path)
    for name in PANELS:
        p = report[name]
        curve = p["word"]["offsets"]
        if len(curve) != 7 or max(curve) != curve[3] or curve[3] != p["word"]["primary"]["median"]:
            raise ValueError("Revisit the AMI peak claim.")
    if (report["natural_decision"], report["transfer_decision"]) != ("supported", "supported"):
        raise ValueError("Revisit the AMI decisions.")
    if report["natural"]["omit_issues"]["meets_rule"] or not report["scenario"]["omit_issues"]["meets_rule"]:
        raise ValueError("Revisit the sensitivity conclusion.")
    return report


def point(x, y, index):
    if index:
        return f'<rect x="{x-5}" y="{y-5:.2f}" width="10" height="10"/>'
    return f'<circle cx="{x}" cy="{y:.2f}" r="5.7"/>'


def vector(data, *, audio=False):
    high, step = (300, 100) if audio else (200, 50)
    scale = 224 / (high + 100)
    zero = 298 - 100 * scale
    description = ("The waveform contrast weakens when markers move one second later."
                   if audio else "Both AMI group medians peak at the observed transcript break.")
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 366" role="img" '
           f'aria-label="{description}">',
           '<rect width="600" height="366" fill="white"/>',
           '<g font-family="Arial, Helvetica, sans-serif" font-size="17" fill="#122f41">',
           '<text x="8" y="23" font-weight="bold">Median contrast per 10,000 adjacent pairs</text>',
           '<rect x="289" y="73" width="66" height="226" fill="#e8f3f1"/>']
    for v in range(-100, high + 1, step):
        y = zero - scale * v
        col = "#566c79" if v == 0 else "#d6dfe2"
        out.append(f'<path d="M58 {y}H585" stroke="{col}"/>'
                   f'<text x="48" y="{y+6}" text-anchor="end">{v}</text>')
    for i in range(7):
        label = "0" if i == 3 else f"{i-3:+d}".replace("-", "−")
        out.append(f'<text x="{82+i*80}" y="324" text-anchor="middle">{label}</text>')
    out.append('<text x="322" y="359" text-anchor="middle">Label shift in pair positions · 0 = observed</text>')
    for idx, name in enumerate(("audio", "delayed") if audio else PANELS):
        color = COLORS[idx]
        curve = data["natural"][name]["all"]["observed"] if audio else data[name]["word"]["offsets"]
        if not all(-95 < v < high - 10 for v in curve):
            raise ValueError("Revise axis limits")
        coords = [(82 + i * 80, zero - scale * v) for i, v in enumerate(curve)]
        x = 40 + idx * 310
        dash = ' stroke-dasharray="7 5"' if idx else ""
        series = " ".join(f"{a},{b:.2f}" for a, b in coords)
        count = 8 if audio else data[name]["word"]["primary"]["n"]
        label = ("Sound resumes", "1 s later")[idx] if audio else NAMES[idx]
        out.append(f'<g fill="{color}"><path d="M{x-20} 50h40" stroke="{color}" stroke-width="3"{dash}/>'
                   f'{point(x, 50, idx)}<text x="{x+28}" y="56">{label}<tspan> · {count} groups</tspan></text>'
                   f'<polyline fill="none" points="{series}" stroke="{color}" stroke-width="3"{dash}/>')
        out.extend(point(a, b, idx) for a, b in coords)
        anchor = 'end' if audio and idx else 'start'
        label_x = (305 if audio else 393) if idx else 340
        label_y = coords[3][1] + (-12 if audio and idx else 3)
        out.append(f'<text x="{label_x}" y="{label_y:.2f}" text-anchor="{anchor}" '
                   f'font-weight="bold">{signed(curve[3])}</text></g>')
    return "".join(out) + "</g></svg>\n"


def sensitivity(data):
    rows = []
    for key, desc in CHECKS:
        cells = []
        for name in PANELS:
            panel = data[name]
            stats = panel["word"]["isolated"] if key == "isolated" else panel[key]["primary"]
            cells.append(f'<td>{signed(stats["median"])} <span>{stats["positive"]}/{stats["n"]}</span></td>')
        rows.append(f'<tr><th scope="row">{desc}</th>{"".join(cells)}</tr>')
    return "".join(rows)


def material(root):
    data = check_report(root)
    svg = vector(data)
    curves = [data[k]["word"]["offsets"] for k in PANELS]
    csv = ["shift_pairs,natural_median_per_10000,design_median_per_10000"]
    buttons = []
    for i, (a, b) in enumerate(zip(*curves, strict=True)):
        csv.append(f"{i-3},{a},{b}")
        label = f"{i-3:+d}".replace("-", "−") if i != 3 else "0"
        buttons.append(f'<button type="button" aria-pressed="{str(i == 3).lower()}" '
                       f'data-natural="{signed(a)}" data-task="{signed(b)}">{label}</button>')
    return svg, "\n".join(csv) + "\n", "".join(buttons), sensitivity(data)
