"""M1-T01 contract tests for canonical quantity serialization and display.

No scientific expected value appears here: every expectation is either an
exact metrological multiple (SI Brochure definitions) or a structural
contract property. Round-trip assertions use ``rel=1e-12`` because the
curated vocabulary conversions are exact multiples and the only discrepancy
source is float representation.
"""

from __future__ import annotations

import math

import pint
import pytest
from pydantic import ValidationError

from flood_engine.units import (
    CanonicalQuantity,
    QuantityDisplay,
    QuantityKind,
    canonical_to_quantity,
    quantity_to_canonical,
    si_unit_of,
    to_display,
    ureg,
)


def test_m1t01_kind_vocabulary_is_closed_and_complete() -> None:
    """Every closed kind owns a canonical SI destination."""
    assert tuple(kind.value for kind in QuantityKind) == (
        "length",
        "area",
        "duration",
        "mass",
        "pressure",
        "discharge",
        "speed",
        "acceleration",
        "rainfall_intensity",
    )
    for kind in QuantityKind:
        assert si_unit_of(kind)


#: (magnitude, unit, kind, expected SI magnitude)
CANONICAL_CASES: tuple[tuple[float, str, QuantityKind, float], ...] = (
    (85.0, "millimeter / hour", QuantityKind.RAINFALL_INTENSITY, 85 / 1000 / 3600),
    (3.5, "kilometer", QuantityKind.LENGTH, 3500.0),
    (250.0, "centimeter", QuantityKind.LENGTH, 2.5),
    (12.0, "hectare", QuantityKind.AREA, 120000.0),
    (90.0, "minute", QuantityKind.DURATION, 5400.0),
    (2.0, "day", QuantityKind.DURATION, 172800.0),
    (13.0, "meter ** 3 / second", QuantityKind.DISCHARGE, 13.0),
    (101325.0, "pascal", QuantityKind.PRESSURE, 101325.0),
    (72.0, "kilometer / hour", QuantityKind.SPEED, 20.0),
    (9.81, "meter / second ** 2", QuantityKind.ACCELERATION, 9.81),
    (2.5, "kilogram", QuantityKind.MASS, 2.5),
)


@pytest.mark.parametrize(("magnitude", "unit", "kind", "expected_si"), CANONICAL_CASES)
def test_m1t01_serialization_records_canonical_si(
    magnitude: float,
    unit: str,
    kind: QuantityKind,
    expected_si: float,
) -> None:
    """Egress serialization records the finite canonical SI magnitude."""
    record = quantity_to_canonical(ureg.Quantity(magnitude, unit), kind=kind)

    assert record.quantity is kind
    assert record.value_si == pytest.approx(expected_si, rel=1e-12)
    assert record.display is None


def test_m1t01_display_pair_uses_single_egress_conversion() -> None:
    """The optional display carries the converted value and Pint unit text."""
    record = quantity_to_canonical(
        ureg.Quantity(85.0, "millimeter / hour"),
        kind=QuantityKind.RAINFALL_INTENSITY,
        display_unit="millimeter / hour",
    )

    assert record.display is not None
    assert record.display.value == pytest.approx(85.0, rel=1e-12)
    assert record.display.unit == "millimeter / hour"
    assert record.value_si == pytest.approx(85 / 1000 / 3600, rel=1e-12)


@pytest.mark.parametrize(
    ("magnitude", "unit", "kind", "display_unit", "expected_display"),
    (
        (3.5, "kilometer", QuantityKind.LENGTH, "meter", 3500.0),
        (2.5, "meter", QuantityKind.LENGTH, "centimeter", 250.0),
        (12.0, "hectare", QuantityKind.AREA, "meter ** 2", 120000.0),
        (2.0, "day", QuantityKind.DURATION, "hour", 48.0),
        (
            13.0,
            "meter ** 3 / second",
            QuantityKind.DISCHARGE,
            "liter / second",
            13000.0,
        ),
    ),
)
def test_m1t01_to_display_converts_exact_multiples(
    magnitude: float,
    unit: str,
    kind: QuantityKind,
    display_unit: str,
    expected_display: float,
) -> None:
    """Display conversion of exact SI multiples is reversible."""
    record = quantity_to_canonical(ureg.Quantity(magnitude, unit), kind=kind)
    reconstructed = canonical_to_quantity(record)

    display = to_display(reconstructed, unit=display_unit)

    assert display.value == pytest.approx(expected_display, rel=1e-12)


@pytest.mark.parametrize(
    ("magnitude", "unit", "kind"),
    [(case[0], case[1], case[2]) for case in CANONICAL_CASES],
)
def test_m1t01_round_trip_preserves_the_canonical_quantity(
    magnitude: float,
    unit: str,
    kind: QuantityKind,
) -> None:
    """quantity -> record -> quantity returns the same canonical SI value."""
    original = ureg.Quantity(magnitude, unit)

    record = quantity_to_canonical(original, kind=kind)
    reconstructed = canonical_to_quantity(record)

    expected = original.to(si_unit_of(kind))
    assert reconstructed.m == pytest.approx(expected.m, rel=1e-12)
    assert reconstructed.units == expected.units


def test_m1t01_json_round_trip_is_stable() -> None:
    """The canonical record survives a JSON round-trip unchanged."""
    record = quantity_to_canonical(
        ureg.Quantity(85.0, "millimeter / hour"),
        kind=QuantityKind.RAINFALL_INTENSITY,
        display_unit="millimeter / hour",
    )

    restored = CanonicalQuantity.model_validate_json(record.model_dump_json())

    assert restored == record


def test_m1t01_nonfinite_values_are_rejected_everywhere() -> None:
    """NaN and infinity never become a canonical or display value."""
    with pytest.raises(ValidationError, match="finite"):
        CanonicalQuantity(value_si=math.nan, quantity=QuantityKind.LENGTH)
    with pytest.raises(ValidationError, match="finite"):
        QuantityDisplay(value=math.inf, unit="meter")
    with pytest.raises(ValueError, match="finite"):
        quantity_to_canonical(
            ureg.Quantity(math.nan, "meter"), kind=QuantityKind.LENGTH
        )


def test_m1t01_invalid_inputs_fail_loudly() -> None:
    """Bare floats, foreign registries, and empty units are rejected."""
    with pytest.raises(TypeError, match="Pint Quantity"):
        quantity_to_canonical(2.0, kind=QuantityKind.LENGTH)

    foreign = pint.UnitRegistry(None)
    foreign.define("meter = [length] = m")
    with pytest.raises(ValueError, match="foreign Pint registry"):
        quantity_to_canonical(foreign.Quantity(2, "meter"), kind=QuantityKind.LENGTH)

    with pytest.raises(ValidationError, match="must not be empty"):
        QuantityDisplay(value=1.0, unit="")


def test_m1t01_dimensional_mismatch_propagates() -> None:
    """Incompatible dimensions are never approximated or coerced."""
    with pytest.raises(pint.DimensionalityError):
        quantity_to_canonical(ureg.Quantity(5.0, "second"), kind=QuantityKind.LENGTH)

    with pytest.raises(pint.DimensionalityError):
        to_display(ureg.Quantity(5.0, "second"), unit="meter")


def test_m1t01_display_vocabulary_is_defined() -> None:
    """The curated display units parse in the application registry."""
    for unit in (
        "minute",
        "hour",
        "day",
        "millimeter",
        "centimeter",
        "kilometer",
        "hectare",
        "liter",
    ):
        quantity = ureg.Quantity(1.0, unit)
        assert quantity.m == 1.0
