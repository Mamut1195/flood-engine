"""Typed Pint quantities, the in-memory SI boundary, and canonical records."""

from typing import TYPE_CHECKING

from . import registry as _registry
from .canonical import (
    canonicalize_acceleration,
    canonicalize_area,
    canonicalize_discharge,
    canonicalize_duration,
    canonicalize_length,
    canonicalize_mass,
    canonicalize_pressure,
    canonicalize_quantity,
    canonicalize_rainfall_intensity,
    canonicalize_speed,
    require_finite_quantity,
    validate_boundary_quantity,
)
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
from .serialization import (
    CanonicalQuantity,
    QuantityDisplay,
    canonical_to_quantity,
    quantity_to_canonical,
    to_display,
)

if TYPE_CHECKING:
    from pint import Quantity, UnitRegistry

    APPLICATION_REGISTRY: UnitRegistry[float]
    Q_: type[Quantity[float]]
    ureg: UnitRegistry[float]


def __getattr__(name: str) -> object:
    """Expose registry aliases lazily from the units owner module."""
    if name in {"APPLICATION_REGISTRY", "Q_", "ureg"}:
        return getattr(_registry, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "APPLICATION_REGISTRY",
    "Q_",
    "Acceleration",
    "Area",
    "CanonicalQuantity",
    "Discharge",
    "Duration",
    "Length",
    "Mass",
    "Pressure",
    "QuantityDisplay",
    "QuantityFloat",
    "QuantityKind",
    "RainfallIntensity",
    "Speed",
    "canonical_to_quantity",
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
    "quantity_to_canonical",
    "require_finite_quantity",
    "si_unit_of",
    "to_display",
    "ureg",
    "validate_boundary_quantity",
]
