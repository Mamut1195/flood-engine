"""Closed quantity-kind vocabulary and its canonical SI destinations.

A quantity kind names a dimension for the engine boundary. The mapping to
canonical SI units is the single source of truth shared by ingress
normalization and schema serialization, so a destination unit can never
drift between the two paths.
"""

from __future__ import annotations

from enum import StrEnum

#: Canonical internal SI destination per quantity kind.  These match the SI
#: system declared by `.mampro/00-project.md` (Units) and
#: `mamut-flood-docs/FLOOD_ENGINE.md` section 4.
_QUANTITY_KIND_SI_UNITS: dict[str, str] = {
    "length": "meter",
    "area": "meter ** 2",
    "duration": "second",
    "mass": "kilogram",
    "pressure": "pascal",
    "discharge": "meter ** 3 / second",
    "speed": "meter / second",
    "acceleration": "meter / second ** 2",
    "rainfall_intensity": "meter / second",
}


class QuantityKind(StrEnum):
    """Closed set of dimensional quantity kinds owned by the units boundary."""

    LENGTH = "length"
    AREA = "area"
    DURATION = "duration"
    MASS = "mass"
    PRESSURE = "pressure"
    DISCHARGE = "discharge"
    SPEED = "speed"
    ACCELERATION = "acceleration"
    RAINFALL_INTENSITY = "rainfall_intensity"


def si_unit_of(kind: QuantityKind) -> str:
    """Return the canonical SI destination unit for a quantity kind."""
    try:
        return _QUANTITY_KIND_SI_UNITS[kind.value]
    except KeyError as error:
        raise ValueError(f"unknown quantity kind: {kind.value}") from error


__all__ = ["QuantityKind", "si_unit_of"]
