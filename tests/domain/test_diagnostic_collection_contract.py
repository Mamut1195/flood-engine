"""V-04 contract tests for ordered aggregation and the fatal gate."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FatalGate,
    FoundationDiagnosticCode,
    Severity,
)


def _diagnostic(
    code: FoundationDiagnosticCode,
    severity: Severity,
) -> Diagnostic:
    return Diagnostic(
        code=code,
        severity=severity,
        message="synthetic foundation diagnostic",
        remediation="supply a valid in-memory input",
    )


def test_v04_add_extend_and_aggregate_are_non_mutating_and_ordered() -> None:
    """Collection operations return values with repeatable insertion order."""
    first = _diagnostic(
        FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT, Severity.WARNING
    )
    second = _diagnostic(FoundationDiagnosticCode.SCHEMA_INVALID, Severity.ERROR)
    third = _diagnostic(FoundationDiagnosticCode.UNIT_NONFINITE, Severity.INFO)

    empty = DiagnosticCollection()
    added = empty.add(first)
    extended = added.extend((second, third))
    aggregated = added.aggregate(DiagnosticCollection(diagnostics=(second, third)))

    assert empty.items == ()
    assert added.items == (first,)
    assert extended.items == (first, second, third)
    assert aggregated.items == (first, second, third)
    assert extended.items == aggregated.items


def test_v04_collection_and_gate_are_deeply_immutable() -> None:
    """Frozen containers and their nested diagnostics reject mutation."""
    fatal = _diagnostic(FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT, Severity.FATAL)
    collection = DiagnosticCollection(diagnostics=[fatal])
    gate = collection.fatal_gate

    assert isinstance(collection.diagnostics, tuple)
    assert isinstance(gate.fatal_diagnostics, tuple)

    with pytest.raises(ValidationError, match="frozen"):
        collection.diagnostics = ()

    with pytest.raises(TypeError):
        collection.diagnostics[0] = fatal

    with pytest.raises(ValidationError, match="frozen"):
        collection.diagnostics[0].message = "mutated nested diagnostic"

    with pytest.raises(ValidationError, match="frozen"):
        gate.fatal_diagnostics = ()

    with pytest.raises(TypeError):
        gate.fatal_diagnostics[0] = fatal


def test_v04_fatal_gate_retains_all_fatals_and_blocks_valid_presentation() -> None:
    """Any fatal remains visible and makes presentation of a valid value false."""
    warning = _diagnostic(
        FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT, Severity.WARNING
    )
    first_fatal = _diagnostic(
        FoundationDiagnosticCode.UNIT_DIMENSION_MISMATCH, Severity.FATAL
    )
    info = _diagnostic(FoundationDiagnosticCode.SCHEMA_INVALID, Severity.INFO)
    second_fatal = _diagnostic(
        FoundationDiagnosticCode.PROVENANCE_INCOMPLETE, Severity.FATAL
    )
    collection = DiagnosticCollection().extend(
        (warning, first_fatal, info, second_fatal)
    )

    assert collection.items == (warning, first_fatal, info, second_fatal)
    assert collection.fatal_diagnostics == (first_fatal, second_fatal)
    assert collection.has_fatal is True
    assert collection.is_blocked is True
    assert collection.can_present_value is False

    gate = collection.fatal_gate
    assert gate.fatal_diagnostics == (first_fatal, second_fatal)
    assert gate.has_fatal is True
    assert gate.is_blocked is True
    assert gate.is_open is False


def test_v04_nonfatal_collection_keeps_gate_open() -> None:
    """Without a fatal, the gate does not block a valid presentation."""
    collection = DiagnosticCollection().extend(
        (
            _diagnostic(
                FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT, Severity.WARNING
            ),
            _diagnostic(FoundationDiagnosticCode.SCHEMA_INVALID, Severity.INFO),
        )
    )

    assert collection.fatal_diagnostics == ()
    assert collection.has_fatal is False
    assert collection.is_blocked is False
    assert collection.can_present_value is True
    assert collection.fatal_gate.is_open is True


def test_v04_fatal_gate_rejects_nonfatal_diagnostics() -> None:
    """A gate cannot be constructed with a diagnostic that is not fatal."""
    warning = _diagnostic(
        FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT, Severity.WARNING
    )

    with pytest.raises(ValidationError):
        FatalGate(fatal_diagnostics=(warning,))
