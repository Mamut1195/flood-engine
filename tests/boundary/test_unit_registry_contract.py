"""V-03 validates ownership and publication of the Pint application registry."""

from __future__ import annotations

import ast
from pathlib import Path

import pint

from flood_engine.units import ureg
from flood_engine.units.registry import (
    get_application_registry,
    get_quantity_type,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "src"


def test_application_registry_is_singleton_and_published() -> None:
    """The units owner exposes one registry through Pint's application handle."""
    registry = get_application_registry()

    assert get_application_registry() is registry
    assert pint.get_application_registry().get() is registry
    assert ureg is registry
    assert get_quantity_type() is registry.Quantity


def test_only_units_owner_constructs_a_pint_registry() -> None:
    """Production contains one registry constructor, located in the owner."""
    constructor_locations: list[Path] = []

    for source_file in SOURCE_ROOT.rglob("*.py"):
        tree = ast.parse(source_file.read_text(encoding="utf-8"), str(source_file))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            function = node.func
            is_registry_constructor = (
                isinstance(function, ast.Name) and function.id == "UnitRegistry"
            ) or (
                isinstance(function, ast.Attribute) and function.attr == "UnitRegistry"
            )
            if is_registry_constructor:
                constructor_locations.append(source_file)

    assert len(constructor_locations) == 1
    assert constructor_locations[0].relative_to(SOURCE_ROOT).as_posix() == (
        "flood_engine/units/registry.py"
    )
