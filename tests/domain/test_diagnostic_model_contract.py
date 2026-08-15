"""V-04 contract tests for immutable diagnostics and closed severities."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from flood_engine.diagnostics import (
    SEVERITY_ORDER,
    Diagnostic,
    FoundationDiagnosticCode,
    Severity,
)


def _diagnostic(
    *,
    severity: Severity = Severity.WARNING,
    code: FoundationDiagnosticCode = FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT,
) -> Diagnostic:
    return Diagnostic(
        code=code,
        severity=severity,
        message="synthetic foundation diagnostic",
        remediation="supply a valid in-memory input",
    )


def test_v04_severity_vocabulary_is_closed_and_exhaustive() -> None:
    """The foundation exposes exactly the four approved severities."""
    assert tuple(Severity) == (
        Severity.FATAL,
        Severity.ERROR,
        Severity.WARNING,
        Severity.INFO,
    )
    assert tuple(Severity) == SEVERITY_ORDER
    assert {severity.value for severity in Severity} == {
        "fatal",
        "error",
        "warning",
        "info",
    }


def test_v04_diagnostic_rejects_mutation_after_validation() -> None:
    """A validated diagnostic cannot be changed at its public surface."""
    diagnostic = _diagnostic()

    with pytest.raises(ValidationError, match="frozen"):
        diagnostic.message = "mutated message"

    with pytest.raises(ValidationError, match="frozen"):
        del diagnostic.remediation


def test_v04_diagnostic_rejects_a_code_outside_the_foundation_catalog() -> None:
    """A code not represented by the foundation enum is rejected explicitly."""
    with pytest.raises(ValidationError):
        Diagnostic(
            code="FE-NOT-FOUNDATION",
            severity=Severity.ERROR,
            message="synthetic invalid diagnostic code",
            remediation="use a registered foundation code",
        )
