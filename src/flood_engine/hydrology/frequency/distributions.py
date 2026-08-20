"""Adopted frequency distributions: Gumbel, GEV, Lognormal (M2-T03 §2).

The parameterizations follow the sources adopted in
``.mampro/11-m2-t03-frequency-spec.md`` §1: the Gumbel form for maxima, the
Hosking GEV convention (identical in form to ``scipy.genextreme``), and the
lognormal over canonical SI magnitudes through the stdlib normal. Every
dimensional value crosses these models as a ``CanonicalQuantity``.
"""

from __future__ import annotations

import math
from statistics import NormalDist

from pydantic import BaseModel, ConfigDict, field_validator

from flood_engine.units import CanonicalQuantity, QuantityKind

_STANDARD_NORMAL = NormalDist()


def _require_intensity(value: CanonicalQuantity, *, label: str) -> float:
    """Return the canonical magnitude after enforcing the intensity kind."""
    if value.quantity is not QuantityKind.RAINFALL_INTENSITY:
        raise ValueError(f"{label} must carry the rainfall_intensity kind")
    return value.value_si


def _require_probability(p: float) -> float:
    """Reject a probability outside the open unit interval."""
    if not math.isfinite(p) or not 0.0 < p < 1.0:
        raise ValueError("probability must be finite and inside the open (0, 1)")
    return p


def _require_return_period(return_period: float) -> float:
    """Reject a return period that cannot define an annual exceedance."""
    if not math.isfinite(return_period) or return_period <= 1.0:
        raise ValueError("return period must be finite and greater than 1")
    return return_period


