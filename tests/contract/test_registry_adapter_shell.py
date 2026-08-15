"""V-07 contract tests for the registry adapter shell.

Fixtures live under ``tests/fixtures/contract`` and contain only structural
data: identities, statuses, references, and schema errors. No fixture carries
a hydrologic or hydraulic parameter, coefficient, or expected result.
"""

from __future__ import annotations

from pathlib import Path

from flood_engine.adapters.registry.loader import load_registry_file
from flood_engine.diagnostics import FoundationDiagnosticCode

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "contract"


def test_v07_valid_registry_document_loads_cleanly() -> None:
    """A well-formed document becomes a valid in-memory registry."""
    result = load_registry_file(FIXTURES / "registry_valid.json")

    assert result.is_valid
    assert result.diagnostics.items == ()
    assert result.registry.method_ids == (
        "foundation.example_a",
        "foundation.example_b",
    )
    entry = result.registry.get_entry("foundation.example_b", "1")
    assert entry is not None
    assert entry.metadata.references[0].reference_id == "fixture-reference-b"


def test_v07_duplicate_identity_document_reports_fatal() -> None:
    """Duplicate identities are diagnosed, never merged or dropped."""
    result = load_registry_file(FIXTURES / "registry_duplicate.json")

    assert not result.is_valid
    assert result.registry.has_fatal
    messages = [diagnostic.message for diagnostic in result.diagnostics.items]
    assert any("duplicate method registry identity" in message for message in messages)


def test_v07_validated_without_reference_document_reports_fatal() -> None:
    """The validated state cannot enter the registry without a reference."""
    result = load_registry_file(FIXTURES / "registry_validated_without_reference.json")

    assert not result.is_valid
    messages = [diagnostic.message for diagnostic in result.diagnostics.items]
    assert any(
        "validated without an explicit reference" in message for message in messages
    )


def test_v07_malformed_document_reports_fatal_without_raising() -> None:
    """Invalid JSON becomes a diagnostic and an empty registry."""
    result = load_registry_file(FIXTURES / "registry_malformed.json")

    assert not result.is_valid
    assert result.registry.method_ids == ()
    diagnostic = result.diagnostics.fatal_diagnostics[0]
    assert diagnostic.code is FoundationDiagnosticCode.SCHEMA_INVALID
    assert "not valid JSON" in diagnostic.message


def test_v07_missing_document_reports_boundary_fatal() -> None:
    """An absent path is reported instead of guessed or created."""
    result = load_registry_file(FIXTURES / "registry_absent.json")

    assert not result.is_valid
    diagnostic = result.diagnostics.fatal_diagnostics[0]
    assert diagnostic.code is FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT
    assert "does not exist" in diagnostic.message


def test_v07_yaml_document_is_explicitly_unsupported() -> None:
    """YAML is rejected with remediation instead of approximated."""
    result = load_registry_file(FIXTURES / "registry_yaml.yml")

    assert not result.is_valid
    diagnostic = result.diagnostics.fatal_diagnostics[0]
    assert "YAML registry documents are not supported" in diagnostic.message
    assert "canonical JSON" in diagnostic.remediation


def test_v07_non_object_entry_is_reported_individually(tmp_path: Path) -> None:
    """A structurally wrong entry is diagnosed without hiding its position."""
    document = tmp_path / "registry_non_object.json"
    document.write_text(
        '{"entries": [42]}',
        encoding="utf-8",
        newline="\n",
    )

    result = load_registry_file(document)

    assert not result.is_valid
    diagnostic = result.diagnostics.fatal_diagnostics[0]
    assert "entries[0]" in (diagnostic.entity_id or "")
    assert "not an object" in diagnostic.message
