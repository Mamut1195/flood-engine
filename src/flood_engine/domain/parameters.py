"""Explicit engineering parameters with source-to-adoption traceability.

An ``EngineeringParameter`` is a value plus its origin and provenance graph.
The origin is always supplied by the caller and never inferred from the
value (ADR-0022). Structural rules generate fatal diagnostics instead of
silently accepting an untraceable parameter (M1-T02 spec §3).
"""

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
from flood_engine.diagnostics.collection import merge_collections
from flood_engine.provenance import (
    Origin,
    ProvenanceGraph,
    ProvenanceNodeKind,
)
from flood_engine.units import CanonicalQuantity, QuantityKind

#: Origins that must be produced by something upstream in the graph.
_PRODUCED_ORIGINS: frozenset[Origin] = frozenset(
    {Origin.DERIVED, Origin.INFERRED, Origin.CALIBRATED}
)


class EngineeringParameter(BaseModel):
    """An adopted engineering value with explicit provenance.

    The parameter keeps identity, quantity kind, canonical value, origin,
    optional producing method, optional adoption decision, and a provenance
    graph. Ranges and uncertainty belong to later tickets (M1-T04, M10).
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    parameter_id: str
    name: str
    kind: QuantityKind
    value: CanonicalQuantity
    origin: Origin
    method_id: str | None = None
    decision_id: str | None = None
    adopted_by: str | None = None
    adopted_at: datetime | None = None
    notes: str | None = None
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @model_validator(mode="before")
    @classmethod
    def _accept_id_alias(cls, data: Any) -> Any:
        """Accept ``id`` as an input spelling without generating an ID."""
        if isinstance(data, dict) and "parameter_id" not in data and "id" in data:
            normalized = dict(data)
            normalized["parameter_id"] = normalized.pop("id")
            return normalized
        return data

    @field_validator("parameter_id", "name")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject incomplete parameter identity or description."""
        if not value:
            raise ValueError("parameter identity text must not be empty")
        return value

    @field_validator("method_id", "decision_id", "adopted_by", "notes")
    @classmethod
    def _reject_empty_optional_text(cls, value: str | None) -> str | None:
        """Do not encode an absent reference as an empty string."""
        if value == "":
            raise ValueError("optional parameter text must be omitted or non-empty")
        return value

    @model_validator(mode="after")
    def _validate_value_and_provenance(self) -> EngineeringParameter:
        """Generate structural fatals for untraceable parameters."""
        generated: list[Diagnostic] = []

        if self.value.quantity is not self.kind:
            # A value/kind mismatch is a construction input error, not a
            # provenance condition: it is rejected instead of diagnosed.
            raise ValueError(
                "parameter value quantity kind must match the declared kind: "
                f"{self.value.quantity.value} != {self.kind.value}"
            )

        if not self.provenance.contains_node(self.parameter_id):
            generated.append(
                _parameter_fatal(
                    message=(
                        "engineering parameter is absent from its provenance graph"
                    ),
                    remediation="add the parameter node explicitly to the graph",
                    entity_id=self.parameter_id,
                )
            )
        elif (
            self.provenance.node_kind(self.parameter_id)
            is not ProvenanceNodeKind.ENGINEERING_PARAMETER
        ):
            generated.append(
                _parameter_fatal(
                    message=(
                        "engineering parameter provenance node has the wrong kind"
                    ),
                    remediation="mark the parameter node as engineering_parameter",
                    entity_id=self.parameter_id,
                )
            )

        if self.origin in _PRODUCED_ORIGINS:
            has_upstream = any(
                edge.downstream_id == self.parameter_id
                for edge in self.provenance.edges
            )
            if not has_upstream:
                generated.append(
                    _parameter_fatal(
                        message=(
                            "produced parameter has no upstream provenance edge: "
                            f"{self.parameter_id}"
                        ),
                        remediation=(
                            "connect the parameter to the node that produced it"
                        ),
                        entity_id=self.parameter_id,
                    )
                )

        if self.origin is Origin.USER_ADOPTED:
            if self.decision_id is None:
                generated.append(
                    _parameter_fatal(
                        message=(
                            "user-adopted parameter lacks an explicit decision: "
                            f"{self.parameter_id}"
                        ),
                        remediation="record the engineering decision that adopts it",
                        entity_id=self.parameter_id,
                    )
                )
            if self.adopted_by is None:
                generated.append(
                    _parameter_fatal(
                        message=(
                            "user-adopted parameter lacks an adopter: "
                            f"{self.parameter_id}"
                        ),
                        remediation="record who adopted the parameter",
                        entity_id=self.parameter_id,
                    )
                )

        object.__setattr__(
            self,
            "diagnostics",
            merge_collections(
                self.diagnostics,
                DiagnosticCollection(diagnostics=tuple(generated)),
            ),
        )
        return self

    @property
    def is_valid(self) -> bool:
        """Whether the parameter has no fatal structural diagnostic."""
        return not self.diagnostics.has_fatal

    @property
    def trace(self) -> tuple[str, ...]:
        """Return the upstream closure of this parameter, deterministically."""
        return self.provenance.upstream_of(self.parameter_id)


def _parameter_fatal(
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


__all__ = ["EngineeringParameter"]
