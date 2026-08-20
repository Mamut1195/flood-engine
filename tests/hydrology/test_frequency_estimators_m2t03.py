"""M2-T03 contract tests for the adopted frequency estimators.

Expected values were derived by an independent computation path (exact
fraction arithmetic for PWM plus the cited Hosking/Chow formulas), recorded
in ``docs/verification/M2-T03.md``. Absolute tolerance 1e-9 dominates IEEE
double rounding and is hydrologically irrelevant.
"""

from __future__ import annotations

import pytest

from flood_engine.hydrology.frequency import (
    fit_gev_lmoments,
    fit_gumbel_lmoments,
    fit_lognormal_moments,
    sample_first_lmoments,
    sample_lmoments,
)
from flood_engine.units import CanonicalQuantity, QuantityKind

TOL = 1e-9


def _sample(*magnitudes: float) -> tuple[CanonicalQuantity, ...]:
    return tuple(
        CanonicalQuantity(value_si=value, quantity=QuantityKind.RAINFALL_INTENSITY)
        for value in magnitudes
    )


def test_m2t03_sample_lmoments_match_exact_fixture() -> None:
    """Sample (1,2,3,4) has hand-derivable L-moments via unbiased PWM."""
    l1, l2, t3 = sample_lmoments(_sample(1.0, 2.0, 3.0, 4.0))

    assert l1 == pytest.approx(2.5, abs=TOL)
    assert l2 == pytest.approx(0.8333333333333334, abs=TOL)
    assert t3 == pytest.approx(0.0, abs=TOL)


def test_m2t03_gumbel_fit_matches_independent_expected_values() -> None:
    """Hosking (1990) Gumbel fit over fixture A."""
    distribution = fit_gumbel_lmoments(_sample(1.0, 2.0, 3.0, 4.0))

    assert distribution.location.value_si == pytest.approx(1.8060448522692774, abs=TOL)
    assert distribution.scale.value_si == pytest.approx(1.2022458674074696, abs=TOL)


def test_m2t03_gumbel_return_level_matches_expected_value() -> None:
    """The T=100 return level of the fixture A fit."""
    distribution = fit_gumbel_lmoments(_sample(1.0, 2.0, 3.0, 4.0))

    assert distribution.return_level(100.0).value_si == pytest.approx(
        7.336555249619086, abs=TOL
    )


def test_m2t03_gev_fit_zero_skewness_uses_rational_branch() -> None:
    """Fixture A (tau3 = 0) exercises the direct rational approximation."""
    distribution = fit_gev_lmoments(_sample(1.0, 2.0, 3.0, 4.0))

    assert distribution.location.value_si == pytest.approx(1.9818719092270116, abs=TOL)
    assert distribution.scale.value_si == pytest.approx(1.4713912862194412, abs=TOL)
    assert distribution.shape == pytest.approx(0.2837753, abs=TOL)


def test_m2t03_gev_fit_positive_skewness_uses_upper_tail_branch() -> None:
    """Fixture B (tau3 > 0) exercises the C/D rational branch."""
    distribution = fit_gev_lmoments(_sample(1.0, 2.0, 4.0, 8.0, 16.0))

    assert distribution.location.value_si == pytest.approx(2.512503168704237, abs=TOL)
    assert distribution.scale.value_si == pytest.approx(3.099425489356207, abs=TOL)
    assert distribution.shape == pytest.approx(-0.3873232080438902, abs=TOL)


def test_m2t03_gev_fit_negative_skewness_uses_newton_branch() -> None:
    """Fixture D (tau3 in (-0.97, -0.8)) exercises the Newton scheme."""
    distribution = fit_gev_lmoments(_sample(1.0, 90.0, 95.0, 100.0))

    assert distribution.location.value_si == pytest.approx(96.37250476064065, abs=TOL)
    assert distribution.scale.value_si == pytest.approx(10.310612088037525, abs=TOL)
    assert distribution.shape == pytest.approx(3.311044275934394, abs=TOL)


def test_m2t03_lognormal_fit_matches_closed_form_expected_values() -> None:
    """Fixture C logs are evenly spaced: mu = 1.5 ln 2, sigma = ln 2 sqrt(5/3)."""
    distribution = fit_lognormal_moments(_sample(1.0, 2.0, 4.0, 8.0))

    assert distribution.log_location == pytest.approx(1.0397207708399179, abs=TOL)
    assert distribution.log_scale == pytest.approx(0.8948491622597644, abs=TOL)


def test_m2t03_estimators_enforce_sample_guards() -> None:
    """Degenerate samples raise instead of producing unusable fits."""
    with pytest.raises(ValueError, match="at least two observations"):
        fit_gumbel_lmoments(_sample(1.0))
    with pytest.raises(ValueError, match="at least three observations"):
        fit_gev_lmoments(_sample(1.0, 2.0))
    with pytest.raises(ValueError, match="at least two observations"):
        fit_lognormal_moments(_sample(2.0))

    constant = _sample(2.0, 2.0, 2.0)
    with pytest.raises(ValueError, match="L-scale must be positive"):
        fit_gumbel_lmoments(constant)

    with pytest.raises(ValueError, match="strictly positive"):
        fit_lognormal_moments(_sample(1.0, 0.0, 4.0))

    wrong_kind = (
        CanonicalQuantity(value_si=1.0, quantity=QuantityKind.LENGTH),
        CanonicalQuantity(value_si=2.0, quantity=QuantityKind.LENGTH),
        CanonicalQuantity(value_si=3.0, quantity=QuantityKind.LENGTH),
    )
    with pytest.raises(ValueError, match="rainfall_intensity kind"):
        fit_gumbel_lmoments(wrong_kind)


def test_m2t03_first_lmoments_accept_two_observations() -> None:
    """The Gumbel path needs only l1 and l2, available from n = 2."""
    l1, l2 = sample_first_lmoments(_sample(1.0, 3.0))

    assert l1 == pytest.approx(2.0, abs=TOL)
    assert l2 == pytest.approx(1.0, abs=TOL)

    distribution = fit_gumbel_lmoments(_sample(1.0, 3.0))
    assert distribution.scale.value_si == pytest.approx(1.4426950408889634, abs=TOL)
