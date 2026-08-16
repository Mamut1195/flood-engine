"""Validate Pint quantities and normalize them to the project's SI boundary."""

from __future__ import annotations

import math
from decimal import Decimal
from fractions import Fraction
from typing import TYPE_CHECKING, cast

from .kinds import QuantityKind, si_unit_of
from .quantities import (
    Acceleration,
    Area,
    Discharge,
    Duration,
    Length,
    Mass,
    Pressure,
    QuantityFloat,
    RainfallIntensity,
    Speed,
)
from .registry import get_application_registry

if TYPE_CHECKING:
    from pint import Quantity, UnitRegistry

# Pint's documented scalar magnitude types without NumPy are complex, float,
# int, Decimal, and Fraction.  The project deliberately has no NumPy dependency
# (`.mampro/00-project.md` Stack); accepting only this immutable scalar set at
# ingress prevents a mutable/unsupported magnitude from bypassing a frozen
# Pydantic model.  Source: Pint stable ``advanced/typing`` and ``_typing``.
_SUPPORTED_SCALAR_MAGNITUDE_TYPES: tuple[type[object], ...] = (
    complex,
    float,
    int,
    Decimal,
    Fraction,
)


def validate_quantity_magnitude(value: Quantity[float]) -> None:
    """Reject mutable or unsupported Pint magnitudes at an ingress boundary.

    ``Quantity.m`` is Pint's documented alias for ``Quantity.magnitude``.  It
    is inspected here only to validate the incoming object; no magnitude is
    used for conversion or calculation, and the original Quantity is neither
    copied nor coerced.
    """
    magnitude = value.m
    if type(magnitude) in _SUPPORTED_SCALAR_MAGNITUDE_TYPES:
        return

    magnitude_type = type(magnitude)
    qualified_type = f"{magnitude_type.__module__}.{magnitude_type.__qualname__}"
    raise TypeError(
        "Pint Quantity magnitude must be an immutable supported scalar; "
        f"received unsupported type {qualified_type}. Mutable magnitudes are "
        "rejected at the boundary."
    )


def _application_quantity(
    value: object, registry: UnitRegistry[float]
) -> Quantity[float]:
    """Return ``value`` after enforcing the application registry boundary."""
    from pint import Quantity

    if not isinstance(value, Quantity):
        raise TypeError("expected a Pint Quantity with an explicit unit")

    if value._REGISTRY is not registry:
        raise ValueError("quantity belongs to a foreign Pint registry")

    return cast(Quantity[float], value)


def _require_finite(value: Quantity[float], registry: UnitRegistry[float]) -> None:
    """Reject non-finite or non-scalar magnitudes at the ingress boundary."""
    # This is an ingress-only guard.  The magnitude is never used to perform
    # conversion or calculation; the canonical value remains a Quantity.
    try:
        invalid = bool(value != value) or bool(
            abs(value) == registry.Quantity(math.inf, value.units)
        )
    except (TypeError, ValueError) as error:
        raise ValueError("quantity magnitude must be a finite scalar") from error

    if invalid:
        raise ValueError("quantity magnitude must be finite")


def _canonicalize(value: object, si_unit: str) -> QuantityFloat:
    """Validate and perform the single ingress conversion to an SI unit."""
    registry = get_application_registry()
    quantity = _application_quantity(value, registry)
    validate_quantity_magnitude(quantity)
    _require_finite(quantity, registry)

    # Pint performs dimensional validation here and raises DimensionalityError
    # for an incompatible input.  This is the sole conversion in this path.
    canonical = quantity.to(si_unit)
    _require_finite(canonical, registry)
    return canonical


def canonicalize_quantity(kind: QuantityKind, value: QuantityFloat) -> QuantityFloat:
    """Normalize any supported quantity kind to canonical SI at ingress.

    This is the kind-dispatched form of the per-kind functions. It performs
    the single boundary conversion and inherits the ownership, scalar
    magnitude, and finiteness validation. The SI destinations are owned by
    ``flood_engine.units.kinds`` so ingress and serialization never drift.
    """
    return _canonicalize(value, si_unit_of(kind))


def validate_boundary_quantity(value: object) -> QuantityFloat:
    """Validate ownership, scalar magnitude, and finiteness without converting."""
    registry = get_application_registry()
    quantity = _application_quantity(value, registry)
    validate_quantity_magnitude(quantity)
    _require_finite(quantity, registry)
    return quantity


def require_finite_quantity(value: QuantityFloat) -> None:
    """Reject non-finite or non-scalar magnitudes at any boundary."""
    _require_finite(value, get_application_registry())


def canonicalize_length(value: Length) -> Length:
    """Normalize a length quantity to metres at the engine ingress boundary."""
    return _canonicalize(value, si_unit_of(QuantityKind.LENGTH))


def canonicalize_area(value: Area) -> Area:
    """Normalize an area quantity to square metres at engine ingress."""
    return _canonicalize(value, si_unit_of(QuantityKind.AREA))


def canonicalize_duration(value: Duration) -> Duration:
    """Normalize a duration quantity to seconds at the engine ingress boundary."""
    return _canonicalize(value, si_unit_of(QuantityKind.DURATION))


def canonicalize_mass(value: Mass) -> Mass:
    """Normalize a mass quantity to kilograms at the engine ingress boundary."""
    return _canonicalize(value, si_unit_of(QuantityKind.MASS))


def canonicalize_pressure(value: Pressure) -> Pressure:
    """Normalize a pressure quantity to pascals at engine ingress."""
    return _canonicalize(value, si_unit_of(QuantityKind.PRESSURE))


def canonicalize_discharge(value: Discharge) -> Discharge:
    """Normalize a discharge quantity to cubic metres per second."""
    return _canonicalize(value, si_unit_of(QuantityKind.DISCHARGE))


def canonicalize_speed(value: Speed) -> Speed:
    """Normalize a speed quantity to metres per second at engine ingress."""
    return _canonicalize(value, si_unit_of(QuantityKind.SPEED))


def canonicalize_acceleration(value: Acceleration) -> Acceleration:
    """Normalize an acceleration quantity to metres per second squared."""
    return _canonicalize(value, si_unit_of(QuantityKind.ACCELERATION))


def canonicalize_rainfall_intensity(value: RainfallIntensity) -> RainfallIntensity:
    """Normalize rainfall intensity to metres per second at engine ingress."""
    return _canonicalize(value, si_unit_of(QuantityKind.RAINFALL_INTENSITY))


__all__ = [
    "canonicalize_acceleration",
    "canonicalize_area",
    "canonicalize_discharge",
    "canonicalize_duration",
    "canonicalize_length",
    "canonicalize_mass",
    "canonicalize_pressure",
    "canonicalize_quantity",
    "canonicalize_rainfall_intensity",
    "canonicalize_speed",
    "require_finite_quantity",
    "validate_boundary_quantity",
    "validate_quantity_magnitude",
]
