"""Immutable method metadata and the closed validation-state vocabulary.

Metadata describes identity, category, state, references, and limitations of
a method. It never advances a state automatically and never adopts a source;
adoption remains an explicit human engineering decision elsewhere in the
domain.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, field_validator

from flood_engine.provenance import SourceReference


class MethodStatus(StrEnum):
    """Validation states declared by the project's scientific roadmap.

    The sequence ``candidate -> sourced -> specified -> implemented ->
    verified -> validated`` is the documented state machine. A state is
    supplied by the caller and never inferred from a method name, a result,
    or the presence of code.
    """

    CANDIDATE = "candidate"
    SOURCED = "sourced"
    SPECIFIED = "specified"
    IMPLEMENTED = "implemented"
    VERIFIED = "verified"
    VALIDATED = "validated"


class MethodMetadata(BaseModel):
    """Immutable descriptive record for one method identity.

    Construction does not enforce the validated-state reference rule; that
    rule belongs to the in-memory registry diagnostics so an inconsistent
    registry can be inspected instead of failing a single model in
    isolation.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    method_id: str
    version: str
    category: str
    name: str
    status: MethodStatus
    references: tuple[SourceReference, ...] = ()
    applicability: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    validation_case_ids: tuple[str, ...] = ()
    function: str | None = None

    @field_validator("method_id", "version", "category", "name")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject metadata that cannot identify or describe the method."""
        if not value:
            raise ValueError("method metadata text must not be empty")
        return value

    @field_validator("applicability", "limitations", "validation_case_ids")
    @classmethod
    def _reject_empty_items(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Keep metadata text collections free of empty entries."""
        if any(not item for item in value):
            raise ValueError("method metadata text items must be non-empty")
        return value

    @field_validator("function")
    @classmethod
    def _reject_empty_function(cls, value: str | None) -> str | None:
        """An implementation pointer is either omitted or complete."""
        if value == "":
            raise ValueError("function pointer must be omitted or non-empty")
        return value

    @field_validator("references")
    @classmethod
    def _reject_duplicate_references(
        cls, value: tuple[SourceReference, ...]
    ) -> tuple[SourceReference, ...]:
        """Preserve caller order while requiring unique reference identities."""
        reference_ids = [reference.reference_id for reference in value]
        if len(set(reference_ids)) != len(reference_ids):
            raise ValueError("method metadata references must have unique identities")
        return value


__all__ = ["MethodMetadata", "MethodStatus"]
