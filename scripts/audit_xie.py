"""Reaggregate Supplementary Note 4 of Xie et al. v1 without executing formulas.

Two PDF engines and two parses must agree on every role, problem, field and
missing value. Printed values are retained separately from arithmetic summaries.
"""

import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from hashlib import sha256
import io
import itertools
import json
import math
from pathlib import Path
import re
import statistics

DIGEST = "a995b9bf7868478bd13041c5adc05df40153b539e4b850f2e84cf2747789751f"
FOLDER = Path(__file__).resolve().parents[1] / "data"
CSV = FOLDER / "xie_v1_supplement.csv"
JSON = FOLDER / "xie_v1_audit.json"
COLUMNS = ("group", "problem", "role", "pdf_start", "pdf_end", "acc", "nmse", "tokens")
LABEL = {"search controller": "LLM-PySR", "pysr": "PySR", "llmsr": "LLM-SR",
         "drsr": "DrSR", "equation author": "Equation author", "candidate decider": "Candidate decider"}
GROUPS = {"ai_feynman": 74, "complex_formula": 7, "battery": 1}
# Extended Data Table 1, PDF pp. 13–14. Printed means and stated standard deviations.
PRINTED = {
    "LLM-PySR": ((.958, .165), (.034, .023), (91273, 74873)),
    "Equation author": ((.892, .259), (.387, 2.050), (449627, 315861)),
    "Candidate decider": ((.952, .183), (.030, .135), (102527, 89787)),
    "PySR": ((.922, .237), (.104, .170), None),
    "LLM-SR": ((.892, .270), (.051, .028), (2208135, 464128)),
    "DrSR": ((.665, .385), (.169, .068), (2835147, 893329)),
}


