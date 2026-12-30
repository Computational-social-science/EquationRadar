"""Held-out synthetic layout, evaluated against every compatible binary string."""

from collections import defaultdict
from fractions import Fraction
from itertools import product
import unittest

from bench_harness.sbc_words import _parse_recording
from scripts.measure_boundaries import ATOMS, check_truth, controls, verify_routes

# Six word slots. Only the A/B letters vary. Raw marks and the expected slot
# labels are specified here so no segmentation function constructs the target.
TEMPLATE = ("@Begin\n*P:\t{} {}\x150_5\x15\n\t{} {}\x153_9\x15\n"
            "*P:\t{}\x1510_12\x15\n*Q:\t{}\x1510_12\x15\n@End\n")
LABELS = ("inside", "moved", "inside", "same", "change")


def counts(seq, atom):
    return sum(seq[i] == seq[i+1] for i, key in enumerate(LABELS) if key == atom)


def truth(seq, peers):
    return {
        atom: (LABELS.count(atom), counts(seq, atom),
               str(Fraction(sum(counts(p, atom) for p in peers), len(peers))))
        for atom in ATOMS
    }


class JointBoundaryChecks(unittest.TestCase):
    def test_fixtures_enter_the_two_paths(self):
        controls()

    def test_all_short_strings(self):
        groups = defaultdict(list)
        for seq in product("AB", repeat=6):
            key = tuple((seq.count(w), seq.index(w) if w in seq else None) for w in "AB")
            groups[key].append(seq)
        compared = 0
        for peers in groups.values():
            for seq in peers:
                raw = TEMPLATE.format(*seq).encode()
                actual, _, _ = verify_routes(_parse_recording("tiny", raw), raw)
                check_truth(actual, truth(seq, peers))
                compared += 1
        self.assertEqual(compared, 64)

    def test_equal_total_can_hide_a_wrong_boundary(self):
        seq = tuple("ABBAAA")
        raw = TEMPLATE.format(*seq).encode()
        actual, _, _ = verify_routes(_parse_recording("tiny", raw), raw)
        target = truth(seq, [tuple(w) for w in ("ABBAAA", "ABABAA", "ABAABA", "ABAAAB")])
        check_truth(actual, target)
        wrong = dict(actual, moved=actual["change"], change=actual["moved"])
        with self.assertRaisesRegex(RuntimeError, "Constructed partition mismatch"):
            check_truth(wrong, target)
