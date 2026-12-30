"""Match the same human word pairs to two conditional random orders."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, localcontext
from itertools import pairwise
import math

from bench_harness.position_bins import position_bins
from bench_harness.speaker_order import speaker_order
from bench_harness.speaker_support import support
from bench_harness.speech_boundaries import _atom, _recording_segments
from bench_harness.word_order import adjacent_expectations, analyze
from scripts import boundary_reference as independent
from scripts.boundary_ranges import uncertain_record, valid_record
from scripts.boundary_tables import ATOMS, EPS, combine
from scripts.measure_speech import require
from scripts.speaker_reference import reference_order
from scripts.verify_boundary_extrema import _Vector

UNKNOWN = ("miss", "hit", "same", "change")
RULES = ("tier", "segment")
SIDES = ("within", "across")


@dataclass(frozen=True)
class Measurement:
    m1: object
    m2: object
    vector: _Vector
    bins: list[dict]
    log1: float
    log2: float
    checks: dict


def classify(record, raw, affected):
    """Use independent segment readers, or leave every within-tier bit unknown."""
    if affected:
        result = []
        for words, codes, units in zip(pairwise(record.words), pairwise(record.speakers),
                                       pairwise(record.units), strict=True):
            if units[0] == units[1]:
                require(codes[0] == codes[1], "Speaker changed within a main tier.")
                result.append("hit" if words[0] == words[1] else "miss")
            else:
                result.append("same" if codes[0] == codes[1] else "change")
        return result
    segments = _recording_segments(record, raw)
    other = independent._segment_map(record, raw)
    result = [_atom(*triple) for triple in zip(pairwise(record.units), pairwise(record.speakers),
                                                pairwise(segments), strict=True)]
    require(len(other) == len(record.words) and len(result) == len(other) - 1
            and all(key == independent._atom(record, other, i) for i, key in enumerate(result)),
            "Independent transcript segmentations disagree.")
    return result


def feasibility(record, raw, affected):
    """Witness variation in category totals without computing expected counts."""
    keys = classify(record, raw, affected)
    tier = [key not in ("same", "change") for key in keys]
    segment = None if affected else [key == "inside" for key in keys]
    result = {}
    for rule, mask in zip(RULES, (tier, segment), strict=True):
        if mask is not None:
            one = support(record.words, record.speakers, mask)
            one["within"]["pairs"] = sum(mask)
            one["across"]["pairs"] = len(mask) - sum(mask)
            result[rule] = one
    return result


def summarize_support(rows):
    """Require witnesses in two recordings per direction and category."""
    result = {}
    for rule in RULES:
        known = [r[rule] for r in rows if rule in r]
        summary = {"certified_recordings": len(known),
                   "admissible_swaps": sum(r["admissible_swaps"] for r in known)}
        for side in SIDES:
            entry = {k: sum(r[side][k] for r in known)
                     for k in ("pairs", "movable_pairs", "increase", "decrease")}
            entry["sufficient"] = min(entry["increase"], entry["decrease"]) >= 2
            summary[side] = entry
        result[rule] = summary
    result["sufficient"] = all(result[r][s]["sufficient"] for r in RULES for s in SIDES)
    return result


def _cells(keys, hits, probabilities, affected):
    # The frozen envelope helper calls its expectation field m1_expected_count.
    # Keep this internal adapter local. Public M2 cells are explicitly renamed.
    cells = {key: [] for key in (UNKNOWN if affected else ATOMS)}
    observed = dict.fromkeys(cells, 0)
    for key, hit, p in zip(keys, hits, probabilities, strict=True):
        cells[key].append(p)
        observed[key] += int(hit)
    return {k: {"opportunities": len(values), "observed_count": observed[k],
                "m1_expected_count": math.fsum(values)} for k, values in cells.items()}


def _decimal_vector(record, keys, probs, affected, cells):
    # Work directly from decimal probabilities and a second traversal. In the
    # uncertain recording the endpoints are attainable by individual tier cuts.
    groups = UNKNOWN if affected else ATOMS
    expected = dict.fromkeys(groups, Decimal(0))
    counts = dict.fromkeys(groups, 0)
    hits = dict.fromkeys(groups, 0)
    for i, p in enumerate(probs):
        match = record.words[i] == record.words[i+1]
        if record.units[i] != record.units[i+1]:
            key = "same" if record.speakers[i] == record.speakers[i+1] else "change"
        elif affected:
            key = "hit" if match else "miss"
        else:
            key = keys[i]
        counts[key] += 1
        hits[key] += int(match)
        expected[key] += p
    gap = Decimal(0)
    for k in groups:
        require((counts[k], hits[k]) == (cells[k]["opportunities"], cells[k]["observed_count"]),
                "Pair inventory mismatch.")
        gap = max(gap, abs(expected[k] - Decimal(cells[k]["m1_expected_count"])))
    require(gap < Decimal("1e-8"), "Cell expectation mismatch.")
    delta = {k: hits[k] - expected[k] for k in groups}
    a, b = groups[:2]
    vector = _Vector(len(probs), sum(delta.values()), delta[a] + delta[b],
                     delta[a], delta[b] if affected else delta[a],
                     0 if affected else counts[a], 0 if affected else counts[b])
    return vector, float(gap)


def check_positions(bins, record, reverse, p1):
    """Recompute bin membership by multiplication, retaining integer numerators."""
    n = len(record.words) - 1
    require(len(bins) == 10, "Expected ten position rows per recording.")
    expected = [[0, 0, 0, Decimal(0), Decimal(0)] for _ in bins]
    for j in range(n):
        row = expected[10 * j // n]
        row[0] += 1
        row[1] += int(record.words[j] == record.words[j+1])
        row[2] += int(record.units[j] != record.units[j+1])
        row[3] += reverse[j]
        row[4] += Decimal(p1[j])
    for k, (size, hits, crossed, p, q) in enumerate(expected):
        row = bins[k]
        require(size and (size, hits, crossed) == (row["pairs"], row["matches"], row["crossed"]),
                "A word pair was misplaced.")
        require(row["x0"] == (k + .5) / 10 and row["x2"] == crossed / size
                and abs(row["y"] - 10_000 * hits / size) < EPS
                and abs(row["x1"] - float(10_000 * p / size)) < EPS
                and abs(row["m1"] - float(10_000 * q / size)) < EPS,
                "Position summary changed.")


def measure_record(record, raw, affected):
    keys = classify(record, raw, affected)
    hits = [a == b for a, b in pairwise(record.words)]
    across = [a != b for a, b in pairwise(record.units)]
    before = analyze(record.words, (1,))
    p1 = tuple(adjacent_expectations(record.words))
    after = speaker_order(record.words, record.speakers)
    p2 = after.probabilities
    reverse = reference_order(record.words, record.speakers, precision=50)
    coarse = reference_order(record.words, record.speakers, precision=28)
    require(0 <= after.log2_orders <= before.log2_fixed + EPS and reverse.orders == coarse.orders,
            "Conditioning expanded the admissible orders or reverse counts changed.")
    error = abs(after.log2_orders - reverse.log2_orders)
    require(error < EPS, "Forward and reverse log order counts disagree.")
    require(len(keys) == len(hits) == len(p2) and sum(hits) == before.lags[1].observed
            and abs(math.fsum(p1) - before.lags[1].fixed_first) < EPS,
            "M1 or pair eligibility changed.")
    c1 = _cells(keys, hits, p1, affected)
    c2 = _cells(keys, hits, p2, affected)
    # Reuse the original additive envelope for both references.
    envelope = uncertain_record if affected else valid_record
    m1, m2 = envelope(c1), envelope(c2)
    require(combine(m2.tier.values())["opportunities"] == len(keys), "Pair denominator changed.")
    bins = position_bins(hits, p1, p2, across)
    with localcontext() as ctx:
        ctx.prec = 60
        gap, drift = Decimal(0), Decimal(0)
        for f, a, b in zip(p2, reverse.probabilities, coarse.probabilities, strict=True):
            require(0 <= a <= 1 and 0 <= b <= 1 and 0 <= f <= 1, "Invalid probability.")
            gap = max(gap, abs(Decimal(f) - a))
            drift = max(drift, abs(a - b))
        require(gap < Decimal("1e-10") and drift < Decimal("1e-18"),
                "Pair probabilities disagree.")
        vector, cell_gap = _decimal_vector(record, keys, reverse.probabilities, affected, c2)
        check_positions(bins, record, reverse.probabilities, p1)
    return Measurement(m1, m2, vector, bins, before.log2_fixed, after.log2_orders, {
        "max_pair_gap": float(gap), "max_decimal_drift": float(drift),
        "max_cell_gap": cell_gap, "max_log2_orders_gap": error,
    })
