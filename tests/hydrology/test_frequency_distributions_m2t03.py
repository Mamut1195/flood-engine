"""M2-T03 contract tests for the adopted frequency distributions.

Analytical anchors follow from the adopted parameterizations
(``.mampro/11-m2-t03-frequency-spec.md`` §2); property checks cover
cdf/ppf round-trips, monotonicity, GEV support boundaries, and guards.
"""

from __future__ import annotations

import math
from itertools import pairwise

import pytest

from flood_engine.hydrology.frequency import (
    GevDistribution,
    GumbelDistribution,
    LognormalDistribution,
)
from flood_engine.units import CanonicalQuantity, QuantityKind

TOL = 1e-9


def _q(value: float) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=value, quantity=QuantityKind.RAINFALL_INTENSITY)


def _gumbel(location: float = 0.0, scale: float = 1.0) -> GumbelDistribution:
    return GumbelDistribution(location=_q(location), scale=_q(scale))


def test_m2t03_gumbel_analytical_cdf_anchors() -> None:
    """cdf(mu) = e^-1 and cdf(mu+beta) = exp(-e^-1) by definition."""
    distribution = _gumbel()

    assert distribution.cdf(_q(0.0)) == pytest.approx(0.36787944117144233, abs=TOL)
    assert distribution.cdf(_q(1.0)) == pytest.approx(0.6922006275553464, abs=TOL)


def test_m2t03_gumbel_ppf_cdf_round_trip_and_monotonicity() -> None:
    """ppf inverts cdf on a grid and both are strictly monotone."""
    distribution = _gumbel(location=1.8060448522692774, scale=1.2022458674074696)

    probabilities = [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
    quantiles = [distribution.ppf(p) for p in probabilities]
    for p, quantile in zip(probabilities, quantiles, strict=True):
        assert distribution.cdf(quantile) == pytest.approx(p, abs=TOL)
    assert all(
        later.value_si > earlier.value_si for earlier, later in pairwise(quantiles)
    )

    magnitudes = [-2.0, 0.0, 1.5, 3.0, 6.0]
    cdf_values = [distribution.cdf(_q(x)) for x in magnitudes]
    for x, probability in zip(magnitudes, cdf_values, strict=True):
        assert distribution.ppf(probability).value_si == pytest.approx(x, abs=TOL)
    assert all(later > earlier for earlier, later in pairwise(cdf_values))


def test_m2t03_gumbel_return_level_matches_definition() -> None:
    """x_T = ppf(1 - 1/T) for annual maxima (Chow et al. 1988)."""
    distribution = _gumbel()
    expected = -math.log(-math.log(1.0 - 1.0 / 100.0))

    assert distribution.return_level(100.0).value_si == pytest.approx(expected, abs=TOL)


def test_m2t03_gev_analytical_anchor_and_support() -> None:
    """F(xi) = e^-1 for any shape; support boundaries saturate to 0/1."""
    distribution = GevDistribution(location=_q(0.0), scale=_q(1.0), shape=0.2)

    assert distribution.cdf(_q(0.0)) == pytest.approx(0.36787944117144233, abs=TOL)
    assert distribution.cdf(_q(5.0)) == 1.0
    assert distribution.cdf(_q(9.0)) == 1.0

    negative_shape = GevDistribution(location=_q(0.0), scale=_q(1.0), shape=-0.5)
    assert negative_shape.cdf(_q(-2.0)) == 0.0
    assert negative_shape.cdf(_q(-3.0)) == 0.0


def test_m2t03_gev_gumbel_limit_is_exact_at_zero_shape() -> None:
    """shape = 0 reproduces the Gumbel cdf/ppf pair."""
    gev = GevDistribution(location=_q(1.0), scale=_q(2.0), shape=0.0)
    gumbel = _gumbel(location=1.0, scale=2.0)

    for x in (-1.0, 0.0, 1.0, 2.5, 4.0):
        assert gev.cdf(_q(x)) == pytest.approx(gumbel.cdf(_q(x)), abs=TOL)
    for p in (0.1, 0.5, 0.9):
        assert gev.ppf(p).value_si == pytest.approx(gumbel.ppf(p).value_si, abs=TOL)


def test_m2t03_gev_ppf_cdf_round_trip() -> None:
    """The GEV quantile function inverts the cdf inside the support."""
    distribution = GevDistribution(
        location=_q(2.512503168704237),
        scale=_q(3.099425489356207),
        shape=-0.3873232080438902,
    )

    for p in (0.05, 0.2, 0.5, 0.8, 0.95):
        quantile = distribution.ppf(p)
        assert distribution.cdf(quantile) == pytest.approx(p, abs=TOL)


def test_m2t03_lognormal_analytical_cdf_anchors() -> None:
    """F(exp(mu)) = 0.5 and F(exp(mu+sigma)) = Phi(1) by definition."""
    distribution = LognormalDistribution(log_location=0.0, log_scale=1.0)

    assert distribution.cdf(_q(1.0)) == pytest.approx(0.5, abs=TOL)
    assert distribution.cdf(_q(math.e)) == pytest.approx(0.8413447460685428, abs=TOL)


def test_m2t03_lognormal_ppf_cdf_round_trip() -> None:
    """The lognormal quantile function inverts the cdf."""
    distribution = LognormalDistribution(
        log_location=1.0397207708399179, log_scale=0.8948491622597644
    )

    for p in (0.05, 0.25, 0.5, 0.75, 0.95):
        quantile = distribution.ppf(p)
        assert distribution.cdf(quantile) == pytest.approx(p, abs=TOL)


def test_m2t03_probability_and_return_period_guards() -> None:
    """Probabilities live in the open unit interval; T must exceed 1."""
    distribution = _gumbel()

    for bad_probability in (0.0, 1.0, -0.1, 1.5, math.nan, math.inf):
        with pytest.raises(ValueError, match="open"):
            distribution.ppf(bad_probability)

    for bad_period in (1.0, 0.5, -10.0, math.nan, math.inf):
        with pytest.raises(ValueError, match="greater than 1"):
            distribution.return_level(bad_period)


def test_m2t03_parameter_and_argument_guards() -> None:
    """Kind mismatches, non-positive scales, and bad domains are rejected."""
    with pytest.raises(ValueError, match="rainfall_intensity kind"):
        GumbelDistribution(
            location=CanonicalQuantity(value_si=0.0, quantity=QuantityKind.LENGTH),
            scale=_q(1.0),
        )
    with pytest.raises(ValueError, match="scale must be positive"):
        _gumbel(scale=0.0)
    with pytest.raises(ValueError, match="shape must be finite"):
        GevDistribution(location=_q(0.0), scale=_q(1.0), shape=math.inf)
    with pytest.raises(ValueError, match="log_scale must be positive"):
        LognormalDistribution(log_location=0.0, log_scale=0.0)

    distribution = _gumbel()
    with pytest.raises(ValueError, match="rainfall_intensity kind"):
        distribution.cdf(CanonicalQuantity(value_si=1.0, quantity=QuantityKind.AREA))

    lognormal = LognormalDistribution(log_location=0.0, log_scale=1.0)
    with pytest.raises(ValueError, match="strictly positive"):
        lognormal.cdf(_q(0.0))


def test_m2t03_distributions_are_immutable() -> None:
    """Fitted distributions cannot be mutated in place."""
    distribution = _gumbel()

    with pytest.raises(Exception, match="frozen"):
        distribution.scale = _q(2.0)
