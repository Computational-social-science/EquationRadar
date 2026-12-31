"""Display the locked M2 test alongside the measured break profiles."""

from hashlib import sha256
import json

if __package__:
    from .alignment_publication import signed, vector
else:
    from alignment_publication import signed, vector

ROWS = (("natural", "transcript", "Natural · transcript"),
        ("scenario", "transcript", "Design · transcript"),
        ("natural", "audio", "Natural · 150 ms"),
        ("natural", "short", "Natural · 100 ms"),
        ("natural", "long", "Natural · 200 ms"),
        ("natural", "delayed", "Natural · 1 s delay"))


def load_result(root):
    path = root / "data/phase1"
    data = json.loads((path / "conditional.json").read_bytes())
    seal = (path / "conditional_design.json").read_bytes()
    if sha256(seal).hexdigest() != data["design"] or data["draws"] != 1999:
        raise ValueError("Simulation design mismatch.")
    for f, digest in json.loads(seal)["files"].items():
        if sha256((root / f).read_bytes()).hexdigest() != digest:
            raise ValueError("Calibration input changed " + f)
    return data


def cells(s):
    if not s["supported"]:
        return '<td colspan="3">Insufficient support</td>'
    tail = s["max7"]
    return (f'<td>{signed(s["observed"][3])}</td><td>{tail["exceedances"]:,}</td>'
            f'<td>{tail["p"]:.4f}</td>')


def summary(data):
    out = []
    rows = ["panel,marker,subset,shift,observed,null_q025,null_median,null_q975"]
    for panel, key, label in ROWS:
        check = data[panel][key]
        out.append(f'<tr><th scope="row">{label}</th>{cells(check["all"])}{cells(check["clean"])}</tr>')
        for subset in ("all", "clean"):
            values = check[subset]
            if not values["supported"]:
                rows.append(f"{panel},{key},{subset},,,,,")
                continue
            for j, x in enumerate(values["observed"]):
                q = [a[j] for a in values["null_q025_q50_q975"]]
                rows.append(f"{panel},{key},{subset},{j-3},{x},{q[0]},{q[1]},{q[2]}")
    return "".join(out), "\n".join(rows) + "\n"


def conditional_material(root):
    data = load_result(root)
    if not (data["audio_rule"] and data["transcript_rule"]) or data["natural"]["delayed"]["all"]["passed"]:
        raise ValueError("Review acoustic decision.")
    rows, csv = summary(data)
    curves = [data["natural"][k]["all"]["observed"] for k in ("audio", "delayed")]
    return vector(data, audio=True), rows, csv, json.dumps([[signed(v) for v in c] for c in curves]), pilot_table(root)

def pilot_table(root):
    data = json.loads((root / "data/phase1/peak_results.json").read_bytes())
    rows = []
    labels = {"pooled": "Pooled rate", "centre": "Centre only", "frequency": "Prefix frequency",
              "centre_frequency": "Centre × frequency", "mean": "Mean of cell rates",
              "linear": "Linear fit", "pysr": "PySR", "operon": "Operon", "aifeynman": "AI Feynman 2.0"}
    for key, label in labels.items():
        fits = [r for r in data["records"] if r["method"] == key]
        valid = sum(r["valid"] for r in fits)
        cells = [f'<tr><th scope="row">{label}</th><td>{valid}/{len(fits)}</td>']
        for group in ("held_A", "held_B"):
            rates = [r[group]["mse"] for r in fits if group in r]
            if not rates:
                cells.append("<td>Unavailable</td>")
                continue
            value = sorted(rates)[len(rates)//2]
            if key != "centre_frequency" and value <= data["decision"]["best_control"][group]:
                raise ValueError("Revisit pilot interpretation")
            cells.append(f"<td>{value:.6f}</td>")
        rows.append("".join(cells) + "</tr>")
    return "".join(rows)
