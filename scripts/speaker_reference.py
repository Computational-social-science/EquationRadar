"""Independent reverse-placement reference for the speaker-conditioned null."""

from collections import Counter, defaultdict
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Context, Decimal, localcontext
from math import comb, log2


@dataclass(frozen=True)
class ReferenceOrder:
    """Adjacent match probabilities and the number of admissible word orders."""

    probabilities: tuple[Decimal, ...]
    orders: int
    log2_orders: float


def _order_count(
    codes: tuple[int, ...],
    debuts: tuple[bool, ...],
    residuals: Mapping[int, Counter[int]],
    available: list[int],
) -> int:
    """Choose each type's suffix slots after assigning all later types."""
    orders = 1
    for slot in range(len(codes) - 1, -1, -1):
        if debuts[slot]:
            for code, copies in residuals.get(slot, {}).items():
                orders *= comb(available[code], copies)
                available[code] -= copies
        else:
            available[codes[slot]] += 1
    return orders


def _pair_probability(
    pair: tuple[int, int],
    available: list[int],
    copies: Mapping[int, int],
    earlier: Decimal,
) -> Decimal:
    """Mix matching on this type with matching after neither slot takes it."""
    first_code, second_code = pair
    first_slots, second_slots = available[first_code], available[second_code]
    first_copies, second_copies = copies.get(first_code, 0), copies.get(second_code, 0)
    first_other = first_slots - first_copies
    second_other = second_slots - second_copies
    if first_code == second_code:
        second_slots -= 1
        second_copies -= 1
        second_other -= 1

    choices = first_slots * second_slots
    if choices <= 0:
        return Decimal(0)
    both = first_copies * second_copies
    neither = first_other * second_other
    return (both + neither * earlier) / choices


def _adjacent_probabilities(
    codes: tuple[int, ...],
    debuts: tuple[bool, ...],
    residuals: Mapping[int, Counter[int]],
    available: list[int],
) -> tuple[Decimal, ...]:
    free_pairs = {
        slot: tuple(sorted((codes[slot - 1], codes[slot])))
        for slot in range(1, len(codes))
        if not (debuts[slot - 1] or debuts[slot])
    }
    pairs_by_code = defaultdict(set)
    for pair in free_pairs.values():
        for code in pair:
            pairs_by_code[code].add(pair)

    zero = Decimal(0)
    matching = dict.fromkeys(free_pairs.values(), zero)
    probabilities = [zero] * (len(codes) - 1)
    for slot, code in enumerate(codes):
        if debuts[slot]:
            # Replay the suffix capacities in the opposite direction.
            copies = residuals.get(slot, {})
            for active_code, count in copies.items():
                available[active_code] += count
            affected_pairs = {
                pair
                for active_code in copies
                for pair in pairs_by_code.get(active_code, ())
            }
            for pair in affected_pairs:
                matching[pair] = _pair_probability(pair, available, copies, matching[pair])
            continue

        if slot in free_pairs:
            probabilities[slot - 1] = matching[free_pairs[slot]]
        else:
            # A fixed debut can match a following free slot only via its own copies.
            copies = residuals.get(slot - 1, {})
            probabilities[slot - 1] = Decimal(copies.get(code, 0)) / available[code]
        available[code] -= 1
    return tuple(probabilities)


def reference_order(
    words: Sequence[Hashable],
    speakers: Sequence[Hashable],
    *,
    precision: int = 50,
) -> ReferenceOrder:
    """Condition on recording-wide debuts, speaker slots and each code's counts.

    Each descending placement has a deterministic number of choices regardless
    of the later types' selected slots. Consequently uniform placement at every
    step gives the same probability to each admissible distinct word order.
    """
    if len(words) != len(speakers):
        raise ValueError("words and speakers must have the same length")
    context = Context(prec=precision)
    speaker_codes: dict[Hashable, int] = {}
    codes = tuple(speaker_codes.setdefault(speaker, len(speaker_codes)) for speaker in speakers)
    first_slots: dict[Hashable, int] = {}
    debuts = tuple(first_slots.setdefault(word, slot) == slot for slot, word in enumerate(words))
    residuals: defaultdict[int, Counter[int]] = defaultdict(Counter)
    for slot, word in enumerate(words):
        if not debuts[slot]:
            residuals[first_slots[word]][codes[slot]] += 1

    available = [0] * len(speaker_codes)
    orders = _order_count(codes, debuts, residuals, available)
    # Each transform uses one guarded Decimal division. Round at the output.
    with localcontext(context) as working:
        working.prec += len(str(len(codes))) + 4
        probabilities = _adjacent_probabilities(codes, debuts, residuals, available)
        working.prec = context.prec
        return ReferenceOrder(tuple(+probability for probability in probabilities), orders, log2(orders))