def ensure(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse_text(pages):
    """Partition continuous text at explicit problem and role boundaries."""
    text = "\n".join(pages)
    records = {}
    for group_block in re.split(r"(?m)^\s*Dataset group:\s*", text)[1:]:
        group = group_block.splitlines()[0].strip()
        for problem_block in re.split(r"(?m)^\s*Problem:\s*", group_block)[1:]:
            name = problem_block.splitlines()[0].strip()
            for role_block in re.split(r"(?m)^\s*Role:\s*", problem_block)[1:]:
                role = LABEL[role_block.splitlines()[0].strip()]
                key = (group, name, role)
                ensure(key not in records, "duplicate_primary")
                values = []
                for field in ("ACC", "NMSE", "Token usage"):
                    hits = re.findall(r"(?m)^\s*" + field + r":[ \t]*([^\r\n]+)", role_block)
                    ensure(len(hits) <= 1 and (hits or field == "Token usage"), "field_count")
                    value = "".join(hits[0].split()) if hits else "N/A"
                    values.append(Decimal(value) if value != "N/A" else None)
                records[key] = tuple(values)
    return records


def parse_layout(by_page):
    """An independent line scanner also associates each value with its page."""
    records, pages = {}, {}
    group = name = role = None
    for number, lines in by_page:
        for line in lines:
            label, sep, data = line.strip().partition(":")
            if not sep:
                continue
            data = data.strip()
            if label == "Dataset group":
                group = data
                name = role = None
            elif label == "Problem":
                name, role = data, None
            elif label == "Role":
                role = LABEL[data]
                key = (group, name, role)
                ensure(key not in records and name is not None, "duplicate_or_unplaced_role")
                records[key], pages[key] = {}, [number]
            elif label in ("ACC", "NMSE", "Token usage"):
                ensure(role and label not in records[key], "duplicate_or_unplaced_metric")
                records[key][label] = None if data == "N/A" else Decimal(data.replace(" ", ""))
                pages[key].append(number)
    formatted = {key: (v["ACC"], v["NMSE"], v.get("Token usage")) for key, v in records.items()}
    return formatted, pages


def validate(primary, secondary):
    ensure(primary == secondary, "independent_pdf_decoders_disagree")
    tally = Counter(key[0] for key in primary)
    ensure(tally == {g: n*len(LABEL) for g, n in GROUPS.items()}, "group_totals")
    roles = defaultdict(set)
    for (group, name, role), (acc, nmse, tokens) in primary.items():
        roles[group, name].add(role)
        missing = (group, name, role) == ("ai_feynman", "III.19.51", "LLM-PySR")
        if missing:
            ensure(acc == -1 and nmse is None, "sentinel_changed")
        else:
            ensure(acc is not None and 0 <= acc <= 1 and nmse is not None
                   and nmse.is_finite() and nmse >= 0, "invalid_prediction_score")
        if group == "ai_feynman":
            ensure(tokens is not None and tokens == int(tokens) and tokens >= 0, "token_count")
    ensure(all(s == set(LABEL.values()) for s in roles.values()), "incomplete_panel")


def from_pdf(path):
    import pdfplumber
    import pypdf
    ensure(sha256(path.read_bytes()).hexdigest() == DIGEST, "edition_mismatch")
    reader = pypdf.PdfReader(path)
    ensure(len(reader.pages) == 119, "page_count")
    primary = parse_text([reader.pages[i].extract_text() for i in range(26, 113)])
    with pdfplumber.open(path) as document:
        def pages():
            for i in range(26, 113):
                pg = document.pages[i]
                lines = pg.extract_text(x_tolerance=2, y_tolerance=2).splitlines()
                yield i+1, lines
                pg.flush_cache()
        secondary, locators = parse_layout(pages())
    validate(primary, secondary)
    return primary, locators, {"pypdf": pypdf.__version__, "pdfplumber": pdfplumber.__version__}


def _mean(vec):
    return math.fsum(vec) / len(vec)


def stats(vec):
    out = {"n": len(vec), "mean": _mean(vec), "median": statistics.median(vec)}
    if len(vec) > 1:
        out.update(sd=statistics.stdev(vec), variance=statistics.variance(vec))
    return out


def contrast(left, right):
    ensure(set(left) == set(right) and bool(left), "unequal_cases")
    # Keep a very small tolerance for numbers printed with 12 significant digits.
    diff = [left[k]-right[k] for k in sorted(left)]
    wins, losses = (sum(sign*v > 1e-12 for v in diff) for sign in (1, -1))
    out = {"n": len(diff), "mean_difference": _mean(diff),
           "median_difference": statistics.median(diff), "higher": wins, "lower": losses,
           "tied": len(diff)-wins-losses}
    if len(diff) > 1:
        total = math.fsum(diff)
        omitted = [(total-d)/(len(diff)-1) for d in diff]
        out["leave_one_out_mean_range"] = [min(omitted), max(omitted)]
    return out


def aggregate(records, group):
    available = {name for g, name, _ in records if g == group}
    roles = tuple(LABEL.values())
    valid = set.intersection(*[{name for name in available if records[group, name, role][0] >= 0}
                               for role in roles])
    out = {"n": len(available), "common_n": len(valid), "excluded_common": sorted(available-valid),
           "methods": {}, "pairs": []}
    ensure(len(available) == GROUPS[group], "problem_totals")
    subsets = {}
    for role in roles:
        data = {name: records[group, name, role] for name in sorted(available)}
        valid_cases = {k for k, row in data.items() if row[0] >= 0}
        acc = [float(data[k][0]) for k in sorted(valid_cases)]
        err = [float(data[k][1]) for k in sorted(valid_cases)]
        metrics = {"n_missing": len(data)-len(acc), "acc": stats(acc), "nmse": stats(err),
                   "perfect_tolerance": sum(x == 1 for x in acc),
                   "all_attempt_acc_bounds": [math.fsum(acc)/len(data),
                                              (math.fsum(acc)+len(data)-len(acc))/len(data)]}
        if group == "ai_feynman":
            used = [int(d[2]) for d in data.values()]
            metrics["tokens"] = {**stats(used), "sum": sum(used)}
            metrics["repeated_positive_tokens"] = {str(k): n for k, n in Counter(used).items()
                                                   if k > 0 and n > 1}
        subsets[role] = {}
        for idx, name in enumerate(("acc", "nmse")):
            vals = {k: float(data[k][idx]) for k in sorted(valid)}
            metrics["common_"+name] = stats(list(vals.values()))
            subsets[role][name] = vals
        out["methods"][role] = metrics
    for left, right in itertools.combinations(roles, 2):
        out["pairs"].append({"left": left, "right": right,
                             **{metric: contrast(subsets[left][metric], subsets[right][metric])
                                for metric in ("acc", "nmse")}})
    return out



def encode_rows(records, locators):
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(COLUMNS)
    for key in sorted(records):
        pages = locators[key]
        w.writerow((*key, min(pages), max(pages), *records[key]))
    return out.getvalue().encode("utf-8")


def read_rows(raw):
    stream = csv.reader(io.StringIO(raw.decode("utf-8")))
    ensure(tuple(next(stream)) == COLUMNS, "csv_header")
    rows, locators = {}, {}
    for row in stream:
        ensure(len(row) == len(COLUMNS), "csv_shape")
        key = tuple(row[:3])
        ensure(key not in rows and all(key), "duplicate_or_empty_key")
        low, high = map(int, row[3:5])
        ensure(27 <= low <= high <= 113, "invalid_page")
        locators[key] = [low, high]
        rows[key] = tuple(Decimal(z) if z else None for z in row[5:])
    validate(rows, rows)
    ensure(encode_rows(rows, locators) == raw, "csv_not_canonical")
    return rows


def make_summary(raw):
    records = read_rows(raw)
    obj = {
        "source": "https://arxiv.org/pdf/2607.04156v1",
        "source_sha256": DIGEST, "csv_sha256": sha256(raw).hexdigest(),
        "study": "Xie et al. v1, Supplementary Note 4, PDF pp. 27–113",
        "printed_table": "Extended Data Table 1, PDF pp. 13–14, AI Feynman group",
        "printed_mean_sd": {key: dict(zip(("acc", "nmse", "tokens"), values))
                            for key, values in PRINTED.items()},
        "definitions": {
            "acc": "Pointwise accuracy within 10% relative error, averaged over problems.",
            "nmse": "As printed for each problem. Smaller is better.",
            "tokens": "All 74 attempts in the AI Feynman group, including the sentinel.",
            "bounds": "Replace missing accuracy by 0 or 1. These are not confidence intervals.",
            "paired": "Common valid problems only. Higher and lower compare left minus right.",
            "sd": "Sample standard deviation across equations. Singletons have no SD.",
        },
        "groups": {name: aggregate(records, name) for name in GROUPS},
    }
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
            + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Re-extract from the pinned PDF edition")
    parser.add_argument("--write", action="store_true", help="Replace the two audit files from PDF")
    args = parser.parse_args()
    if args.write and not args.pdf:
        parser.error("--write requires --pdf")
    if args.pdf:
        rows, locators, versions = from_pdf(args.pdf)
        print("PDF agreement", versions)
        raw = encode_rows(rows, locators)
    else:
        raw = CSV.read_bytes()
    summary = make_summary(raw)
    if args.write:
        CSV.write_bytes(raw)
        JSON.write_bytes(summary)
    ensure(raw == CSV.read_bytes(), "extracted_data_drift")
    ensure(summary == JSON.read_bytes(), "summary_or_input_drift")
    print("Verified", sha256(raw).hexdigest(), "rows", len(read_rows(raw)))


if __name__ == "__main__":
    main()