class _DistributionModel(BaseModel):
    """Pydantic policy shared by fitted frequency distributions."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    def ppf(self, p: float) -> CanonicalQuantity:
        """Return the distribution quantile; each subclass supplies its formula."""
        raise NotImplementedError

    def return_level(self, return_period: float) -> CanonicalQuantity:
        """Return the quantile of exceedance probability ``1/T`` (Chow 1988)."""
        _require_return_period(return_period)
        return self.ppf(1.0 - 1.0 / return_period)


class GumbelDistribution(_DistributionModel):
    """Gumbel distribution for maxima: ``F(x) = exp(-exp(-(x-mu)/beta))``."""

    location: CanonicalQuantity
    scale: CanonicalQuantity

    @field_validator("location", "scale")
    @classmethod
    def _require_intensity_kind(cls, value: CanonicalQuantity) -> CanonicalQuantity:
        """Require intensity-kind parameters for a rainfall frequency model."""
        if value.quantity is not QuantityKind.RAINFALL_INTENSITY:
            raise ValueError("Gumbel parameters must carry the rainfall_intensity kind")
        return value

    @field_validator("scale")
    @classmethod
    def _require_positive_scale(cls, value: CanonicalQuantity) -> CanonicalQuantity:
        """Reject a degenerate or negative scale."""
        if value.value_si <= 0:
            raise ValueError("Gumbel scale must be positive")
        return value

    def cdf(self, x: CanonicalQuantity) -> float:
        """Return ``exp(-exp(-(x-mu)/beta))`` for a finite ``x``."""
        magnitude = _require_intensity(x, label="Gumbel argument")
        z = (magnitude - self.location.value_si) / self.scale.value_si
        return math.exp(-math.exp(-z))

    def ppf(self, p: float) -> CanonicalQuantity:
        """Return ``mu - beta*ln(-ln p)`` for ``p`` in the open unit interval."""
        _require_probability(p)
        magnitude = self.location.value_si - self.scale.value_si * math.log(
            -math.log(p)
        )
        return CanonicalQuantity(
            value_si=magnitude, quantity=QuantityKind.RAINFALL_INTENSITY
        )


class GevDistribution(_DistributionModel):
    """GEV in the Hosking convention with the Gumbel limit at ``shape = 0``."""

    location: CanonicalQuantity
    scale: CanonicalQuantity
    shape: float

    @field_validator("location", "scale")
    @classmethod
    def _require_intensity_kind(cls, value: CanonicalQuantity) -> CanonicalQuantity:
        """Require intensity-kind parameters for a rainfall frequency model."""
        if value.quantity is not QuantityKind.RAINFALL_INTENSITY:
            raise ValueError("GEV parameters must carry the rainfall_intensity kind")
        return value

    @field_validator("scale")
    @classmethod
    def _require_positive_scale(cls, value: CanonicalQuantity) -> CanonicalQuantity:
        """Reject a degenerate or negative scale."""
        if value.value_si <= 0:
            raise ValueError("GEV scale must be positive")
        return value

    @field_validator("shape")
    @classmethod
    def _require_finite_shape(cls, value: float) -> float:
        """Reject a non-finite shape parameter."""
        if not math.isfinite(value):
            raise ValueError("GEV shape must be finite")
        return value

    def cdf(self, x: CanonicalQuantity) -> float:
        """Return the GEV cumulative probability with support boundaries."""
        magnitude = _require_intensity(x, label="GEV argument")
        xi = self.location.value_si
        alpha = self.scale.value_si
        kappa = self.shape

        if kappa == 0.0:
            z = (magnitude - xi) / alpha
            return math.exp(-math.exp(-z))

        t = 1.0 - kappa * (magnitude - xi) / alpha
        if t <= 0.0:
            return 1.0 if kappa > 0 else 0.0
        return math.exp(-(t ** (1.0 / kappa)))

    def ppf(self, p: float) -> CanonicalQuantity:
        """Return ``xi + alpha*(1 - (-ln p)**kappa)/kappa`` (Gumbel limit if 0)."""
        _require_probability(p)
        xi = self.location.value_si
        alpha = self.scale.value_si
        kappa = self.shape

        if kappa == 0.0:
            magnitude = xi - alpha * math.log(-math.log(p))
        else:
            magnitude = xi + alpha * (1.0 - (-math.log(p)) ** kappa) / kappa
        return CanonicalQuantity(
            value_si=magnitude, quantity=QuantityKind.RAINFALL_INTENSITY
        )


class LognormalDistribution(_DistributionModel):
    """Lognormal over canonical magnitudes: ``ln X ~ Normal(mu, sigma)``."""

    log_location: float
    log_scale: float

    @field_validator("log_location", "log_scale")
    @classmethod
    def _require_finite_parameter(cls, value: float) -> float:
        """Reject non-finite log-space parameters."""
        if not math.isfinite(value):
            raise ValueError("lognormal parameters must be finite")
        return value

    @field_validator("log_scale")
    @classmethod
    def _require_positive_scale(cls, value: float) -> float:
        """Reject a degenerate or negative log-space scale."""
        if value <= 0:
            raise ValueError("lognormal log_scale must be positive")
        return value

    def cdf(self, x: CanonicalQuantity) -> float:
        """Return ``Phi((ln x - mu)/sigma)`` for a strictly positive ``x``."""
        magnitude = _require_intensity(x, label="lognormal argument")
        if magnitude <= 0:
            raise ValueError("lognormal arguments must be strictly positive")
        z = (math.log(magnitude) - self.log_location) / self.log_scale
        return _STANDARD_NORMAL.cdf(z)

    def ppf(self, p: float) -> CanonicalQuantity:
        """Return ``exp(mu + sigma*Phi_inv(p))`` for ``p`` in (0, 1)."""
        _require_probability(p)
        magnitude = math.exp(
            self.log_location + self.log_scale * _STANDARD_NORMAL.inv_cdf(p)
        )
        return CanonicalQuantity(
            value_si=magnitude, quantity=QuantityKind.RAINFALL_INTENSITY
        )


__all__ = [
    "GevDistribution",
    "GumbelDistribution",
    "LognormalDistribution",
]
