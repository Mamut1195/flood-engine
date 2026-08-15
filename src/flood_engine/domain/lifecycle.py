"""Immutable in-memory lifecycle models for a future scientific method call.

This module defines contracts only. It does not execute a method, resolve a
source, manage a job, persist a snapshot, write a log, or select a default.
"""

from __future__ import annotations

from array import array
from collections import deque
from collections.abc import MutableMapping, MutableSequence, MutableSet
from datetime import datetime
from enum import StrEnum
from typing import Any, TypeVar

from pint import Quantity
from pydantic import (
    BaseModel,
    ConfigDict,
    StrictBool,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.provenance import (
    ProvenanceGraph,
    ProvenanceNodeKind,
    SourceReference,
)
from flood_engine.units.canonical import validate_quantity_magnitude
from flood_engine.units.quantities import QuantityFloat
from flood_engine.units.registry import get_application_registry

from .missingness import Missingness
from .origins import Origin

type InputValueData = QuantityFloat | StrictBool | StrictInt | StrictStr


class _ImmutableLifecycleModel(BaseModel):
    """Pydantic v2 policy shared by all lifecycle values."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        arbitrary_types_allowed=True,
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class InputValue(_ImmutableLifecycleModel):
    """One named input with explicit origin, missingness, and provenance."""

    key: str
    value: InputValueData | None = None
    origin: Origin
    missingness: Missingness | None = None
    provenance_node_id: str

    @model_validator(mode="before")
    @classmethod
    def _accept_key_aliases(cls, data: Any) -> Any:
        """Normalize field/name aliases without inferring a value or origin."""
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        if "key" not in normalized:
            for alias in ("name", "field", "input_id"):
                if alias in normalized:
                    normalized["key"] = normalized.pop(alias)
                    break
        if "provenance_node_id" not in normalized and "provenance_id" in normalized:
            normalized["provenance_node_id"] = normalized.pop("provenance_id")
        return normalized

    @field_validator("key", "provenance_node_id")
    @classmethod
    def _require_identifier(cls, value: str) -> str:
        """Reject identifiers that cannot be traced."""
        if not value:
            raise ValueError("input identifiers must not be empty")
        return value

    @model_validator(mode="after")
    def _validate_missingness(self) -> InputValue:
        """Keep present and missing values distinct rather than using null for all."""
        if self.missingness is None and self.value is None:
            raise ValueError(
                "an absent input value requires an explicit missingness state"
            )
        if self.missingness is not None and self.value is not None:
            raise ValueError("a missing input cannot also carry a value")
        if (
            isinstance(self.value, Quantity)
            and self.value._REGISTRY is not get_application_registry()
        ):
            raise ValueError("quantity belongs to a foreign Pint registry")
        if isinstance(self.value, Quantity):
            validate_quantity_magnitude(self.value)
        return self


class InputDefinition(_ImmutableLifecycleModel):
    """Input intent before resolution of inheritance or missing values."""

    definition_id: str
    values: tuple[InputValue, ...]
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @model_validator(mode="before")
    @classmethod
    def _accept_definition_aliases(cls, data: Any) -> Any:
        """Accept descriptive aliases while keeping one canonical model."""
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        if "definition_id" not in normalized:
            for alias in ("input_id", "id"):
                if alias in normalized:
                    normalized["definition_id"] = normalized.pop(alias)
                    break
        if "values" not in normalized and "inputs" in normalized:
            normalized["values"] = normalized.pop("inputs")
        return normalized

    @field_validator("definition_id")
    @classmethod
    def _require_definition_id(cls, value: str) -> str:
        """Reject an identity that cannot anchor the provenance graph."""
        if not value:
            raise ValueError("definition_id must not be empty")
        return value

    @model_validator(mode="after")
    def _attach_provenance_diagnostics(self) -> InputDefinition:
        """Make missing graph nodes visible without resolving them silently."""
        generated = list(self.provenance.diagnostics.items)
        if not self.provenance.contains_node(self.definition_id):
            generated.append(
                _fatal(
                    message="input definition is absent from its provenance graph",
                    remediation="add the input-definition node explicitly",
                    entity_id=self.definition_id,
                )
            )
        for input_value in self.values:
            if not self.provenance.contains_node(input_value.provenance_node_id):
                generated.append(
                    _fatal(
                        message=(
                            "input value is absent from its provenance graph: "
                            f"{input_value.provenance_node_id}"
                        ),
                        remediation="add the input provenance node explicitly",
                        entity_id=input_value.provenance_node_id,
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
    def can_resolve(self) -> bool:
        """Whether this definition is free of fatal structural diagnostics."""
        return not self.diagnostics.has_fatal

    @property
    def has_missing_values(self) -> bool:
        """Whether any explicitly declared input value remains missing."""
        return any(value.missingness is not None for value in self.values)

    @property
    def has_missing(self) -> bool:
        """Short alias for the explicit missingness state of the definition."""
        return self.has_missing_values

    @property
    def inputs(self) -> tuple[InputValue, ...]:
        """Expose lifecycle data under the documentation's input wording."""
        return self.values


class ResolvedInputSnapshot(_ImmutableLifecycleModel):
    """Immutable canonical-SI input snapshot ready for a pure method call."""

    snapshot_id: str
    source_definition_id: str
    values: tuple[InputValue, ...]
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @model_validator(mode="before")
    @classmethod
    def _accept_snapshot_aliases(cls, data: Any) -> Any:
        """Accept lifecycle aliases without copying or resolving input data."""
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        if "snapshot_id" not in normalized and "id" in normalized:
            normalized["snapshot_id"] = normalized.pop("id")
        if "source_definition_id" not in normalized:
            for alias in ("definition_id", "input_definition_id"):
                if alias in normalized:
                    normalized["source_definition_id"] = normalized.pop(alias)
                    break
        if "values" not in normalized and "inputs" in normalized:
            normalized["values"] = normalized.pop("inputs")
        return normalized

    @field_validator("snapshot_id", "source_definition_id")
    @classmethod
    def _require_snapshot_identifiers(cls, value: str) -> str:
        """Reject an untraceable snapshot identity."""
        if not value:
            raise ValueError("snapshot identifiers must not be empty")
        return value

    @model_validator(mode="after")
    def _attach_snapshot_diagnostics(self) -> ResolvedInputSnapshot:
        """Block unresolved or untraceable snapshots with structured diagnostics."""
        generated = list(self.provenance.diagnostics.items)
        if not self.provenance.contains_node(self.snapshot_id):
            generated.append(
                _fatal(
                    message=(
                        "resolved input snapshot is absent from its provenance graph"
                    ),
                    remediation="add the snapshot node explicitly",
                    entity_id=self.snapshot_id,
                )
            )
        elif (
            self.provenance.node_kind(self.snapshot_id)
            is not ProvenanceNodeKind.RESOLVED_INPUT_SNAPSHOT
        ):
            generated.append(
                _fatal(
                    message=(
                        "resolved input snapshot provenance node has the wrong kind"
                    ),
                    remediation="mark the snapshot node as resolved_input_snapshot",
                    entity_id=self.snapshot_id,
                )
            )
        if not self.provenance.contains_node(self.source_definition_id):
            generated.append(
                _fatal(
                    message=(
                        "source input definition is absent from the provenance graph"
                    ),
                    remediation="add the source-definition node explicitly",
                    entity_id=self.source_definition_id,
                )
            )
        elif (
            self.provenance.node_kind(self.source_definition_id)
            is not ProvenanceNodeKind.INPUT_DEFINITION
        ):
            generated.append(
                _fatal(
                    message="snapshot source node has the wrong provenance kind",
                    remediation="mark the source node as input_definition",
                    entity_id=self.source_definition_id,
                )
            )
        for input_value in self.values:
            if input_value.missingness is not None:
                generated.append(
                    _fatal(
                        code=FoundationDiagnosticCode.SCHEMA_INVALID,
                        message=(
                            "resolved input snapshot contains an unresolved missing "
                            f"value: {input_value.key}"
                        ),
                        remediation="resolve the input explicitly before invocation",
                        entity_id=self.snapshot_id,
                        field=input_value.key,
                    )
                )
            if not self.provenance.contains_node(input_value.provenance_node_id):
                generated.append(
                    _fatal(
                        message=(
                            "resolved input value is absent from its provenance graph: "
                            f"{input_value.provenance_node_id}"
                        ),
                        remediation="add the input provenance node explicitly",
                        entity_id=input_value.provenance_node_id,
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
    def is_ready(self) -> bool:
        """Whether the snapshot may cross the pure method boundary."""
        return not self.diagnostics.has_fatal

    @property
    def input_definition_id(self) -> str:
        """Alias for the immutable source-definition identity."""
        return self.source_definition_id

    @property
    def inputs(self) -> tuple[InputValue, ...]:
        """Expose snapshot values using the documented input wording."""
        return self.values


class Applicability(StrEnum):
    """Method applicability states defined by the project contract."""

    SUPPORTED = "supported"
    SUPPORTED_WITH_WARNINGS = "supported_with_warnings"
    OUTSIDE_RECOMMENDED_RANGE = "outside_recommended_range"
    INSUFFICIENT_INFORMATION = "insufficient_information"
    UNSUPPORTED = "unsupported"


class MethodInvocation(_ImmutableLifecycleModel):
    """Explicit call context for a future pure scientific method."""

    invocation_id: str
    method_id: str
    method_version: str
    input_snapshot: ResolvedInputSnapshot
    references: tuple[SourceReference, ...] = ()
    software_identity: str
    diagnostics: DiagnosticCollection = DiagnosticCollection()
    provenance: ProvenanceGraph
    timestamp: datetime | None = None

    @model_validator(mode="before")
    @classmethod
    def _accept_invocation_aliases(cls, data: Any) -> Any:
        """Normalize snapshot/id aliases without discovering caller metadata."""
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        if "invocation_id" not in normalized and "id" in normalized:
            normalized["invocation_id"] = normalized.pop("id")
        if "input_snapshot" not in normalized:
            for alias in ("inputs", "snapshot"):
                if alias in normalized:
                    normalized["input_snapshot"] = normalized.pop(alias)
                    break
        if "references" not in normalized and "reference_ids" in normalized:
            normalized["references"] = tuple(
                SourceReference(reference_id=reference_id)
                for reference_id in normalized.pop("reference_ids")
            )
        if "software_identity" not in normalized and "software_version" in normalized:
            normalized["software_identity"] = normalized.pop("software_version")
        return normalized

    @field_validator(
        "invocation_id", "method_id", "method_version", "software_identity"
    )
    @classmethod
    def _require_invocation_text(cls, value: str) -> str:
        """Require caller-supplied method and software identity."""
        if not value:
            raise ValueError("invocation identity text must not be empty")
        return value

    @model_validator(mode="after")
    def _attach_invocation_diagnostics(self) -> MethodInvocation:
        """Carry snapshot and graph failures into the invocation gate."""
        generated = list(self.input_snapshot.diagnostics.items)
        generated.extend(self.provenance.diagnostics.items)
        graph_reference_ids = set(self.provenance.reference_ids)
        for reference in self.references:
            if reference.reference_id not in graph_reference_ids:
                generated.append(
                    _fatal(
                        message=(
                            "method invocation references an unregistered source: "
                            f"{reference.reference_id}"
                        ),
                        remediation="add the source reference to the provenance graph",
                        entity_id=self.invocation_id,
                    )
                )
        if not self.provenance.contains_node(self.invocation_id):
            generated.append(
                _fatal(
                    message="method invocation is absent from its provenance graph",
                    remediation="add the invocation node explicitly",
                    entity_id=self.invocation_id,
                )
            )
        elif (
            self.provenance.node_kind(self.invocation_id)
            is not ProvenanceNodeKind.METHOD_INVOCATION
        ):
            generated.append(
                _fatal(
                    message="method invocation provenance node has the wrong kind",
                    remediation="mark the invocation node as method_invocation",
                    entity_id=self.invocation_id,
                )
            )
        if not self.provenance.contains_node(self.input_snapshot.snapshot_id):
            generated.append(
                _fatal(
                    message="invocation snapshot is absent from its provenance graph",
                    remediation="add the resolved snapshot node explicitly",
                    entity_id=self.input_snapshot.snapshot_id,
                )
            )
        elif (
            self.provenance.node_kind(self.input_snapshot.snapshot_id)
            is not ProvenanceNodeKind.RESOLVED_INPUT_SNAPSHOT
        ):
            generated.append(
                _fatal(
                    message="invocation snapshot provenance node has the wrong kind",
                    remediation="mark the snapshot node as resolved_input_snapshot",
                    entity_id=self.input_snapshot.snapshot_id,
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
    def can_execute(self) -> bool:
        """Whether a future method may execute with this invocation context."""
        return not self.diagnostics.has_fatal

    @property
    def snapshot(self) -> ResolvedInputSnapshot:
        """Alias for the immutable snapshot carried by this invocation."""
        return self.input_snapshot

    @property
    def reference_ids(self) -> tuple[str, ...]:
        """Return only caller-supplied reference IDs, without resolving them."""
        return tuple(reference.reference_id for reference in self.references)


ResultT = TypeVar("ResultT")


class MethodResult[ResultT](_ImmutableLifecycleModel):
    """Immutable method output with a fatal gate over any presentable value."""

    result_id: str
    method_id: str
    method_version: str
    inputs: ResolvedInputSnapshot
    invocation_id: str
    provenance: ProvenanceGraph
    applicability: Applicability
    value: ResultT | None = None
    diagnostics: DiagnosticCollection = DiagnosticCollection()
    uncertainty: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _accept_result_aliases(cls, data: Any) -> Any:
        """Normalize result aliases without creating a value or identity."""
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        if "result_id" not in normalized and "id" in normalized:
            normalized["result_id"] = normalized.pop("id")
        if "inputs" not in normalized:
            for alias in ("input_snapshot", "snapshot"):
                if alias in normalized:
                    normalized["inputs"] = normalized.pop(alias)
                    break
        return normalized

    @field_validator("result_id", "method_id", "method_version", "invocation_id")
    @classmethod
    def _require_result_text(cls, value: str) -> str:
        """Require identities instead of silently creating reproducibility data."""
        if not value:
            raise ValueError("result identity text must not be empty")
        return value

    @field_validator("uncertainty")
    @classmethod
    def _reject_empty_uncertainty(cls, value: str | None) -> str | None:
        """Keep absent uncertainty distinct from empty metadata."""
        if value == "":
            raise ValueError("uncertainty must be omitted or non-empty")
        return value

    @field_validator("value")
    @classmethod
    def _require_immutable_result_value(cls, value: ResultT | None) -> ResultT | None:
        """Reject mutable values in a frozen result model."""
        if _contains_mutable_value(value):
            raise ValueError(
                "result value must be an immutable value or frozen domain model"
            )
        return value

    @model_validator(mode="after")
    def _enforce_fatal_gate(self) -> MethodResult[ResultT]:
        """A fatal diagnostic rejects a result carrying a presentable value."""
        generated = list(self.inputs.diagnostics.items)
        generated.extend(self.provenance.diagnostics.items)
        if not self.provenance.contains_node(self.result_id):
            generated.append(
                _fatal(
                    message="calculation result is absent from its provenance graph",
                    remediation="add the calculation-result node explicitly",
                    entity_id=self.result_id,
                )
            )
        elif (
            self.provenance.node_kind(self.result_id)
            is not ProvenanceNodeKind.CALCULATION_RESULT
        ):
            generated.append(
                _fatal(
                    message="calculation result provenance node has the wrong kind",
                    remediation="mark the result node as calculation_result",
                    entity_id=self.result_id,
                )
            )
        if not self.provenance.contains_node(self.invocation_id):
            generated.append(
                _fatal(
                    message="result invocation is absent from its provenance graph",
                    remediation="add the method-invocation node explicitly",
                    entity_id=self.invocation_id,
                )
            )
        elif (
            self.provenance.node_kind(self.invocation_id)
            is not ProvenanceNodeKind.METHOD_INVOCATION
        ):
            generated.append(
                _fatal(
                    message="result invocation provenance node has the wrong kind",
                    remediation="mark the invocation node as method_invocation",
                    entity_id=self.invocation_id,
                )
            )
        merged = _merge_diagnostics(
            self.diagnostics, DiagnosticCollection(diagnostics=tuple(generated))
        )
        object.__setattr__(self, "diagnostics", merged)
        if self.diagnostics.has_fatal and self.value is not None:
            raise ValueError("a fatal diagnostic cannot produce a presentable value")
        return self

    @property
    def can_present_value(self) -> bool:
        """Return the only safe presentation gate for the result value."""
        return (
            self.value is not None
            and not self.diagnostics.has_fatal
            and self.applicability
            not in {
                Applicability.INSUFFICIENT_INFORMATION,
                Applicability.UNSUPPORTED,
            }
        )

    @property
    def is_blocked(self) -> bool:
        """Whether the result is blocked from valid presentation."""
        return not self.can_present_value

    @property
    def input_snapshot(self) -> ResolvedInputSnapshot:
        """Alias for the immutable inputs snapshot carried by the result."""
        return self.inputs

    @property
    def is_presentable(self) -> bool:
        """Readable alias for the fatal/applicability presentation gate."""
        return self.can_present_value

    @property
    def fatal_gate(self) -> object:
        """Expose the complete immutable fatal gate for this result."""
        return self.diagnostics.fatal_gate

    @property
    def presented_value(self) -> ResultT | None:
        """Expose no value at all when the fatal/applicability gate is closed."""
        if not self.can_present_value:
            return None
        return self.value


# Both names use the same generic result contract so their schemas cannot drift.
CalculationResult = MethodResult


def _fatal(
    *,
    message: str,
    remediation: str,
    entity_id: str | None = None,
    field: str | None = None,
    code: FoundationDiagnosticCode = FoundationDiagnosticCode.PROVENANCE_INCOMPLETE,
) -> Diagnostic:
    """Create a structured foundation fatal without adding scientific codes."""
    return Diagnostic(
        code=code,
        severity=Severity.FATAL,
        message=message,
        remediation=remediation,
        entity_id=entity_id,
        field=field,
    )


def _merge_diagnostics(*collections: DiagnosticCollection) -> DiagnosticCollection:
    """Merge diagnostics in first-seen order without duplicate propagation."""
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


def _contains_mutable_value(value: object, seen: set[int] | None = None) -> bool:
    """Reject mutable values nested in a frozen model without copying."""
    if seen is None:
        seen = set()

    if isinstance(value, Quantity):
        validate_quantity_magnitude(value)
        return False

    if isinstance(
        value,
        (
            MutableMapping,
            MutableSequence,
            MutableSet,
            array,
            bytearray,
            deque,
            memoryview,
        ),
    ):
        return True

    if isinstance(value, tuple):
        return any(_contains_mutable_value(item, seen) for item in value)
    if isinstance(value, frozenset):
        return any(_contains_mutable_value(item, seen) for item in value)

    if isinstance(value, BaseModel):
        value_identity = id(value)
        if value_identity in seen:
            return False
        seen.add(value_identity)
        nested_values = tuple(value.__dict__.values())
        extra = getattr(value, "__pydantic_extra__", None)
        if extra is not None:
            nested_values += (extra,)
        return any(_contains_mutable_value(item, seen) for item in nested_values)

    return False


__all__ = [
    "Applicability",
    "CalculationResult",
    "InputDefinition",
    "InputValue",
    "InputValueData",
    "MethodInvocation",
    "MethodResult",
    "ResolvedInputSnapshot",
]
