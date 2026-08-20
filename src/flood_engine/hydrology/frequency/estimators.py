"""Adopted frequency estimators (M2-T03 spec §3).

Gumbel and GEV are fitted by L-moments following Hosking (1990), including
the documented rational approximations and Newton scheme for the GEV shape.
The lognormal is fitted by moments of the natural-log transformed variate
following Chow, Maidment and Mays (1988). Estimators never repair a
degenerate sample: they raise with a precise message.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

from flood_engine.units import CanonicalQuantity, QuantityKind

from .distributions import GevDistribution, GumbelDistribution, LognormalDistribution
from .lmoments import sample_first_lmoments, sample_lmoments

#: Euler-Mascheroni constant (mathematical value, not an adopted coefficient).
_EULER_GAMMA = 0.577215664901532861
_LN2 = math.log(2.0)

# Hosking (1990) rational approximation constants for the GEV shape.
_A = (0.28377530, -1.21096399, -2.50728214, -1.13455566, -0.07138022)
_B = (2.06189696, 1.31912239, 0.25077104)
_C = (1.59921491, -0.48832213, 0.01573152)
_D = (-0.64363929, 0.08985247)
_GEVT_SMALL_SHAPE = 1e-5
_GEVT_NEWTON_TOLERANCE = 1e-6
_GEVT_MAX_ITERATIONS = 20


def _intensity(value_si: float) -> CanonicalQuantity:
    """Build the canonical intensity record for a fitted parameter."""
    return CanonicalQuantity(
        value_si=value_si, quantity=QuantityKind.RAINFALL_INTENSITY
    )


def fit_gumbel_lmoments(
    values: Sequence[CanonicalQuantity],
) -> GumbelDistribution:
    """Fit the Gumbel distribution by L-moments (Hosking 1990).

    ``beta = l2 / ln 2`` and ``mu = l1 - gamma*beta``; at least two
    observations with a positive L-scale are required.
    """
    l1, l2 = sample_first_lmoments(values)
    beta = l2 / _LN2
    mu = l1 - _EULER_GAMMA * beta
    return GumbelDistribution(location=_intensity(mu), scale=_intensity(beta))


def _gev_shape_from_tau3(tau3: float) -> float:
    """Return the GEV shape for a sample L-skewness (Hosking 1990)."""
    shape: float
    if tau3 <= 0.0:
        shape = (
            _A[0] + tau3 * (_A[1] + tau3 * (_A[2] + tau3 * (_A[3] + tau3 * _A[4])))
        ) / (1.0 + tau3 * (_B[0] + tau3 * (_B[1] + tau3 * _B[2])))
        if tau3 >= -0.8:
            return shape
        if tau3 <= -0.97:
            shape = 1.0 - math.log(1.0 + tau3) / _LN2

        target = (tau3 + 3.0) * 0.5
        for _ in range(_GEVT_MAX_ITERATIONS):
            x2 = 2.0**-shape
            x3 = 3.0**-shape
            xx2 = 1.0 - x2
            xx3 = 1.0 - x3
            ratio = xx3 / xx2
            derivative = (xx2 * x3 * math.log(3.0) - xx3 * x2 * _LN2) / (xx2 * xx2)
            previous = shape
            shape -= (ratio - target) / derivative
            if abs(shape - previous) <= _GEVT_NEWTON_TOLERANCE * shape:
                return shape
        raise ValueError("GEV shape iteration did not converge")

    z = 1.0 - tau3
    return (-1.0 + z * (_C[0] + z * (_C[1] + z * _C[2]))) / (
        1.0 + z * (_D[0] + z * _D[1])
    )


def fit_gev_lmoments(values: Sequence[CanonicalQuantity]) -> GevDistribution:
    """Fit the GEV distribution by L-moments (Hosking 1990).

    At least three observations are required; ``|tau3| < 1`` and a positive
    L-scale are enforced. A shape below the small-shape threshold collapses
    to the Gumbel limit exactly as the adopted source prescribes.
    """
    l1, l2, tau3 = sample_lmoments(values)
    if abs(tau3) >= 1.0:
        raise ValueError("sample L-skewness must lie inside (-1, 1)")

    shape = _gev_shape_from_tau3(tau3)
    if abs(shape) < _GEVT_SMALL_SHAPE:
        beta = l2 / _LN2
        xi = l1 - _EULER_GAMMA * beta
        return GevDistribution(
            location=_intensity(xi), scale=_intensity(beta), shape=0.0
        )

    gamma_value = math.exp(math.lgamma(1.0 + shape))
    beta = l2 * shape / (gamma_value * (1.0 - 2.0**-shape))
    xi = l1 - beta * (1.0 - gamma_value) / shape
    if beta <= 0:
        raise ValueError("fitted GEV scale must be positive")
    return GevDistribution(location=_intensity(xi), scale=_intensity(beta), shape=shape)


def fit_lognormal_moments(
    values: Sequence[CanonicalQuantity],
) -> LognormalDistribution:
    """Fit the lognormal by moments of the log-transformed variate (Chow 1988).

    Every observation must be strictly positive; the parameters describe
    ``ln X`` over the canonical SI magnitudes.
    """
    if len(values) < 2:
        raise ValueError("frequency samples require at least two observations")
    logs: list[float] = []
    for observation in values:
        if observation.quantity is not QuantityKind.RAINFALL_INTENSITY:
            raise ValueError("frequency samples must carry the rainfall_intensity kind")
        if observation.value_si <= 0:
            raise ValueError("lognormal samples must be strictly positive")
        logs.append(math.log(observation.value_si))

    count = len(logs)
    mu = sum(logs) / count
    variance = sum((entry - mu) ** 2 for entry in logs) / (count - 1)
    return LognormalDistribution(log_location=mu, log_scale=math.sqrt(variance))


__all__ = ["fit_gev_lmoments", "fit_gumbel_lmoments", "fit_lognormal_moments"]
