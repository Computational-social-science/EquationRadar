"""Adjacent-repeat reference when all within-tier media boundaries are unknown."""

from __future__ import annotations

from collections import Counter
from decimal import Context, localcontext

from bench_harness.sbc_words import SBCRecording
from scripts.boundary_reference import _AtomTotals, _future_total, _schedule


_ATOMS = ("miss", "hit", "same", "change")


def _atom(record: SBCRecording, left: int, equal_words: bool) -> str:
    right = left + 1
    same_speaker = record.speakers[left] == record.speakers[right]
    if record.units[left] > record.units[right]:
        raise ValueError("Main-tier indices are out of order")
    if record.units[left] == record.units[right]:
        if not same_speaker:
            raise ValueError("One main tier has inconsistent speaker indices")
        return "hit" if equal_words else "miss"
    return "same" if same_speaker else "change"


def reference_unknown(record: SBCRecording, *, precision: int) -> dict[str, _AtomTotals]:
    """Tabulate fixed observed-pair classes under one recording-wide M1 reference."""
    if len(record.words) != len(record.units) or len(record.words) != len(record.speakers):
        raise ValueError("Frozen word view has misaligned fields")

    atoms = []
    observed: Counter[str] = Counter()
    for left, (word, next_word) in enumerate(zip(record.words, record.words[1:])):
        equal_words = word == next_word
        atom = _atom(record, left, equal_words)
        atoms.append(atom)
        observed[atom] += int(equal_words)

    opportunities = Counter(atoms)
    schedule = _schedule(record.words)
    with localcontext(Context(prec=precision)):
        return {
            atom: {
                "opportunities": opportunities[atom],
                "observed_count": observed[atom],
                "m1_expected_count": _future_total(schedule, atoms, atom),
            }
            for atom in _ATOMS
        }
