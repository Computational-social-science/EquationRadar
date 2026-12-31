"""Exact one-sided sign summaries of meeting contrasts grouped by component."""

from math import comb, isfinite
from statistics import mean, median


SIGN_TOLERANCE = 1e-8


def _sign_tails(n):
    """Count equally likely fair-sign outcomes in each upper tail."""
    tails = [0] * (n + 1)
    tails[n] = 1
    for count in range(n - 1, -1, -1):
        tails[count] = tails[count + 1] + comb(n, count)
    return tails


def summarize(groups):
    """Summarize equally weighted component means and retain planned support.

    A scheduled meeting without an estimate is represented by None. An empty
    component adds one missing unit, since dropping it would change the sign
    threshold. In either case the incomplete panel has no reported estimate.
    The binomial tails and coverage assume independent group signs.
    """
    n = len(groups)
    missing = sum(
        sum(value is None for value in meetings) if meetings else 1
        for meetings in groups
    )
    if any(not isfinite(value) for meetings in groups for value in meetings if value is not None):
        raise ValueError("Meeting contrasts must be finite or None.")

    result = dict.fromkeys(
        ("median", "positive", "p", "k", "lower", "coverage", "loo_min", "loo_max")
    )
    result.update(n=n, means=[], missing=missing, passed=False)
    if n == 0 or missing:
        return result

    means = sorted(mean(meetings) for meetings in groups)
    positive = sum(value > SIGN_TOLERANCE for value in means)
    tails = _sign_tails(n)
    outcomes = 1 << n
    cutoff = next((count for count, tail in enumerate(tails) if 20 * tail <= outcomes), None)
    omissions = [median(means[:i] + means[i + 1:]) for i in range(n)] if n > 1 else []
    result.update(
        median=median(means), means=means, positive=positive, p=tails[positive] / outcomes,
        loo_min=min(omissions, default=None), loo_max=max(omissions, default=None),
    )
    if cutoff is not None:
        result.update(
            k=cutoff,
            lower=means[-cutoff],
            coverage=(outcomes - tails[cutoff]) / outcomes,
            passed=positive >= cutoff and min(omissions) > SIGN_TOLERANCE,
        )
    return result
