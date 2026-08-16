"""Shared base for immutable domain entities with provenance rules.

Entities follow the ``EngineeringParameter`` pattern: data-integrity
violations raise at construction, while provenance gaps produce fatal
diagnostics so an inconsistent entity remains inspectable.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from flood_engine.diagnostics import (
    Diagnostic,
    FoundationDiagnosticCode,
    Severity,
)


class EntityModel(BaseModel):
    """Pydantic v2 policy shared by provenance-carrying entities."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
    )


def entity_node_diagnostic(*, entity_id: str, label: str) -> Diagnostic:
    """Create the fatal diagnostic for an entity absent from its graph."""
    return Diagnostic(
        code=FoundationDiagnosticCode.PROVENANCE_INCOMPLETE,
        severity=Severity.FATAL,
        message=f"{label} is absent from its provenance graph",
        remediation=f"add the {label} node explicitly to the graph",
        entity_id=entity_id,
    )


__all__ = ["EntityModel", "entity_node_diagnostic"]
