"""V-03 checks dimensional typing and forbidden magnitude extraction."""

from __future__ import annotations

import ast
import inspect
from pathlib import Path
from typing import get_type_hints

from flood_engine.units import canonical as canonical_module
from flood_engine.units import quantities

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "src"

BOUNDARY_ALIASES = {
    "canonicalize_length": "Length",
    "canonicalize_area": "Area",
    "canonicalize_duration": "Duration",
    "canonicalize_mass": "Mass",
    "canonicalize_pressure": "Pressure",
    "canonicalize_discharge": "Discharge",
    "canonicalize_speed": "Speed",
    "canonicalize_acceleration": "Acceleration",
    "canonicalize_rainfall_intensity": "RainfallIntensity",
}


def test_public_dimensional_signatures_use_semantic_quantity_aliases() -> None:
    """Public ingress signatures never expose a bare float quantity."""
    for function_name, alias_name in BOUNDARY_ALIASES.items():
        function = getattr(canonical_module, function_name)
        signature = inspect.signature(function)
        annotations = get_type_hints(function)
        expected_alias = getattr(quantities, alias_name)

        assert tuple(signature.parameters) == ("value",)
        assert annotations["value"] is expected_alias
        assert annotations["return"] is expected_alias
        assert annotations["value"] is not float
        assert annotations["return"] is not float


def test_production_never_extracts_pint_magnitude() -> None:
    """Production keeps dimensional quantities intact through the core."""
    magnitude_accesses: list[str] = []

    for source_file in SOURCE_ROOT.rglob("*.py"):
        tree = ast.parse(source_file.read_text(encoding="utf-8"), str(source_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr == "magnitude":
                relative_path = source_file.relative_to(SOURCE_ROOT).as_posix()
                magnitude_accesses.append(f"{relative_path}:{node.lineno}")

    assert magnitude_accesses == []
