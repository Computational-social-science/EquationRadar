"""Replay the complete small-alphabet controls without any corpus input."""

from __future__ import annotations

import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import pairwise
import math
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench_harness.speaker_order import speaker_order
from bench_harness.speaker_support import support
from bench_harness.word_order import analyze
from scripts.measure_speech import STORE, render, require, sha, write_new
from scripts.speaker_cases import cases
from scripts.speaker_reference import reference_order

CONTROL = STORE / "speaker_controls.json"
SUITES = {
    "binary_0_to_6": [(n, 2, 2) for n in range(7)],
    "binary_7": [(7, 2, 2)],
    "three_words_three_codes_5": [(5, 3, 3)],
    "three_words_two_codes_6": [(6, 3, 2)],
}


def small_controls():
    """Equal observables allow unequal repeat counts. Two wrong nulls fail."""
    words, other, codes = "AABABB", "AABBBA", "112212"
    mask = [a == b for a, b in pairwise(codes)]
    left = speaker_order(words, codes, exact=True)
    right = speaker_order(other, codes, exact=True)
    require(left == right and left.orders == 2, "Different compatible orders were lost.")
    require([sum(a == b for a, b in pairwise(s)) for s in (words, other)] == [2, 3],
            "Incorrect repeat witness.")
    require(left.probabilities == (1, 0, Fraction(1, 2), Fraction(1, 2), Fraction(1, 2)),
            "Incorrect witness probabilities.")
    less = analyze(words, (1,), exact=True)
    require(less.orders_fixed == 3 and less.lags[1].fixed_first == Fraction(7, 3)
            and less.lags[1].fixed_first != sum(left.probabilities), "Ignored speakers passed.")
    # Code 2 has its local first A at position 4 or 6. Pinning it wrongly leaves one order.
    local = [tuple(zip(codes, s)).index(("2", "A")) for s in (words, other)]
    require(local == [3, 5] and len(set(local)) == left.orders, "Local debut control failed.")
    witness = support(words, codes, mask)
    require(witness["movable_pairs"] == 3 and witness["within"]["increase"]
            and witness["across"] == {"movable_pairs": 2, "increase": False, "decrease": False},
            "A movable location need not move the category total.")
    frozen = speaker_order("AABC", "1122", exact=True)
    require(frozen.orders == 1 and sum(frozen.probabilities) == 1,
            "A constrained singleton must remain fixed.")


def check_case(words, codes, count, matches):
    exact = speaker_order(words, codes, exact=True)
    fast = speaker_order(words, codes)
    reverse = reference_order(words, codes, precision=50)
    coarse = reference_order(words, codes, precision=28)
    require(exact.orders == count == reverse.orders == coarse.orders, "Order count mismatch.")
    require(exact.probabilities == matches, "Exact probabilities disagree with enumeration.")
    log_error = abs(fast.log2_orders - math.log2(count))
    error, deviation = 0., Decimal(0)
    for truth, estimate, hi, lo in zip(matches, fast.probabilities, reverse.probabilities,
                                        coarse.probabilities, strict=True):
        expected = Decimal(truth.numerator) / Decimal(truth.denominator)
        deviation = max(deviation, abs(hi - expected), abs(lo - expected))
        error = max(error, abs(estimate - float(truth)))
    require(error < 1e-10 and deviation < Decimal("1e-24") and log_error < 1e-8,
            "Numerical route exceeded the registered tolerance.")
    return error, deviation, log_error


def replay():
    small_controls()
    totals = {}
    with localcontext() as ctx:
        ctx.prec = 65
        for label, sizes in SUITES.items():
            rows, edges, nontrivial = 0, 0, 0
            worst = (0., Decimal(0), 0.)
            for triple in sizes:
                for words, codes, count, matches in cases(*triple):
                    errors = check_case(words, codes, count, matches)
                    worst = tuple(map(max, worst, errors))
                    rows += 1
                    edges += len(matches)
                    nontrivial += int(count > 1)
            require(rows == sum((a * c) ** n for n, a, c in sizes), "Incomplete enumeration.")
            totals[label] = {
                "sequences_with_codes": rows, "adjacent_probabilities": edges,
                "cases_with_multiple_orders": nontrivial,
                "max_forward_error": worst[0], "max_reverse_error": str(worst[1]),
                "max_log2_order_error": worst[2],
            }
    return {"study": "Z1-H.speaker", "source": "finite enumeration", "suites": totals}


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    mode = arg.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = arg.parse_args()
    result = replay()
    if args.write:
        write_new(CONTROL, result)
    else:
        require(CONTROL.read_bytes() == render(result).encode("utf-8"), "Controls differ.")
    print("Control suites", len(result["suites"]), sha(CONTROL))


if __name__ == "__main__":
    main()
