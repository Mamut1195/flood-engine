"""Stable diagnostic-code catalog for the foundation boundary.

The catalog deliberately contains no method, design-code, or scientific
diagnostic. Each entry names only a project decision already recorded in the
foundation contract and architecture design.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, field_validator


class DiagnosticFamily(StrEnum):
    """Foundation boundary that owns a diagnostic code."""

    UNITS = "units"
    REGISTRY = "registry"
    SCHEMA = "schema"
    PROVENANCE = "provenance"
    BOUNDARY = "boundary"


class FoundationDiagnosticCode(StrEnum):
    """Closed set of stable, non-scientific foundation diagnostic codes."""

    # Project decision: canonical Pint quantities and runtime dimensional
    # validation, `.mampro/00-project.md` Units and design sections 2.3-2.4.
    UNIT_DIMENSION_MISMATCH = "FE-UNIT-001"
    UNIT_NONFINITE = "FE-UNIT-002"

    # Project decision: one process-wide application registry, design §2.3.
    REGISTRY_FOREIGN = "FE-REGISTRY-001"

    # Project decision: frozen Pydantic models own canonical engine schemas,
    # design §2.5 and §8.1.
    SCHEMA_INVALID = "FE-SCHEMA-001"

    # Project decision: provenance is explicit and supplied in memory, design
    # §6.2.
    PROVENANCE_INCOMPLETE = "FE-PROVENANCE-001"

    # Project decision: validation and conversion happen at one explicit
    # boundary, design §2.1 and §2.4.
    BOUNDARY_INVALID_INPUT = "FE-BOUNDARY-001"


# ``DiagnosticCode`` is the short public name for the closed foundation
# catalog. It does not include method or design-code diagnostics.
DiagnosticCode = FoundationDiagnosticCode


class DiagnosticCodeDefinition(BaseModel):
    """Immutable meaning and project-decision trace for one code."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    code: FoundationDiagnosticCode
    family: DiagnosticFamily
    description: str
    decision_reference: str

    @field_validator("description", "decision_reference")
    @classmethod
    def require_non_empty_text(cls, value: str) -> str:
        """Reject an untraceable or undocumented catalog entry."""
        if not value:
            raise ValueError("catalog text must not be empty")
        return value


# The tuple prevents callers from adding or removing catalog entries. The
# definitions are frozen Pydantic models, so their nested state is immutable.
# The references below are project decisions, not scientific provisions.
FOUNDATION_DIAGNOSTIC_CATALOG: tuple[DiagnosticCodeDefinition, ...] = (
    DiagnosticCodeDefinition(
        code=FoundationDiagnosticCode.UNIT_DIMENSION_MISMATCH,
        family=DiagnosticFamily.UNITS,
        description="A quantity is incompatible with the required dimension.",
        decision_reference="; ".join(
            (
                ".mampro/00-project.md §Units",
                ".mampro/01-architecture-design.md §2.3-§2.4",
            )
        ),
    ),
    DiagnosticCodeDefinition(
        code=FoundationDiagnosticCode.UNIT_NONFINITE,
        family=DiagnosticFamily.UNITS,
        description="A quantity has a non-finite magnitude at ingress.",
        decision_reference=".mampro/01-architecture-design.md §2.4",
    ),
    DiagnosticCodeDefinition(
        code=FoundationDiagnosticCode.REGISTRY_FOREIGN,
        family=DiagnosticFamily.REGISTRY,
        description=(
            "A quantity belongs to a registry other than the application registry."
        ),
        decision_reference=".mampro/01-architecture-design.md §2.3",
    ),
    DiagnosticCodeDefinition(
        code=FoundationDiagnosticCode.SCHEMA_INVALID,
        family=DiagnosticFamily.SCHEMA,
        description="An object does not satisfy a canonical foundation schema.",
        decision_reference=".mampro/01-architecture-design.md §2.5; §8.1",
    ),
    DiagnosticCodeDefinition(
        code=FoundationDiagnosticCode.PROVENANCE_INCOMPLETE,
        family=DiagnosticFamily.PROVENANCE,
        description="Required provenance was not supplied explicitly.",
        decision_reference=".mampro/01-architecture-design.md §6.2",
    ),
    DiagnosticCodeDefinition(
        code=FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT,
        family=DiagnosticFamily.BOUNDARY,
        description="An input cannot cross the declared in-memory boundary.",
        decision_reference=".mampro/01-architecture-design.md §2.1; §2.4",
    ),
)


# A frozenset is used for membership checks so the public code inventory is
# immutable and cannot drift through an accidental in-place mutation.
FOUNDATION_DIAGNOSTIC_CODES: frozenset[str] = frozenset(
    definition.code.value for definition in FOUNDATION_DIAGNOSTIC_CATALOG
)
FOUNDATION_CODES = FOUNDATION_DIAGNOSTIC_CODES


def get_code_definition(
    code: FoundationDiagnosticCode,
) -> DiagnosticCodeDefinition:
    """Return the immutable catalog entry for a foundation code."""
    for definition in FOUNDATION_DIAGNOSTIC_CATALOG:
        if definition.code is code:
            return definition
    raise ValueError(f"unregistered foundation diagnostic code: {code.value}")


__all__ = [
    "FOUNDATION_CODES",
    "FOUNDATION_DIAGNOSTIC_CATALOG",
    "FOUNDATION_DIAGNOSTIC_CODES",
    "DiagnosticCode",
    "DiagnosticCodeDefinition",
    "DiagnosticFamily",
    "FoundationDiagnosticCode",
    "get_code_definition",
]
