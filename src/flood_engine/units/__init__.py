"""Typed Pint quantities and the in-memory SI ingress boundary."""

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
    canonicalize_rainfall_intensity,
    canonicalize_speed,
)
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
    "Discharge",
    "Duration",
    "Length",
    "Mass",
    "Pressure",
    "QuantityFloat",
    "RainfallIntensity",
    "Speed",
    "canonicalize_acceleration",
    "canonicalize_area",
    "canonicalize_discharge",
    "canonicalize_duration",
    "canonicalize_length",
    "canonicalize_mass",
    "canonicalize_pressure",
    "canonicalize_rainfall_intensity",
    "canonicalize_speed",
    "ureg",
]
