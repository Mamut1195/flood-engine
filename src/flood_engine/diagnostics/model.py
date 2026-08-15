"""Immutable diagnostic values and the closed foundation severity set."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, field_validator

from .catalog import (
    DiagnosticCode,
    DiagnosticFamily,
    FoundationDiagnosticCode,
    get_code_definition,
)


class Severity(StrEnum):
    """Closed diagnostic severity vocabulary from the foundation design."""

    FATAL = "fatal"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


# Declaration order is the project-defined severity order; it is represented
# as a tuple rather than an implicit numeric rank. Design §6.1 defines the
# four allowed values and the fatal gate.
SEVERITY_ORDER: tuple[Severity, ...] = (
    Severity.FATAL,
    Severity.ERROR,
    Severity.WARNING,
    Severity.INFO,
)


class Diagnostic(BaseModel):
    """A structured, immutable, non-scientific domain diagnostic.

    ``source`` is optional because this foundation has no adopted scientific
    source. A future method may provide a source or clause explicitly; this
    model never invents one from a diagnostic code.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    code: FoundationDiagnosticCode
    severity: Severity
    message: str
    remediation: str
    entity_id: str | None = None
    field: str | None = None
    source: str | None = None

    @field_validator("message", "remediation")
    @classmethod
    def require_actionable_text(cls, value: str) -> str:
        """Require a technical message and an actionable remediation."""
        if not value:
            raise ValueError("diagnostic text must not be empty")
        return value

    @field_validator("entity_id", "field", "source")
    @classmethod
    def reject_empty_optional_text(cls, value: str | None) -> str | None:
        """Do not encode an absent reference as an empty string."""
        if value == "":
            raise ValueError("optional diagnostic text must be omitted or non-empty")
        return value

    @property
    def is_fatal(self) -> bool:
        """Whether this diagnostic blocks presentation of a valid value."""
        return self.severity is Severity.FATAL

    @property
    def family(self) -> DiagnosticFamily:
        """Return the foundation family recorded in the immutable catalog."""
        return get_code_definition(self.code).family

    @property
    def catalog_code(self) -> DiagnosticCode:
        """Return the public catalog-code type without changing the value."""
        return self.code


__all__ = ["SEVERITY_ORDER", "Diagnostic", "Severity"]
