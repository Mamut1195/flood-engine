"""Frequency analysis interfaces (M2-T03 spec §4).

A ``Distribution`` answers cdf/ppf questions over canonical dimensional
values; an ``Estimator`` builds one from a sample of canonical quantities.
Dimensional magnitudes never cross these interfaces as bare floats.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from flood_engine.units import CanonicalQuantity


@runtime_checkable
class Distribution(Protocol):
    """A fitted probability distribution over a canonical quantity."""

    def cdf(self, x: CanonicalQuantity) -> float:
        """Return the cumulative probability at ``x``."""
        ...

    def ppf(self, p: float) -> CanonicalQuantity:
        """Return the quantile for a probability ``p`` in the open unit interval."""
        ...


@runtime_checkable
class Estimator(Protocol):
    """A parameter estimator fed by canonical sample values."""

    def __call__(self, values: Sequence[CanonicalQuantity]) -> Distribution:
        """Fit a distribution from ``values`` without mutating the sample."""
        ...


__all__ = ["Distribution", "Estimator"]
