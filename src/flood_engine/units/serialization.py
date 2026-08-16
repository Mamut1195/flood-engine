"""Canonical serialization and display egress for dimensional quantities.

A ``CanonicalQuantity`` is the persistable record of a dimensional quantity:
the finite SI magnitude, the closed quantity kind, and an optional display
pair produced by a single egress conversion. The shape follows
``mamut-flood-docs/DATA_MODEL.md`` section 5. No hydrologic meaning is
attached to any field; units and kinds are owned by the units boundary.
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, field_validator

from .canonical import (
    canonicalize_quantity,
    require_finite_quantity,
    validate_boundary_quantity,
)
from .kinds import QuantityKind, si_unit_of
from .quantities import QuantityFloat
from .registry import get_application_registry


class QuantityDisplay(BaseModel):
    """One egress display pair: finite value in an explicit display unit."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    value: float
    unit: str

    @field_validator("value")
    @classmethod
    def _require_finite_value(cls, value: float) -> float:
        """Reject a non-finite display magnitude."""
        if not math.isfinite(value):
            raise ValueError("display value must be finite")
        return value

    @field_validator("unit")
    @classmethod
    def _require_unit(cls, value: str) -> str:
        """Reject an absent display unit."""
        if not value:
            raise ValueError("display unit must not be empty")
        return value


class CanonicalQuantity(BaseModel):
    """Persistable canonical record of a dimensional quantity.

    ``value_si`` holds the finite magnitude in the kind's canonical SI unit.
    ``display`` is optional egress metadata; when present it was produced by
    a single SI-to-display conversion at the boundary.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    value_si: float
    quantity: QuantityKind
    display: QuantityDisplay | None = None

    @field_validator("value_si")
    @classmethod
    def _require_finite_si(cls, value: float) -> float:
        """Reject a non-finite canonical SI magnitude."""
        if not math.isfinite(value):
            raise ValueError("value_si must be finite")
        return value


def to_display(value: QuantityFloat, *, unit: str) -> QuantityDisplay:
    """Perform the single egress conversion from SI to a display unit.

    The input must belong to the application registry and carry a finite
    supported scalar magnitude. Dimensional incompatibility propagates as
    ``pint.DimensionalityError`` and is never approximated.
    """
    validated = validate_boundary_quantity(value)
    converted = validated.to(unit)
    require_finite_quantity(converted)
    return QuantityDisplay(value=converted.m, unit=f"{converted.units}")


def quantity_to_canonical(
    value: QuantityFloat,
    *,
    kind: QuantityKind,
    display_unit: str | None = None,
) -> CanonicalQuantity:
    """Serialize a quantity at egress into its canonical persistable record.

    The quantity is normalized to canonical SI once (the ingress rules
    apply), its magnitude is recorded, and an optional display pair is added
    through the single egress conversion.
    """
    canonical = canonicalize_quantity(kind, value)
    display = None
    if display_unit is not None:
        display = to_display(canonical, unit=display_unit)
    return CanonicalQuantity(
        value_si=canonical.m,
        quantity=kind,
        display=display,
    )


def canonical_to_quantity(data: CanonicalQuantity) -> QuantityFloat:
    """Reconstruct the canonical SI quantity from a persisted record.

    No conversion happens here: the record is already canonical SI for its
    kind. The reconstructed magnitude is revalidated at ingress.
    """
    registry = get_application_registry()
    quantity = registry.Quantity(data.value_si, si_unit_of(data.quantity))
    return validate_boundary_quantity(quantity)


__all__ = [
    "CanonicalQuantity",
    "QuantityDisplay",
    "canonical_to_quantity",
    "quantity_to_canonical",
    "to_display",
]
