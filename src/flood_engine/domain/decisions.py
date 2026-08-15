"""Explicit human engineering decisions kept separate from parameters."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.provenance import ProvenanceGraph, ProvenanceNodeKind

from .origins import Origin


class EngineeringDecision(BaseModel):
    """An explicit human selection with no implicit parameter adoption.

    The selected value is descriptive decision data, not an
    ``EngineeringParameter`` and not a scientific default. A caller must
    supply the origin and the complete provenance graph explicitly.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    decision_id: str
    question: str
    alternatives: tuple[str, ...]
    selected: str
    reason: str
    warnings_acknowledged: tuple[str, ...] = ()
    author: str
    timestamp: datetime
    origin: Origin
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @model_validator(mode="before")
    @classmethod
    def _accept_id_alias(cls, data: Any) -> Any:
        """Accept ``id`` as an input spelling without generating an ID."""
        if isinstance(data, dict) and "decision_id" not in data and "id" in data:
            normalized = dict(data)
            normalized["decision_id"] = normalized.pop("id")
            return normalized
        return data

    @field_validator("decision_id", "question", "selected", "reason", "author")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject incomplete decision text."""
        if not value:
            raise ValueError("decision text must not be empty")
        return value

    @field_validator("alternatives", "warnings_acknowledged")
    @classmethod
    def _reject_empty_items(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Keep tuple metadata deeply immutable and semantically explicit."""
        if any(not item for item in value):
            raise ValueError("decision text collections must contain non-empty items")
        return value

    @model_validator(mode="after")
    def _validate_selection_and_provenance(self) -> EngineeringDecision:
        """Reject a selection that was not one of the supplied alternatives."""
        if not self.alternatives:
            raise ValueError("an engineering decision needs at least one alternative")
        if self.selected not in self.alternatives:
            raise ValueError("selected decision alternative was not supplied")
        generated = list(self.provenance.diagnostics.items)
        if not self.provenance.contains_node(self.decision_id):
            generated.append(
                _decision_provenance_diagnostic(
                    message="engineering decision is absent from its provenance graph",
                    remediation="add the decision node explicitly to the graph",
                    entity_id=self.decision_id,
                )
            )
        elif (
            self.provenance.node_kind(self.decision_id)
            is not ProvenanceNodeKind.ENGINEERING_DECISION
        ):
            generated.append(
                _decision_provenance_diagnostic(
                    message="engineering decision provenance node has the wrong kind",
                    remediation="mark the decision node as engineering_decision",
                    entity_id=self.decision_id,
                )
            )
        object.__setattr__(
            self,
            "diagnostics",
            _merge_diagnostics(
                self.diagnostics,
                DiagnosticCollection(diagnostics=tuple(generated)),
            ),
        )
        return self

    @property
    def is_valid(self) -> bool:
        """Whether the decision has no fatal provenance diagnostic."""
        return not self.diagnostics.has_fatal


def _decision_provenance_diagnostic(
    *, message: str, remediation: str, entity_id: str | None = None
) -> Diagnostic:
    """Create a foundation diagnostic without adding a scientific code."""
    return Diagnostic(
        code=FoundationDiagnosticCode.PROVENANCE_INCOMPLETE,
        severity=Severity.FATAL,
        message=message,
        remediation=remediation,
        entity_id=entity_id,
    )


def _merge_diagnostics(*collections: DiagnosticCollection) -> DiagnosticCollection:
    """Merge collections while retaining deterministic first-seen order."""
    items: list[Diagnostic] = []
    seen: set[tuple[str, str, str, str, str | None, str | None, str | None]] = set()
    for collection in collections:
        for diagnostic in collection.items:
            key = (
                diagnostic.code.value,
                diagnostic.severity.value,
                diagnostic.message,
                diagnostic.remediation,
                diagnostic.entity_id,
                diagnostic.field,
                diagnostic.source,
            )
            if key not in seen:
                seen.add(key)
                items.append(diagnostic)
    return DiagnosticCollection(diagnostics=tuple(items))


__all__ = ["EngineeringDecision"]
