"""Registered foundation benchmark cases (structural, non-scientific).

These cases exist to exercise the harness pass/fail/tolerance reporting per
M1-T06 acceptance. They perform no hydrologic or hydraulic computation.
"""

from __future__ import annotations

from flood_engine.domain import ScenarioValueData
from flood_engine.units import CanonicalQuantity

from .loader import BenchmarkManifest
from .runner import BenchmarkCase

#: Structural offset applied by the offset case; chosen so a tolerance below
#: 0.5 demonstrates a fail and a tolerance above 0.5 demonstrates a pass.
_STRUCTURAL_OFFSET = 0.5


def identity_case(manifest: BenchmarkManifest) -> ScenarioValueData:
    """Return the manifest expected value unchanged (pass demonstration)."""
    return manifest.expected.value


def offset_case(manifest: BenchmarkManifest) -> ScenarioValueData:
    """Return the expected value plus a fixed structural offset."""
    value = manifest.expected.value
    if isinstance(value, CanonicalQuantity):
        return CanonicalQuantity(
            value_si=value.value_si + _STRUCTURAL_OFFSET,
            quantity=value.quantity,
        )
    if isinstance(value, (bool, str)):
        raise ValueError("the offset case requires a numeric expected value")
    return float(value) + _STRUCTURAL_OFFSET


#: Foundation case registry. Scientific cases are blocked until sourced.
FOUNDATION_CASES: dict[str, BenchmarkCase] = {
    "foundation.identity.v1": identity_case,
    "foundation.offset.v1": offset_case,
}


def get_case(case_id: str) -> BenchmarkCase | None:
    """Return the registered case for an identity, or ``None`` when absent."""
    return FOUNDATION_CASES.get(case_id)


__all__ = ["FOUNDATION_CASES", "get_case", "identity_case", "offset_case"]
