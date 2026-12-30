"""Adjacent matches under speaker-stratified, recording-wide first positions."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
import math

Number = float | Fraction


@dataclass(frozen=True)
class SpeakerOrderResult:
    probabilities: tuple[Number, ...]
    log2_orders: float
    orders: int | None


class _Pools:
    """Track pool sizes and expected ordered equal-pair counts before a slot."""

    def __init__(self, speakers: int, exact: bool):
        self.zero = Fraction(0) if exact else 0.0
        self.exact = exact
        self.sizes = [0] * speakers
        self.within = [self.zero] * speakers
        self.cross: list[dict[int, Number]] = [{} for _ in range(speakers)]

    def divide(self, numerator: int | Number, denominator: int) -> Number:
        if denominator <= 0:
            raise ArithmeticError("An eligible draw has an empty pool.")
        return Fraction(numerator, denominator) if self.exact else numerator / denominator

    def release(self, copies: Counter[int]) -> None:
        for speaker, count in copies.items():
            self.sizes[speaker] += count
            self.within[speaker] += count * (count - 1)
        for (left, left_count), (right, right_count) in combinations(copies.items(), 2):
            mass = self.cross[left].get(right, self.zero) + left_count * right_count
            self.cross[left][right] = self.cross[right][left] = mass

    def draw(self, speaker: int) -> None:
        size = self.sizes[speaker]
        if size < 1:
            raise ArithmeticError("An eligible draw has an empty pool.")
        # Rescale by the ratio of eligible pair counts before and after a draw.
        # Dividing by the old pair count first preserves forced 0 and 1.
        if size > 2:
            rate = self.divide(self.within[speaker], size * (size - 1))
            self.within[speaker] = rate * ((size - 1) * (size - 2))
        else:
            self.within[speaker] = self.zero
        for other, mass in self.cross[speaker].items():
            other_size = self.sizes[other]
            if other_size == 0:
                continue
            rate = self.divide(mass, size * other_size)
            updated = rate * ((size - 1) * other_size)
            self.cross[speaker][other] = self.cross[other][speaker] = updated
        self.sizes[speaker] -= 1

    def match(self, left: int, right: int, released: Counter[int] | None) -> Number:
        if released is not None:
            probability = self.divide(released[right], self.sizes[right])
        elif left == right:
            size = self.sizes[left]
            probability = self.divide(self.within[left], size * (size - 1))
        else:
            mass = self.cross[left].get(right, self.zero)
            probability = self.divide(mass, self.sizes[left] * self.sizes[right])
        if self.exact:
            if not 0 <= probability <= 1:
                raise ArithmeticError("Invalid exact adjacent-match probability.")
            return probability
        if not math.isfinite(probability) or not -1e-12 <= probability <= 1 + 1e-12:
            raise ArithmeticError("Invalid adjacent-match probability.")
        return min(1.0, max(0.0, probability))


def _orders(
    pool_sizes: list[int], releases: dict[int, Counter[int]], exact: bool,
) -> tuple[float, int | None]:
    duplicates = (count for counts in releases.values() for count in counts.values())
    if exact:
        labelled = math.prod(pool_sizes)
        multiplicity = math.prod(math.factorial(count) for count in duplicates)
        distinct, remainder = divmod(labelled, multiplicity)
        if distinct < 1 or remainder:
            raise ArithmeticError("Invalid exact speaker-conditioned order count.")
        return math.log2(distinct), distinct

    # Cancel equal numerator and denominator factors before summing signed logs.
    factors = Counter(pool_sizes)
    for count in duplicates:
        factors.subtract(range(2, count + 1))
    log_orders = math.fsum(power * math.log2(factor) for factor, power in factors.items() if power)
    roundoff = 16 * math.ulp(1.0) * len(pool_sizes) * math.log2(max(pool_sizes, default=1))
    if not math.isfinite(log_orders) or log_orders < -roundoff:
        raise ArithmeticError("Invalid log speaker-conditioned order count.")
    return max(0.0, log_orders), None


def speaker_order(
    words: Sequence[Hashable], speakers: Sequence[Hashable], *, exact: bool = False,
) -> SpeakerOrderResult:
    """Return adjacent-match probabilities and ambiguity for a single recording.

    Condition on the speaker slots, the word counts within speaker, and each
    word's first position in the recording. Uniform labelled draws give uniform
    distinct orders because each order has the same labelling multiplicity.
    Use exact rational moments and integer counts for small controls.
    """
    if len(words) != len(speakers):
        raise ValueError("Words and speakers must have the same length.")

    codes: dict[Hashable, int] = {}
    slots = [codes.setdefault(speaker, len(codes)) for speaker in speakers]
    first_positions: dict[Hashable, int] = {}
    releases: dict[int, Counter[int]] = {}
    for position, (word, speaker) in enumerate(zip(words, slots, strict=True)):
        first = first_positions.setdefault(word, position)
        if first == position:
            releases[first] = Counter()
        else:
            releases[first][speaker] += 1

    pools = _Pools(len(codes), exact)
    probabilities: list[Number] = []
    pool_sizes: list[int] = []
    for position, speaker in enumerate(slots):
        released = releases.get(position)
        if released is not None:
            pools.release(released)
        if position + 1 < len(slots):
            probability = pools.zero
            if position + 1 not in releases:
                probability = pools.match(speaker, slots[position + 1], released)
            probabilities.append(probability)
        if released is None:
            pool_sizes.append(pools.sizes[speaker])
            pools.draw(speaker)
    if any(pools.sizes):
        raise ArithmeticError("Unused copies remain in speaker pools.")
    log_orders, orders = _orders(pool_sizes, releases, exact)
    return SpeakerOrderResult(tuple(probabilities), log_orders, orders)
