"""Immutable diagnostic aggregation and fatal-gate values."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from pydantic import BaseModel, ConfigDict, field_validator

from .model import Diagnostic, Severity


class FatalGate(BaseModel):
    """Immutable view of every fatal diagnostic in a collection.

    The gate is a value, not an exception or a logger. Keeping the complete
    fatal tuple makes a blocked result inspectable instead of hiding the first
    fatal condition encountered.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    fatal_diagnostics: tuple[Diagnostic, ...]

    @field_validator("fatal_diagnostics")
    @classmethod
    def _validate_fatal_diagnostics(
        cls, diagnostics: tuple[Diagnostic, ...]
    ) -> tuple[Diagnostic, ...]:
        """Keep the gate honest when it is constructed directly."""
        if any(not diagnostic.is_fatal for diagnostic in diagnostics):
            raise ValueError("fatal gate may contain only fatal diagnostics")
        return diagnostics

    @property
    def is_blocked(self) -> bool:
        """Return ``True`` when at least one fatal diagnostic is present."""
        return bool(self.fatal_diagnostics)

    @property
    def is_open(self) -> bool:
        """Return ``True`` only when no fatal diagnostic blocks the gate."""
        return not self.is_blocked

    @property
    def has_fatal(self) -> bool:
        """Expose the gate state using the same vocabulary as the collection."""
        return self.is_blocked


class DiagnosticCollection(BaseModel):
    """Ordered immutable diagnostics with a non-suppressing fatal gate."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    diagnostics: tuple[Diagnostic, ...] = ()

    @property
    def items(self) -> tuple[Diagnostic, ...]:
        """Return the diagnostics in their deterministic insertion order."""
        return self.diagnostics

    @property
    def fatal_diagnostics(self) -> tuple[Diagnostic, ...]:
        """Return every fatal diagnostic without changing collection order."""
        return tuple(
            diagnostic
            for diagnostic in self.diagnostics
            if diagnostic.severity is Severity.FATAL
        )

    @property
    def has_fatal(self) -> bool:
        """Return ``True`` when the collection blocks a valid presented value."""
        return bool(self.fatal_diagnostics)

    @property
    def is_blocked(self) -> bool:
        """Return the fatal-gate state without raising an exception."""
        return self.has_fatal

    @property
    def can_present_value(self) -> bool:
        """Return whether the collection contains no fatal diagnostic."""
        return not self.is_blocked

    @property
    def fatal_gate(self) -> FatalGate:
        """Return an immutable gate that retains all fatal diagnostics."""
        return FatalGate(fatal_diagnostics=self.fatal_diagnostics)

    def add(self, diagnostic: Diagnostic) -> DiagnosticCollection:
        """Return a new collection with ``diagnostic`` appended."""
        return DiagnosticCollection(diagnostics=(*self.diagnostics, diagnostic))

    def extend(self, diagnostics: Iterable[Diagnostic]) -> DiagnosticCollection:
        """Return a new collection with diagnostics appended in input order."""
        return DiagnosticCollection(
            diagnostics=self.diagnostics + tuple(diagnostics),
        )

    def aggregate(self, other: DiagnosticCollection) -> DiagnosticCollection:
        """Return a new collection preserving both deterministic orders."""
        return DiagnosticCollection(
            diagnostics=self.diagnostics + other.diagnostics,
        )

    def iter_diagnostics(self) -> Iterator[Diagnostic]:
        """Iterate over diagnostics without exposing mutable storage."""
        return iter(self.diagnostics)

    def __len__(self) -> int:
        """Return the number of diagnostics in the collection."""
        return len(self.diagnostics)


def merge_collections(*collections: DiagnosticCollection) -> DiagnosticCollection:
    """Merge collections preserving deterministic first-seen order.

    Diagnostics that repeat with identical code, severity, text, and
    references are kept once; nothing is silently dropped otherwise.
    """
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


__all__ = ["DiagnosticCollection", "FatalGate", "merge_collections"]
