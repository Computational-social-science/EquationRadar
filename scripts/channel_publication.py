"""Create the held-component figure from the checked meeting ledger."""
from math import ceil, log10, floor

if __package__:
    from .verify_channel_transfer import verify
else:
    from verify_channel_transfer import verify


VIEWS = (("A", "all", "Mean rotation"), ("W", "all", "Best rotation"),
         ("A", "clean", "Mean · exclusions"), ("W", "clean", "Best · exclusions"))


def pairs(data, name, panel):
    raw, low = [data["panels"][s][panel][name] for s in ("raw", "isolated")]
    return [(x["mean"], y["mean"]) for x, y in zip(raw["groups"], low["groups"], strict=True)]


def scale(data):
    values = [v for k, p, _ in VIEWS for row in pairs(data, k, p) for v in row]
    low, high = min(0, min(values)), max(0, max(values))
    step = 10**max(0, floor(log10(max(1, high-low)/4)))
    step *= next(x for x in (1, 2, 5, 10) if x*step*4 >= high-low)
    return floor(low/step)*step, max(step, ceil(high/step)*step), step


def sign(x):
    return f"{x:+.1f}".replace("-", "−")


def plot(data, name, panel, label, limits):
    low, high, step = limits
    def xpos(v):
        return 86+273*(v-low)/(high-low)

    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 551 406" font-family="Arial,Helvetica,sans-serif" '
        f'font-size="17" role="img" aria-label="{label}. Designated minus rotated contrasts per 10,000 pairs">',
        '<rect width="551" height="406" fill="white"/>',
        '<g fill="#122f41"><circle cx="14" cy="19" r="6.5" fill="#006b64"/>'
        '<text x="29" y="25">All marks</text><rect x="155" y="13" width="12" height="12" fill="#ac451b"/>'
        '<text x="175" y="25">After waveform screening</text>',
        '<text x="6" y="62">Group</text><text x="455" text-anchor="end" y="62">All</text>'
        '<text x="544" text-anchor="end" y="62">Screened</text>']
    for tick in range(int(low), int(high)+1, int(step)):
        x = xpos(tick)
        color = "#516d79" if not tick else "#dae3e6"
        elements.append(f'<path d="M{x:.3f} 73V355" stroke="{color}" stroke-width="{2 if not tick else 1}"/>'
                        f'<text x="{x:.3f}" y="62" text-anchor="middle">{tick}</text>')
    for i, (a, b) in enumerate(pairs(data, name, panel), 1):
        y = i*40+53
        elements.append(f'<g><text x="8" y="{y+6}" font-weight="bold">G{i}</text>'
                        f'<path d="M{min(xpos(0),xpos(a)):.3f} {y-5}H{max(xpos(0),xpos(a)):.3f}" '
                        'stroke="#006b64" stroke-width="2"/>'
                        f'<path d="M{min(xpos(0),xpos(b)):.3f} {y+6}H{max(xpos(0),xpos(b)):.3f}" '
                        'stroke="#ac451b" stroke-width="2" stroke-dasharray="4 2"/>'
                        f'<circle cx="{xpos(a):.3f}" cy="{y-5}" r="5.5" fill="#006b64"/>'
                        f'<rect x="{xpos(b)-5:.3f}" y="{y+1}" width="10" height="10" fill="#ac451b"/>'
                        f'<text x="455" y="{y+6}" text-anchor="end" fill="#006b64">{sign(a)}</text>'
                        f'<text x="544" y="{y+6}" text-anchor="end" fill="#a84017">{sign(b)}</text></g>')
    elements.append('<text x="275" y="391" text-anchor="middle">Designated minus rotated contrast per 10,000 pairs</text></g></svg>')
    return "".join(elements)


def summary(data, name, panel, label):
    rows = []
    for kind, text in (("raw","All"), ("isolated","Screened")):
        tab = data["panels"][kind][panel][name]
        tail = "Descriptive"
        if name == "A":
            tail = f'{tab["p"]:.5f}' if tab["complete"] else "Incomplete"
        rows.append(f'<tr><th scope="row">{label}</th><td>{text}</td><td>{tab["n_supported"]}</td>'
                    f'<td>{tab["positive"]}/7</td><td>{tab["median"]:+.2f}</td><td>{tail}</td></tr>')
    return "".join(rows)


def meeting_table(data):
    rows = []
    for i, cohort in enumerate(data["scope"]["held"], 1):
        for key in cohort:
            obs = data["meetings"][key]
            a = obs["raw"]
            row = a["assignments"][0]["flagged"]
            after = obs["isolated"]["assignments"][0]["flagged"]
            filtered = obs["isolated"]["A"]
            value = f"{filtered:+.2f}" if filtered is not None else "Undefined"
            rows.append(f'<tr><th scope="row">G{i} · {key}</th><td>{obs["eligible_pairs"]:,}</td>'
                        f'<td>{row["matches"]} / {row["n"]:,}</td><td>{after["matches"]} / {after["n"]:,}</td>'
                        f'<td>{a["A"]:+.2f}</td><td>{value}</td></tr>')
    return "".join(rows)


def transfer_material(root):
    data, advance = verify(root)
    limits = scale(data)
    charts, labels, rows = [], [], []
    for i, (name, panel, label) in enumerate(VIEWS):
        chart = plot(data, name, panel, label, limits)
        if not i:
            first = chart
        hidden = " hidden" if i else ""
        charts.append(f'<div class="ct-plot"{hidden}>{chart}</div>')
        labels.append(f'<button type="button" aria-pressed="{str(not i).lower()}">{label}</button>')
        rows.append(summary(data, name, panel, label))
    return dict(ct_plots="".join(charts), ct_options="".join(labels), ct_rows="".join(rows),
                ct_meetings=meeting_table(data), ct_svg=first, ct_decision="Advance" if advance else "Do not advance")
