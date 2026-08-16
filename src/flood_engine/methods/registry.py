"""Immutable in-memory method registry with structural diagnostics.

The registry is a value: an inconsistent registry is constructible and is
reported through fatal diagnostics instead of being repaired, guessed, or
silently dropped. Filesystem loading belongs to a later adapter, never to
this module.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)

from .contracts import MethodContract
from .metadata import MethodMetadata, MethodStatus


def _entry_identity(metadata: MethodMetadata) -> str:
    """Return the deterministic identity used in registry diagnostics."""
    return f"{metadata.method_id}@{metadata.version}"


def _registry_fatal(*, message: str, remediation: str, entity_id: str) -> Diagnostic:
    """Create a structural registry fatal without adding a scientific code."""
    return Diagnostic(
        code=FoundationDiagnosticCode.SCHEMA_INVALID,
        severity=Severity.FATAL,
        message=message,
        remediation=remediation,
        entity_id=entity_id,
    )


class MethodRegistryEntry(BaseModel):
    """One method's metadata paired with its structural contract.

    Identity coherence between the metadata and the contract is checked by
    the owning registry so an inconsistent entry remains inspectable through
    diagnostics.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    metadata: MethodMetadata
    contract: MethodContract

    @property
    def method_id(self) -> str:
        """Expose the metadata identity without selecting a source side."""
        return self.metadata.method_id

    @property
    def version(self) -> str:
        """Expose the metadata version without selecting a source side."""
        return self.metadata.version


class MethodRegistry(BaseModel):
    """Immutable in-memory registry over method entries.

    Diagnostics detect duplicate identities, metadata/contract identity
    mismatch, and a validated state lacking an explicit reference or
    validation cases. None of these conditions is repaired silently.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    entries: tuple[MethodRegistryEntry, ...] = ()

    @property
    def method_ids(self) -> tuple[str, ...]:
        """Return entry method identities in their supplied deterministic order."""
        return tuple(entry.metadata.method_id for entry in self.entries)

    @property
    def diagnostics(self) -> DiagnosticCollection:
        """Return deterministic structural diagnostics for this registry."""
        return DiagnosticCollection(diagnostics=self._diagnostic_items())

    @property
    def has_fatal(self) -> bool:
        """Whether the registry structure blocks safe use."""
        return self.diagnostics.has_fatal

    @property
    def is_valid(self) -> bool:
        """Whether the registry has no structural fatal diagnostic."""
        return not self.has_fatal

    def get_entry(self, method_id: str, version: str) -> MethodRegistryEntry | None:
        """Return the exact-match entry, or ``None`` when absent.

        Ambiguous lookups are not resolved here: a registry holding two
        entries with the same identity is already blocked by its fatal
        diagnostics.
        """
        for entry in self.entries:
            metadata = entry.metadata
            if metadata.method_id == method_id and metadata.version == version:
                return entry
        return None

    def _diagnostic_items(self) -> tuple[Diagnostic, ...]:
        """Compute structural fatals in deterministic entry order."""
        diagnostics: list[Diagnostic] = []
        seen_identities: set[tuple[str, str]] = set()

        for entry in self.entries:
            metadata = entry.metadata
            identity = _entry_identity(metadata)

            if metadata.method_id != entry.contract.method_id or (
                metadata.version != entry.contract.version
            ):
                diagnostics.append(
                    _registry_fatal(
                        message=(
                            "method registry entry metadata identity differs "
                            f"from its contract: {identity}"
                        ),
                        remediation=(
                            "align the metadata and contract method identity "
                            "and version"
                        ),
                        entity_id=identity,
                    )
                )

            identity_key = (metadata.method_id, metadata.version)
            if identity_key in seen_identities:
                diagnostics.append(
                    _registry_fatal(
                        message=f"duplicate method registry identity: {identity}",
                        remediation=(
                            "supply each method identity only once per registry"
                        ),
                        entity_id=identity,
                    )
                )
            seen_identities.add(identity_key)

            if metadata.status is MethodStatus.VALIDATED:
                if not metadata.references:
                    diagnostics.append(
                        _registry_fatal(
                            message=(
                                "method is validated without an explicit "
                                f"reference: {identity}"
                            ),
                            remediation=(
                                "supply the adopted source reference before "
                                "the validated state"
                            ),
                            entity_id=identity,
                        )
                    )
                if not metadata.validation_case_ids:
                    diagnostics.append(
                        _registry_fatal(
                            message=(
                                "method is validated without validation "
                                f"cases: {identity}"
                            ),
                            remediation=(
                                "supply validation case identifiers before "
                                "the validated state"
                            ),
                            entity_id=identity,
                        )
                    )
            elif metadata.status is not MethodStatus.CANDIDATE:
                if not metadata.references:
                    diagnostics.append(
                        _registry_fatal(
                            message=(
                                "method state requires an explicit reference: "
                                f"{identity} ({metadata.status.value})"
                            ),
                            remediation=(
                                "supply the source reference that justifies "
                                "the method state"
                            ),
                            entity_id=identity,
                        )
                    )

        return tuple(diagnostics)


__all__ = ["MethodRegistry", "MethodRegistryEntry"]
