"""Scoring and paired uncertainty on held-out recording-by-position rows."""

from numbers import Integral, Real

import numpy as np


def _finite_array(values, *, name: str, ndim: int) -> np.ndarray:
    # Preserve scalar types long enough to catch booleans in mixed lists.
    items = np.asarray(values, dtype=object)
    if items.ndim != ndim or items.size == 0:
        raise ValueError(f"{name} must be a nonempty {ndim}D array")
    if any(
        isinstance(item, (bool, np.bool_)) or not isinstance(item, Real)
        for item in items.flat
    ):
        raise ValueError(f"{name} must contain real numbers without booleans")
    try:
        numbers = items.astype(np.float64)
    except OverflowError as exc:
        raise ValueError(f"{name} must contain finite float64 values") from exc
    if not np.isfinite(numbers).all():
        raise ValueError(f"{name} must contain finite float64 values")
    return numbers


def _require_integer(value, *, name: str, minimum: int) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return int(value)


def score(observed, predicted, *, bins: int = 10) -> dict:
    """Score parallel rows ordered by recording and then position bin.

    Losses are mean squared errors for individual recordings. Keep them
    internal for paired comparisons. Report predictions in their original units.
    """
    bins = _require_integer(bins, name="bins", minimum=1)
    observed = _finite_array(observed, name="observed", ndim=1)
    predicted = _finite_array(predicted, name="predicted", ndim=1)
    if observed.size != predicted.size or observed.size % bins:
        raise ValueError("parallel predictions and observations need complete recordings")
    if np.any((observed < 0) | (observed > 10_000)):
        raise ValueError("observations must be within [0, 10000]")

    predicted = predicted.reshape(-1, bins)
    error = predicted - observed.reshape(-1, bins)
    with np.errstate(over="ignore", invalid="ignore"):
        losses = np.mean(np.square(error), axis=1)
        rmse = np.sqrt(np.mean(losses))
        mae = np.mean(np.abs(error))
        by_bin = np.mean(predicted, axis=0)
    if not np.isfinite([rmse, mae]).all() or not np.isfinite(by_bin).all():
        raise ValueError("score metrics must be finite")

    return {
        "rmse": float(rmse),
        "mae": float(mae),
        "outside": int(np.count_nonzero((predicted < 0) | (predicted > 10_000))),
        "by_bin": by_bin.tolist(),
        "losses": losses.tolist(),
    }


def paired(left, right, *, seed: int = 301229, draws: int = 10_000) -> dict:
    """Compare RMSE on shared recordings, conditional on the supplied runs.

    Each side supplies one complete loss row per successful run, in the same
    recording order. The bootstrap and each omission share recording indices
    across both methods. Runs keep their original weights in all comparisons.
    """
    seed = _require_integer(seed, name="seed", minimum=0)
    draws = _require_integer(draws, name="draws", minimum=1)
    left = _finite_array(left, name="left losses", ndim=2)
    right = _finite_array(right, name="right losses", ndim=2)
    recordings = left.shape[1]
    if recordings < 2 or right.shape[1] != recordings:
        raise ValueError("both loss arrays must cover the same two or more recordings")
    if np.any(left < 0) or np.any(right < 0):
        raise ValueError("losses must be nonnegative")

    rng = np.random.Generator(np.random.PCG64(seed))
    indices = rng.integers(0, recordings, size=(draws, recordings))
    # Pool runs once per recording. This makes run weighting identical for
    # the point estimate, bootstrap draws and leave-one-recording-out checks.
    with np.errstate(over="ignore", invalid="ignore"):
        left_loss = np.mean(left, axis=0)
        right_loss = np.mean(right, axis=0)
        left_rmse = np.sqrt(np.mean(left_loss))
        right_rmse = np.sqrt(np.mean(right_loss))
        resampled = np.sqrt(np.mean(left_loss[indices], axis=1))
        resampled -= np.sqrt(np.mean(right_loss[indices], axis=1))
        omitted = [
            np.sqrt(np.mean(np.delete(left_loss, index)))
            - np.sqrt(np.mean(np.delete(right_loss, index)))
            for index in range(recordings)
        ]
    if not np.isfinite(resampled).all() or not np.isfinite(
        [left_rmse, right_rmse, *omitted]
    ).all():
        raise ValueError("paired metrics must be finite")

    return {
        "left_rmse": float(left_rmse),
        "right_rmse": float(right_rmse),
        "difference": float(left_rmse - right_rmse),
        "interval_95": np.quantile(resampled, [0.025, 0.975], method="linear").tolist(),
        "omission_range": [float(min(omitted)), float(max(omitted))],
        "recordings": recordings,
        "draws": draws,
        "seed": seed,
    }


def summary(values) -> dict:
    """Return the median and quartiles using linear interpolation."""
    values = _finite_array(values, name="values", ndim=1)
    with np.errstate(over="ignore", invalid="ignore"):
        q1, median, q3 = np.quantile(values, [0.25, 0.5, 0.75], method="linear")
    if not np.isfinite([q1, median, q3]).all():
        raise ValueError("summary metrics must be finite")
    return {"median": float(median), "q1": float(q1), "q3": float(q3)}
