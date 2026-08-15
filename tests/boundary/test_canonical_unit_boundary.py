"""V-03 validates the in-memory dimensional ingress boundary."""

from __future__ import annotations

import builtins
import math
import os
import socket
import subprocess

import pint
import pytest

from flood_engine.units import (
    canonicalize_acceleration,
    canonicalize_area,
    canonicalize_discharge,
    canonicalize_duration,
    canonicalize_length,
    canonicalize_mass,
    canonicalize_pressure,
    canonicalize_rainfall_intensity,
    canonicalize_speed,
    ureg,
)
from flood_engine.units.registry import get_application_registry, get_quantity_type

CANONICAL_CASES = (
    (
        "length",
        canonicalize_length,
        ureg.Quantity(2, "meter"),
        ureg.Quantity(2, "meter"),
        "meter",
        "second",
    ),
    (
        "area",
        canonicalize_area,
        ureg.Quantity(3, "meter ** 2"),
        ureg.Quantity(3, "meter ** 2"),
        "meter ** 2",
        "meter",
    ),
    (
        "duration",
        canonicalize_duration,
        ureg.Quantity(5, "second"),
        ureg.Quantity(5, "second"),
        "second",
        "meter",
    ),
    (
        "mass",
        canonicalize_mass,
        ureg.Quantity(7, "kilogram"),
        ureg.Quantity(7, "kilogram"),
        "kilogram",
        "meter",
    ),
    (
        "pressure",
        canonicalize_pressure,
        ureg.Quantity(11, "pascal"),
        ureg.Quantity(11, "pascal"),
        "pascal",
        "meter",
    ),
    (
        "discharge",
        canonicalize_discharge,
        ureg.Quantity(13, "meter ** 3 / second"),
        ureg.Quantity(13, "meter ** 3 / second"),
        "meter ** 3 / second",
        "meter",
    ),
    (
        "speed",
        canonicalize_speed,
        ureg.Quantity(17, "meter / second"),
        ureg.Quantity(17, "meter / second"),
        "meter / second",
        "second",
    ),
    (
        "acceleration",
        canonicalize_acceleration,
        ureg.Quantity(19, "meter / second ** 2"),
        ureg.Quantity(19, "meter / second ** 2"),
        "meter / second ** 2",
        "meter",
    ),
    (
        "rainfall-intensity",
        canonicalize_rainfall_intensity,
        ureg.Quantity(23, "meter / second"),
        ureg.Quantity(23, "meter / second"),
        "meter / second",
        "second",
    ),
)


def _case_id(case: tuple[object, ...]) -> str:
    return f"V-03-{case[0]}-canonical-SI"


@pytest.fixture
def foreign_registry() -> pint.UnitRegistry:
    """Create a second in-memory registry only for the rejection case."""
    registry = pint.UnitRegistry(None)
    registry.define("meter = [length] = m")
    registry.define("second = [time] = s")
    registry.define("kilogram = [mass] = kg")
    registry.define("pascal = kilogram / meter / second ** 2 = Pa")
    return registry


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=_case_id)
def test_each_dimensionality_returns_exact_canonical_si_quantity(
    case: tuple[object, ...],
) -> None:
    """Every I-03 semantic boundary returns its declared canonical SI unit."""
    _, canonicalizer, input_quantity, expected, _, _ = case

    result = canonicalizer(input_quantity)

    assert result._REGISTRY is get_application_registry()
    assert result.units == expected.units
    assert result == expected


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=_case_id)
def test_canonicalization_is_idempotent_without_double_conversion(
    case: tuple[object, ...],
) -> None:
    """Re-ingressing a canonical quantity preserves its exact contract value."""
    _, canonicalizer, input_quantity, expected, _, _ = case

    first = canonicalizer(input_quantity)
    second = canonicalizer(first)

    assert first == expected
    assert second == first
    assert second.units == expected.units


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=_case_id)
def test_ingress_performs_exactly_one_pint_conversion(
    case: tuple[object, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each ingress path invokes Pint conversion exactly once."""
    _, canonicalizer, input_quantity, expected, target_unit, _ = case
    quantity_type = get_quantity_type()
    original_to = quantity_type.to
    conversion_calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

    def count_conversion(quantity: object, *args: object, **kwargs: object) -> object:
        conversion_calls.append((args, kwargs))
        return original_to(quantity, *args, **kwargs)

    monkeypatch.setattr(quantity_type, "to", count_conversion)

    result = canonicalizer(input_quantity)

    assert len(conversion_calls) == 1
    assert conversion_calls[0] == ((target_unit,), {})
    assert result == expected
    assert len(conversion_calls) == 1


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=_case_id)
def test_bare_float_is_rejected_at_every_dimensional_boundary(
    case: tuple[object, ...],
) -> None:
    """A scalar without a Pint unit cannot cross a dimensional API."""
    _, canonicalizer, _, _, _, _ = case

    with pytest.raises(TypeError, match="Pint Quantity"):
        canonicalizer(2.0)


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=_case_id)
def test_foreign_registry_quantity_is_rejected(
    case: tuple[object, ...], foreign_registry: pint.UnitRegistry
) -> None:
    """A quantity from another registry is not silently repaired or rebound."""
    _, canonicalizer, _, _, target_unit, _ = case
    application_registry = get_application_registry()
    foreign_quantity = foreign_registry.Quantity(2, target_unit)

    with pytest.raises(ValueError, match="foreign Pint registry"):
        canonicalizer(foreign_quantity)

    assert get_application_registry() is application_registry


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=_case_id)
def test_incompatible_dimension_is_rejected(
    case: tuple[object, ...],
) -> None:
    """Pint reports an incompatible dimensionality instead of converting it."""
    _, canonicalizer, _, _, _, incompatible_unit = case

    with pytest.raises(pint.DimensionalityError):
        canonicalizer(ureg.Quantity(2, incompatible_unit))


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=_case_id)
@pytest.mark.parametrize(
    "nonfinite",
    (math.nan, math.inf, -math.inf),
    ids=("NaN", "positive-infinity", "negative-infinity"),
)
def test_nan_and_infinity_are_rejected(
    case: tuple[object, ...], nonfinite: float
) -> None:
    """Non-finite magnitudes never produce a canonical value."""
    _, canonicalizer, _, _, target_unit, _ = case

    with pytest.raises(ValueError, match="finite"):
        canonicalizer(ureg.Quantity(nonfinite, target_unit))


def _deny_io(*args: object, **kwargs: object) -> None:
    raise AssertionError("V-03 boundary execution attempted external I/O")


@pytest.mark.parametrize("case", CANONICAL_CASES, ids=_case_id)
def test_canonical_boundary_executes_in_memory_without_io(
    case: tuple[object, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Canonicalization needs no filesystem, process, socket, or environment I/O."""
    _, canonicalizer, input_quantity, expected, _, _ = case

    with monkeypatch.context() as guard:
        for module, attribute in (
            (builtins, "open"),
            (os, "getenv"),
            (os, "putenv"),
            (os, "unsetenv"),
            (os, "system"),
            (os, "popen"),
            (socket, "socket"),
            (socket, "create_connection"),
            (socket, "create_server"),
            (socket, "getaddrinfo"),
            (subprocess, "Popen"),
            (subprocess, "run"),
            (subprocess, "call"),
            (subprocess, "check_call"),
            (subprocess, "check_output"),
        ):
            guard.setattr(module, attribute, _deny_io)

        result = canonicalizer(input_quantity)

    assert result == expected
