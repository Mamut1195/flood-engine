"""Sample L-moments through unbiased probability weighted moments.

Implements the unbiased PWM estimators of Landwehr, Matalas and Wallis
(1979) with the L-moment combinations of Hosking (1990):
``b_r = (1/n) * sum_i C(i-1, r)/C(n-1, r) * x_(i)`` over the ascending
sample, then ``l1 = b0``, ``l2 = 2*b1 - b0``, ``l3 = 6*b2 - 6*b1 + b0``,
and ``t3 = l3/l2``. No bias correction, plotting position, or censoring
rule is applied beyond the cited formulas.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from flood_engine.units import CanonicalQuantity, QuantityKind


def _require_intensity_sample(values: Sequence[CanonicalQuantity]) -> list[float]:
    """Validate the sample kind and finiteness; return ascending magnitudes."""
    if len(values) < 2:
        raise ValueError("frequency samples require at least two observations")
    magnitudes: list[float] = []
    for observation in values:
        if observation.quantity is not QuantityKind.RAINFALL_INTENSITY:
            raise ValueError("frequency samples must carry the rainfall_intensity kind")
        if not math.isfinite(observation.value_si):
            raise ValueError("frequency sample values must be finite")
        magnitudes.append(observation.value_si)
    return sorted(magnitudes)


def _probability_weighted_moments(
    ascending: list[float],
) -> tuple[float, float, float]:
    """Return the unbiased b0, b1, b2 probability weighted moments.

    ``b2`` requires at least three observations; with two observations it is
    reported as zero and must not be consumed.
    """
    n = len(ascending)
    b0 = sum(ascending) / n
    b1 = 0.0
    b2 = 0.0
    for index, value in enumerate(ascending, start=1):
        b1 += ((index - 1) / (n - 1)) * value
        if n >= 3:
            b2 += (((index - 1) * (index - 2)) / ((n - 1) * (n - 2))) * value
    return b0, b1 / n, b2 / n


def sample_first_lmoments(
    values: Sequence[CanonicalQuantity],
) -> tuple[float, float]:
    """Return ``(l1, l2)`` for a sample of at least two observations."""
    ascending = _require_intensity_sample(values)
    b0, b1, _ = _probability_weighted_moments(ascending)
    l2 = 2.0 * b1 - b0
    if l2 <= 0:
        raise ValueError("sample L-scale must be positive")
    return b0, l2


def sample_lmoments(values: Sequence[CanonicalQuantity]) -> tuple[float, float, float]:
    """Return ``(l1, l2, t3)`` for a sample of at least three observations.

    ``l2`` must be positive for the ratio to be meaningful; a degenerate
    sample raises instead of producing an unusable ratio.
    """
    ascending = _require_intensity_sample(values)
    if len(ascending) < 3:
        raise ValueError("sample L-moment ratios require at least three observations")

    b0, b1, b2 = _probability_weighted_moments(ascending)
    l1 = b0
    l2 = 2.0 * b1 - b0
    l3 = 6.0 * b2 - 6.0 * b1 + b0
    if l2 <= 0:
        raise ValueError("sample L-scale must be positive")
    return l1, l2, l3 / l2


__all__ = ["sample_first_lmoments", "sample_lmoments"]
