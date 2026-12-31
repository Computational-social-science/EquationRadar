"""Render the four mutually exclusive classes and the microphone diagnostic."""
from hashlib import sha256
import json

CELLS = (("neither", "Neither"), ("audio_only", "Sound only"),
         ("transcript_only", "Transcript only"), ("both", "Both"))
VIEWS = (("observed", "all", "26 meetings"), ("observed", "clean", "24 after exclusions"),
         ("delayed", "all", "1 s delay"), ("delayed", "clean", "Delay + exclusions"))


def locked(root, stem):
    path = root / "data/phase1"
    design = (path / f"{stem}_design.json").read_bytes()
    result = json.loads((path / f"{stem}.json").read_bytes())
    if result["design"] != sha256(design).hexdigest():
        raise ValueError("Result does not match design")
    for file, expected in json.loads(design)["files"].items():
        if sha256((root / file).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Input changed: {file}")
    return result


def plot(counts, title):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-8 0 536 360" role="img" '
           f'aria-label="Word repeats by marker, {title}" font-family="Arial, Helvetica, sans-serif" '
           'font-size="18" fill="#122f41">',
           '<rect x="-8" width="536" height="360" fill="white"/>',
           '<rect x="10" y="10" width="25" height="12" fill="#006b64"/>',
           '<text x="44" y="22">Observed repeat rate</text>',
           '<path d="M284 5v22" stroke="#a9451c" stroke-width="4"/>',
           '<text x="295" y="22">M2 expectation</text>']
    for j in range(6):
        x = 12 + 98*j
        out.append(f'<path d="M{x} 38V326" stroke="#dde6e6"/>'
                   f'<text x="{x}" y="349" text-anchor="middle">{j}%</text>')
    for i, (key, label) in enumerate(CELLS):
        c = counts[key]
        y = 59+73*i
        actual = 100*c["matches"]/c["n"]
        expected = 100*c["expected"]/c["n"]
        if max(actual, expected) > 5:
            raise ValueError("Review the common scale.")
        x = 12 + 98*expected
        out.append(f'<g><title>{label}, observed {actual:.2f}%, expected {expected:.2f}%</title>'
                   f'<text x="12" y="{y}" font-weight="bold">{label}</text>'
                   f'<text x="505" y="{y}" text-anchor="end">{c["matches"]:,} / {c["n"]:,}  ·  {actual:.2f}%</text>'
                   f'<rect x="12" y="{y+12}" width="{actual*98:.4f}" height="16" fill="#006b64"/>'
                   f'<path d="M{x:.4f} {y+6}v28" stroke="white" stroke-width="7"/>'
                   f'<path d="M{x:.4f} {y+6}v28" stroke="#a9451c" stroke-width="4"/></g>')
    return "".join(out) + "</svg>"


def joint_material(root):
    panels = locked(root, "joint")["panels"]
    head = locked(root, "headset")["markers"]
    buttons, figures, rows = [], [], []
    for i, (panel, subset, label) in enumerate(VIEWS):
        source = panels[panel][subset]
        graph = plot(source["counts"], label)
        buttons.append(f'<button type="button" aria-pressed="{str(i == 0).lower()}">{label}</button>')
        if not i:
            first = graph
        hidden = " hidden" if i else ""
        figures.append(f'<div class="joint-plot"{hidden}>{graph}</div>')
        row = [f'<tr><th scope="row">{label}</th>']
        for key in ("audio_only", "transcript_only", "paired"):
            c = source["contrasts"][key]
            row.append(f'<td>{c["observed"]:+.2f}</td><td>{c["tail"]["p"]:.4f}</td>')
        rows.append("".join(row) + "</tr>")
    assignments = [("Designated", head["own"])] + [
        (f'Rotation {r["rotation"]}', r) for r in head["rotations"]] + [("Mix", head["mix"])]
    channels = []
    for label, r in assignments:
        f = r["flagged"]
        channels.append(f'<tr><th scope="row">{label}</th><td>{f["matches"]} / {f["n"]}</td>'
                        f'<td>{r["adjusted_difference_per_10000"]:+.2f}</td></tr>')
    return {"buttons": "".join(buttons), "plots": "".join(figures), "rows": "".join(rows),
            "tracks": "".join(channels), "svg": first}
