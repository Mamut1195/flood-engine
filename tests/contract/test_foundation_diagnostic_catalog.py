"""V-04 contract tests for the closed foundation diagnostic catalog."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from flood_engine.diagnostics import (
    FOUNDATION_CODES,
    FOUNDATION_DIAGNOSTIC_CATALOG,
    FOUNDATION_DIAGNOSTIC_CODES,
    DiagnosticCodeDefinition,
    FoundationDiagnosticCode,
    get_code_definition,
)

EXPECTED_FOUNDATION_CODES = (
    FoundationDiagnosticCode.UNIT_DIMENSION_MISMATCH,
    FoundationDiagnosticCode.UNIT_NONFINITE,
    FoundationDiagnosticCode.REGISTRY_FOREIGN,
    FoundationDiagnosticCode.SCHEMA_INVALID,
    FoundationDiagnosticCode.PROVENANCE_INCOMPLETE,
    FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT,
)


def test_v04_catalog_is_closed_unique_and_foundation_only() -> None:
    """The inspected catalog is exactly the approved foundation inventory."""
    assert isinstance(FOUNDATION_DIAGNOSTIC_CATALOG, tuple)
    catalog_codes = tuple(
        definition.code for definition in FOUNDATION_DIAGNOSTIC_CATALOG
    )

    assert catalog_codes == EXPECTED_FOUNDATION_CODES
    assert len(catalog_codes) == len(set(catalog_codes))
    assert all(isinstance(code, FoundationDiagnosticCode) for code in catalog_codes)
    assert frozenset(code.value for code in EXPECTED_FOUNDATION_CODES) == (
        FOUNDATION_DIAGNOSTIC_CODES
    )
    assert FOUNDATION_CODES == FOUNDATION_DIAGNOSTIC_CODES


def test_v04_catalog_entries_are_traceable_and_immutable() -> None:
    """Each foundation entry has project traceability and cannot be mutated."""
    assert all(
        definition.description and definition.decision_reference
        for definition in FOUNDATION_DIAGNOSTIC_CATALOG
    )
    assert all(
        get_code_definition(definition.code) is definition
        for definition in FOUNDATION_DIAGNOSTIC_CATALOG
    )

    with pytest.raises(ValidationError, match="frozen"):
        FOUNDATION_DIAGNOSTIC_CATALOG[0].description = "mutated catalog entry"

    with pytest.raises(TypeError):
        FOUNDATION_DIAGNOSTIC_CATALOG[0] = DiagnosticCodeDefinition(
            code=FoundationDiagnosticCode.SCHEMA_INVALID,
            family=FOUNDATION_DIAGNOSTIC_CATALOG[0].family,
            description="synthetic replacement",
            decision_reference="synthetic replacement reference",
        )


def test_v04_catalog_code_inventory_is_not_mutable() -> None:
    """The public code inventory cannot be extended in place."""
    with pytest.raises(AttributeError):
        FOUNDATION_DIAGNOSTIC_CODES.add("FE-NOT-FOUNDATION")
