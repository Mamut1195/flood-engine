"""V-06 contract tests for the foundation method registry.

No test in this module asserts a scientific expected value.  It verifies the
structural registry invariants from design §8.1: frozen state, deterministic
duplicate detection, explicit-reference rule for the validated state, and
metadata/contract identity coherence.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from flood_engine.diagnostics import FoundationDiagnosticCode, Severity
from flood_engine.methods import (
    MethodContract,
    MethodInputSpec,
    MethodMetadata,
    MethodOutputSpec,
    MethodRegistry,
    MethodRegistryEntry,
    MethodStatus,
)
from flood_engine.provenance import SourceReference


def _reference() -> SourceReference:
    return SourceReference(
        reference_id="reference-contract",
        citation="synthetic in-memory contract reference",
    )


def _metadata(
    *,
    method_id: str = "method.placeholder",
    version: str = "1",
    status: MethodStatus = MethodStatus.CANDIDATE,
    references: tuple[SourceReference, ...] = (),
    validation_case_ids: tuple[str, ...] = (),
) -> MethodMetadata:
    return MethodMetadata(
        method_id=method_id,
        version=version,
        category="foundation",
        name="Placeholder foundation method",
        status=status,
        references=references,
        validation_case_ids=validation_case_ids,
    )


def _contract(
    *,
    method_id: str = "method.placeholder",
    version: str = "1",
) -> MethodContract:
    return MethodContract(
        method_id=method_id,
        version=version,
        inputs=(MethodInputSpec(input_id="flow_length", quantity="length"),),
        outputs=(MethodOutputSpec(output_id="result_value", quantity="duration"),),
    )


def _entry(
    *,
    method_id: str = "method.placeholder",
    version: str = "1",
    status: MethodStatus = MethodStatus.CANDIDATE,
    references: tuple[SourceReference, ...] = (),
    validation_case_ids: tuple[str, ...] = (),
) -> MethodRegistryEntry:
    return MethodRegistryEntry(
        metadata=_metadata(
            method_id=method_id,
            version=version,
            status=status,
            references=references,
            validation_case_ids=validation_case_ids,
        ),
        contract=_contract(method_id=method_id, version=version),
    )


def test_i06_empty_registry_is_valid() -> None:
    """An empty registry carries no structural fatal diagnostic."""
    registry = MethodRegistry()

    assert registry.is_valid
    assert not registry.has_fatal
    assert registry.method_ids == ()
    assert registry.diagnostics.items == ()
    assert registry.get_entry("method.placeholder", "1") is None


def test_i06_candidate_entry_is_valid_and_retrievable() -> None:
    """A candidate entry needs no reference because it claims no validation."""
    entry = _entry()
    registry = MethodRegistry(entries=(entry,))

    assert registry.is_valid
    assert registry.method_ids == ("method.placeholder",)
    assert registry.get_entry("method.placeholder", "1") is entry
    assert registry.get_entry("method.placeholder", "2") is None


def test_i06_distinct_versions_of_one_method_are_allowed() -> None:
    """Versioned identities may coexist without a duplicate diagnostic."""
    registry = MethodRegistry(entries=(_entry(version="1"), _entry(version="2")))

    assert registry.is_valid
    assert registry.method_ids == ("method.placeholder", "method.placeholder")


def test_i06_duplicate_identity_produces_fatal_diagnostic() -> None:
    """The second occurrence of an identity is reported, never merged."""
    registry = MethodRegistry(entries=(_entry(), _entry()))

    assert registry.has_fatal
    assert not registry.is_valid
    duplicates = tuple(
        diagnostic
        for diagnostic in registry.diagnostics.items
        if "duplicate method registry identity" in diagnostic.message
    )
    assert len(duplicates) == 1
    duplicate = duplicates[0]
    assert duplicate.code is FoundationDiagnosticCode.SCHEMA_INVALID
    assert duplicate.severity is Severity.FATAL
    assert duplicate.entity_id == "method.placeholder@1"


def test_i06_validated_without_reference_produces_fatal_diagnostic() -> None:
    """The validated state requires an explicit supplied reference."""
    registry = MethodRegistry(
        entries=(
            _entry(
                status=MethodStatus.VALIDATED,
                references=(),
                validation_case_ids=("case-001",),
            ),
        )
    )

    assert registry.has_fatal
    fatals = registry.diagnostics.fatal_diagnostics
    assert len(fatals) == 1
    assert "validated without an explicit reference" in fatals[0].message
    assert fatals[0].code is FoundationDiagnosticCode.SCHEMA_INVALID


def test_i06_validated_without_validation_cases_produces_fatal_diagnostic() -> None:
    """The validated state requires validation case identifiers."""
    registry = MethodRegistry(
        entries=(
            _entry(
                status=MethodStatus.VALIDATED,
                references=(_reference(),),
                validation_case_ids=(),
            ),
        )
    )

    assert registry.has_fatal
    fatals = registry.diagnostics.fatal_diagnostics
    assert len(fatals) == 1
    assert "validated without validation cases" in fatals[0].message


def test_i06_validated_with_reference_and_cases_is_valid() -> None:
    """A fully evidenced validated entry produces no structural diagnostic."""
    registry = MethodRegistry(
        entries=(
            _entry(
                status=MethodStatus.VALIDATED,
                references=(_reference(),),
                validation_case_ids=("case-001",),
            ),
        )
    )

    assert registry.is_valid
    assert registry.diagnostics.items == ()


def test_i06_entry_identity_mismatch_produces_fatal_diagnostic() -> None:
    """Metadata and contract identities must describe the same method."""
    entry = MethodRegistryEntry(
        metadata=_metadata(method_id="method.placeholder"),
        contract=_contract(method_id="method.other"),
    )
    registry = MethodRegistry(entries=(entry,))

    assert registry.has_fatal
    fatals = registry.diagnostics.fatal_diagnostics
    assert len(fatals) == 1
    assert "differs from its contract" in fatals[0].message
    assert fatals[0].entity_id == "method.placeholder@1"


def test_i06_registry_diagnostics_are_deterministic() -> None:
    """Identical registries produce identical diagnostics on every read."""
    broken = MethodRegistry(entries=(_entry(), _entry()))
    rebuilt = MethodRegistry(entries=(_entry(), _entry()))

    assert broken.diagnostics.items == rebuilt.diagnostics.items
    assert broken.diagnostics.items == broken.diagnostics.items


def test_i06_registry_state_is_deeply_immutable() -> None:
    """Frozen models and tuples block surface and nested mutation."""
    entry = _entry()
    registry = MethodRegistry(entries=(entry,))

    with pytest.raises(ValidationError, match="frozen"):
        registry.entries = ()
    with pytest.raises(TypeError):
        registry.entries[0] = entry
    with pytest.raises(ValidationError, match="frozen"):
        entry.metadata.status = MethodStatus.VALIDATED
    with pytest.raises(ValidationError, match="frozen"):
        entry.contract.method_id = "mutated-method"
    with pytest.raises(TypeError):
        entry.contract.inputs[0] = MethodInputSpec(input_id="x", quantity="length")


def test_i06_contract_requires_at_least_one_input_and_output() -> None:
    """A contract without declared inputs or outputs is rejected."""
    with pytest.raises(ValidationError, match="at least one input"):
        MethodContract(
            method_id="method.placeholder",
            version="1",
            inputs=(),
            outputs=(MethodOutputSpec(output_id="out", quantity="length"),),
        )
    with pytest.raises(ValidationError, match="at least one output"):
        MethodContract(
            method_id="method.placeholder",
            version="1",
            inputs=(MethodInputSpec(input_id="in", quantity="length"),),
            outputs=(),
        )


def test_i06_contract_requires_unique_input_and_output_identities() -> None:
    """Duplicate declared identities cannot hide a required input."""
    duplicated_input = (
        MethodInputSpec(input_id="slope", quantity="dimensionless"),
        MethodInputSpec(input_id="slope", quantity="dimensionless"),
    )
    with pytest.raises(ValidationError, match="unique"):
        MethodContract(
            method_id="method.placeholder",
            version="1",
            inputs=duplicated_input,
            outputs=(MethodOutputSpec(output_id="out", quantity="length"),),
        )

    duplicated_output = (
        MethodOutputSpec(output_id="out", quantity="length"),
        MethodOutputSpec(output_id="out", quantity="length"),
    )
    with pytest.raises(ValidationError, match="unique"):
        MethodContract(
            method_id="method.placeholder",
            version="1",
            inputs=(MethodInputSpec(input_id="in", quantity="length"),),
            outputs=duplicated_output,
        )


def test_i06_metadata_requires_unique_references_and_nonempty_text() -> None:
    """Reference identities are unique and descriptive text is required."""
    duplicate = (_reference(), _reference())
    with pytest.raises(ValidationError, match="unique"):
        _metadata(references=duplicate)

    with pytest.raises(ValidationError, match="must not be empty"):
        MethodMetadata(
            method_id="",
            version="1",
            category="foundation",
            name="Placeholder",
            status=MethodStatus.CANDIDATE,
        )


def test_i06_status_vocabulary_is_the_documented_state_machine() -> None:
    """The closed vocabulary matches the documented roadmap order."""
    assert tuple(status.value for status in MethodStatus) == (
        "candidate",
        "sourced",
        "specified",
        "implemented",
        "verified",
        "validated",
    )
