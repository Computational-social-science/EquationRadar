"""Two accessible vector panels generated from the same paired counts as the table."""

from html import escape
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
INK = "#142f40"
GREEN = "#006e67"
ORANGE = "#b44613"


def points():
    obj = json.loads((DATA / "srbench_2021_pairs.json").read_text(encoding="utf-8"))
    rows = sorted((r for r in obj["pairs"] if r["domain"] == "Feynman"), key=lambda r: r["noise"])
    if [p["noise"] for p in rows] != [0, .001, .01, .1]:
        raise ValueError("unexpected noise levels")
    return rows


def label(x, y, words, size=14, color=INK, weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{color}">{escape(str(words))}</text>')


def plot(rows, key, letter, title, offset):
    parts = [f'<g transform="translate({offset} 0)">',
             label(8, 31, letter, 21, weight=700), label(34, 31, title, 18, weight=700)]
    x = (75, 193, 311, 429)
    for tick in (0, 25, 50, 75, 100):
        y = 262 - 2*tick
        parts += [f'<path d="M57 {y} H449" stroke="#d6e0e4" stroke-width="1"/>',
                  label(47, y+5, f"{tick}%", 13, "#506573", anchor="end")]
    for pos, record in zip(x, rows, strict=True):
        parts += [label(pos, 286, f'{100*record["noise"]:g}%', 14, weight=600, anchor="middle"),
                  label(pos, 308, f'n={record["shared_n"]:,}', 13, "#526876", anchor="middle")]
    for method, side, color in [("AI Feynman 2.0", "left_hits", GREEN),
                                ("Operon", "right_hits", ORANGE)]:
        data = [100*p[key][side]/p["shared_n"] for p in rows]
        xy = " ".join(f"{u},{262-2*v:.5f}" for u, v in zip(x, data))
        dash = ' stroke-dasharray="8 5"' if side == "right_hits" else ""
        parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" '
                     f'points="{xy}" stroke-linecap="round" stroke-linejoin="round"{dash}/>')
        for i, (loc, rate) in enumerate(zip(x, data)):
            y = 262-2*rate
            record = rows[i]
            tip = (f'{method}, {record["noise"]*100:g}% noise, '
                   f'{record[key][side]}/{record["shared_n"]} trials ({rate:.2f}%)')
            mark = (f'<circle cx="{loc}" cy="{y:.5f}" r="5.3" fill="{color}" stroke="white"/>'
                    if side == "left_hits" else
                    f'<path d="M{loc-5} {y-5:.5f} h10 v10 h-10Z" stroke="{color}" '
                    'fill="white" stroke-width="2.4"/>')
            parts.append(f'<g><title>{escape(tip)}</title>{mark}</g>')
            if i in (0, 3):
                top = (side == "left_hits") == (key == "symbolic")
                ytext = y-12 if top else y+21
                tx = loc
                if key == "symbolic" and i == 3:
                    tx, ytext = ((421, 223) if top else (376, 247))
                    if not top:
                        parts.append(f'<path d="M396 246L423 259" stroke="{color}" fill="none"/>')
                parts.append(label(tx, round(ytext, 1), f"{rate:.2f}", 14, color, 700, "middle"))
    parts += [label(251, 338, "Target noise (% of RMS)", 14, anchor="middle"), "</g>"]
    return "".join(parts)


def vector(which="both"):
    rows = points()
    items = (("symbolic", "a", "Symbolic success"), ("fit", "b", "Test R² > 0.999"))
    data = [j for j in items if which in ("both", j[0])]
    width = 472*len(data)
    height = 398 if which == "both" else 350
    body = "".join(plot(rows, *item, index*472) for index, item in enumerate(data))
    if which == "both":
        body += ('<path d="M278 373h40" stroke="#006e67" stroke-width="3"/>'
                 '<circle cx="298" cy="373" r="5.2" fill="#006e67"/>'
                 + label(330, 379, "AI Feynman 2.0", 16, weight=600)
                 + '<path d="M503 373h40" stroke="#b44613" stroke-width="3" stroke-dasharray="7 4"/>'
                 '<rect x="518" y="368" width="10" height="10" fill="white" stroke="#b44613" '
                 'stroke-width="2"/>' + label(555, 379, "Operon", 16, weight=600))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" font-family="Arial,Helvetica,sans-serif">'
            '<title>SRBench Feynman results across four target-noise settings</title>'
            '<desc>AI Feynman leads on symbolic success. Operon leads on test R squared '
            'above 0.999 for the same trial keys at every noise level. Markers give measured points. '
            'Noise categories have equal spacing. Percentages appear at the endpoints.</desc>'
            '<rect width="100%" height="100%" fill="#fff"/>'+body+'</svg>\n')
