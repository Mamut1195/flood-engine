"""M1-T03 closure tests: diagnostics serialize by schema.

Completes the M1-T03 acceptance over the existing diagnostic surface: JSON
round-trips and the exported JSON Schema structure. No new API is asserted.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCodeDefinition,
    DiagnosticCollection,
    DiagnosticFamily,
    FatalGate,
    FoundationDiagnosticCode,
    Severity,
)


def _diagnostic(
    *,
    severity: Severity = Severity.WARNING,
    code: FoundationDiagnosticCode = FoundationDiagnosticCode.SCHEMA_INVALID,
    entity_id: str | None = "entity-1",
) -> Diagnostic:
    return Diagnostic(
        code=code,
        severity=severity,
        message="synthetic foundation diagnostic",
        remediation="supply a valid in-memory input",
        entity_id=entity_id,
    )


@pytest.mark.parametrize(
    "model",
    [
        pytest.param(_diagnostic(), id="diagnostic"),
        pytest.param(
            DiagnosticCollection(
                diagnostics=(
                    _diagnostic(severity=Severity.FATAL),
                    _diagnostic(severity=Severity.INFO, entity_id=None),
                )
            ),
            id="collection",
        ),
        pytest.param(
            FatalGate(fatal_diagnostics=(_diagnostic(severity=Severity.FATAL),)),
            id="fatal-gate",
        ),
        pytest.param(
            DiagnosticCodeDefinition(
                code=FoundationDiagnosticCode.SCHEMA_INVALID,
                family=DiagnosticFamily.SCHEMA,
                description="Synthetic definition text.",
                decision_reference="design §2.5",
            ),
            id="code-definition",
        ),
    ],
)
def test_m1t03_diagnostic_models_round_trip_through_json(model: object) -> None:
    """Every diagnostic model survives its own JSON round-trip unchanged."""
    restored = type(model).model_validate_json(model.model_dump_json())

    assert restored == model


def test_m1t03_exported_schema_pins_required_fields_and_closed_vocabulary() -> None:
    """The Diagnostic JSON Schema fixes identity, text, and closed enums."""
    schema = Diagnostic.model_json_schema()
    definitions = schema["$defs"]

    assert schema["additionalProperties"] is False
    assert schema["required"] == ["code", "severity", "message", "remediation"]

    assert definitions["FoundationDiagnosticCode"]["enum"] == [
        code.value for code in FoundationDiagnosticCode
    ]
    assert definitions["Severity"]["enum"] == [severity.value for severity in Severity]


def test_m1t03_free_strings_are_not_the_error_mechanism() -> None:
    """A diagnostic cannot exist without a registered catalog code."""
    with pytest.raises(ValidationError):
        Diagnostic.model_validate(
            {
                "severity": "error",
                "message": "synthetic message without a code",
                "remediation": "supply a code",
            }
        )

    with pytest.raises(ValidationError):
        Diagnostic.model_validate(
            {
                "code": "FE-UNREGISTERED-999",
                "severity": "error",
                "message": "synthetic message with an unknown code",
                "remediation": "supply a registered code",
            }
        )
