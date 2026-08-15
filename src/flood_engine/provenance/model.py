"""Immutable in-memory values used to describe provenance relationships.

The models contain identifiers and references supplied by a caller. They do
not resolve identifiers, inspect a source, normalize a path, or fetch any
external data.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class _ImmutableModel(BaseModel):
    """Common Pydantic policy for provenance values."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class Origin(StrEnum):
    """Closed origin vocabulary supplied explicitly at the domain boundary."""

    OBSERVED = "observed"
    IMPORTED = "imported"
    DERIVED = "derived"
    INFERRED = "inferred"
    ASSUMED = "assumed"
    CALIBRATED = "calibrated"
    USER_ADOPTED = "user_adopted"


class ProvenanceNodeKind(StrEnum):
    """Kinds of entities that may appear in the in-memory provenance DAG."""

    SOURCE_REFERENCE = "source_reference"
    OBSERVATION = "observation"
    DERIVED_DATASET = "derived_dataset"
    ENGINEERING_PARAMETER = "engineering_parameter"
    ENGINEERING_DECISION = "engineering_decision"
    INPUT_DEFINITION = "input_definition"
    RESOLVED_INPUT_SNAPSHOT = "resolved_input_snapshot"
    METHOD_INVOCATION = "method_invocation"
    CALCULATION_RESULT = "calculation_result"


class SourceReference(_ImmutableModel):
    """A reference already selected by the caller.

    ``reference_id`` is intentionally not a path or URI resolver. A citation,
    clause, edition, and source-unit note are optional data supplied by the
    boundary; this foundation does not decide whether a reference is adopted.
    """

    reference_id: str
    citation: str | None = None
    clause: str | None = None
    edition: str | None = None
    original_units: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _accept_id_alias(cls, data: Any) -> Any:
        """Accept the generic ``id`` spelling without discovering identity."""
        if isinstance(data, dict) and "reference_id" not in data and "id" in data:
            normalized = dict(data)
            normalized["reference_id"] = normalized.pop("id")
            return normalized
        return data

    @field_validator("reference_id")
    @classmethod
    def _require_reference_id(cls, value: str) -> str:
        """Reject an absent identifier rather than creating one."""
        if not value:
            raise ValueError("reference_id must not be empty")
        return value

    @field_validator("citation", "clause", "edition", "original_units")
    @classmethod
    def _reject_empty_metadata(cls, value: str | None) -> str | None:
        """Keep omitted metadata distinct from an empty supplied value."""
        if value == "":
            raise ValueError("reference metadata must be omitted or non-empty")
        return value


class ProvenanceNode(_ImmutableModel):
    """One explicitly identified entity in a provenance graph."""

    node_id: str
    kind: ProvenanceNodeKind
    origin: Origin
    reference_ids: tuple[str, ...] = ()
    label: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _accept_node_aliases(cls, data: Any) -> Any:
        """Accept common entity spellings while retaining one canonical field."""
        if not isinstance(data, dict):
            return data

        normalized = dict(data)
        if "node_id" not in normalized:
            for alias in ("id", "entity_id"):
                if alias in normalized:
                    normalized["node_id"] = normalized.pop(alias)
                    break
        if "kind" not in normalized and "type" in normalized:
            normalized["kind"] = normalized.pop("type")
        return normalized

    @field_validator("node_id")
    @classmethod
    def _require_node_id(cls, value: str) -> str:
        """Reject an empty node identity."""
        if not value:
            raise ValueError("node_id must not be empty")
        return value

    @field_validator("reference_ids")
    @classmethod
    def _require_reference_ids(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Reject empty references and preserve caller order."""
        if any(not reference_id for reference_id in value):
            raise ValueError("reference_ids must contain only non-empty IDs")
        return value

    @field_validator("label")
    @classmethod
    def _reject_empty_label(cls, value: str | None) -> str | None:
        """Do not encode an absent label as an empty string."""
        if value == "":
            raise ValueError("label must be omitted or non-empty")
        return value


class ProvenanceEdge(_ImmutableModel):
    """A directed upstream-to-downstream provenance relationship."""

    upstream_id: str
    downstream_id: str

    @model_validator(mode="before")
    @classmethod
    def _accept_direction_aliases(cls, data: Any) -> Any:
        """Normalize common edge spellings without changing edge direction."""
        if not isinstance(data, dict):
            return data

        normalized = dict(data)
        if "upstream_id" not in normalized:
            for alias in ("source_id", "parent_id", "from_id"):
                if alias in normalized:
                    normalized["upstream_id"] = normalized.pop(alias)
                    break
        if "downstream_id" not in normalized:
            for alias in ("target_id", "child_id", "to_id"):
                if alias in normalized:
                    normalized["downstream_id"] = normalized.pop(alias)
                    break
        return normalized

    @field_validator("upstream_id", "downstream_id")
    @classmethod
    def _require_endpoint_id(cls, value: str) -> str:
        """Reject an edge endpoint that cannot be checked by the graph."""
        if not value:
            raise ValueError("provenance edge endpoint must not be empty")
        return value

    @property
    def source_id(self) -> str:
        """Compatibility name for the upstream endpoint."""
        return self.upstream_id

    @property
    def target_id(self) -> str:
        """Compatibility name for the downstream endpoint."""
        return self.downstream_id

    @property
    def parent_id(self) -> str:
        """Compatibility name for the upstream endpoint."""
        return self.upstream_id

    @property
    def child_id(self) -> str:
        """Compatibility name for the downstream endpoint."""
        return self.downstream_id


# These names describe the same immutable values; aliases avoid parallel
# models with subtly different provenance semantics.
ProvenanceReference = SourceReference
ProvenanceLink = ProvenanceEdge
ProvenanceNodeType = ProvenanceNodeKind


__all__ = [
    "Origin",
    "ProvenanceEdge",
    "ProvenanceLink",
    "ProvenanceNode",
    "ProvenanceNodeKind",
    "ProvenanceNodeType",
    "ProvenanceReference",
    "SourceReference",
]
