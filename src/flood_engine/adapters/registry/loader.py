"""Filesystem loader that turns JSON documents into the in-memory registry.

Reading and parsing external files is adapter I/O; the scientific core only
ever receives constructed registry objects. The loader never invents
defaults: malformed content becomes explicit diagnostics.

Foundation format
-----------------
The foundation loader accepts one canonical JSON shape::

    {
      "entries": [
        {
          "metadata": {"method_id": "...", ...},
          "contract": {"method_id": "...", ...}
        }
      ]
    }

YAML registry documents are not supported in the foundation because the
runtime dependencies are limited to Pint and Pydantic; the loader reports
the unsupported format instead of approximating it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.methods import MethodRegistry, MethodRegistryEntry

#: Suffixes that identify an unsupported YAML registry document.
_YAML_SUFFIXES = frozenset({".yaml", ".yml"})


class RegistryLoadResult(BaseModel):
    """Immutable outcome of one registry load attempt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    registry: MethodRegistry
    diagnostics: DiagnosticCollection

    @property
    def is_valid(self) -> bool:
        """Whether the load produced a structurally clean registry."""
        return not self.diagnostics.has_fatal and self.registry.is_valid


def _load_diagnostic(
    *,
    message: str,
    remediation: str,
    entity_id: str | None = None,
    code: FoundationDiagnosticCode = FoundationDiagnosticCode.SCHEMA_INVALID,
) -> Diagnostic:
    """Create a loader diagnostic without introducing a scientific code."""
    return Diagnostic(
        code=code,
        severity=Severity.FATAL,
        message=message,
        remediation=remediation,
        entity_id=entity_id,
    )


def _failed_load(
    *,
    message: str,
    remediation: str,
    entity_id: str | None = None,
    code: FoundationDiagnosticCode = FoundationDiagnosticCode.SCHEMA_INVALID,
) -> RegistryLoadResult:
    """Return an empty registry carrying one fatal load diagnostic."""
    return RegistryLoadResult(
        registry=MethodRegistry(),
        diagnostics=DiagnosticCollection(
            diagnostics=(
                _load_diagnostic(
                    message=message,
                    remediation=remediation,
                    entity_id=entity_id,
                    code=code,
                ),
            )
        ),
    )


def load_registry_file(path: str | Path) -> RegistryLoadResult:
    """Load one registry document and report every structural problem.

    The returned value always carries both the constructed registry (possibly
    empty) and the complete deterministic diagnostics for the document.
    """
    source = Path(path)
    source_label = str(source)

    if source.suffix.lower() in _YAML_SUFFIXES:
        return _failed_load(
            message=(
                "YAML registry documents are not supported by the "
                f"foundation loader: {source_label}"
            ),
            remediation="supply the method registry as canonical JSON",
            entity_id=source_label,
        )

    if not source.is_file():
        return _failed_load(
            message=f"method registry file does not exist: {source_label}",
            remediation="supply an existing registry document path",
            entity_id=source_label,
            code=FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT,
        )

    raw_text = source.read_text(encoding="utf-8")
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as error:
        return _failed_load(
            message=f"method registry document is not valid JSON: {error}",
            remediation="repair the registry document so it parses as JSON",
            entity_id=source_label,
        )

    return _build_result(parsed, source_label)


def _build_result(parsed: Any, source_label: str) -> RegistryLoadResult:
    """Convert parsed JSON into registry entries and diagnostics."""
    if not isinstance(parsed, dict) or not isinstance(parsed.get("entries"), list):
        return _failed_load(
            message=(
                "method registry document must be a JSON object with an "
                f"'entries' list: {source_label}"
            ),
            remediation=(
                "supply entries as a list of objects with 'metadata' and "
                "'contract' members"
            ),
            entity_id=source_label,
        )

    diagnostics: list[Diagnostic] = []
    entries: list[MethodRegistryEntry] = []
    for index, raw_entry in enumerate(parsed["entries"]):
        entity_label = f"{source_label}#entries[{index}]"
        if not isinstance(raw_entry, dict):
            diagnostics.append(
                _load_diagnostic(
                    message=f"registry entry is not an object: {entity_label}",
                    remediation="supply each entry as a JSON object",
                    entity_id=entity_label,
                )
            )
            continue
        try:
            entries.append(MethodRegistryEntry.model_validate(raw_entry))
        except ValidationError as error:
            diagnostics.append(
                _load_diagnostic(
                    message=(
                        "registry entry does not satisfy the foundation "
                        f"schema: {entity_label}: {error.error_count()} "
                        "validation problem(s)"
                    ),
                    remediation=(
                        "repair the entry against the method registry schemas"
                    ),
                    entity_id=entity_label,
                )
            )

    registry = MethodRegistry(entries=tuple(entries))
    merged = DiagnosticCollection(diagnostics=tuple(diagnostics)).aggregate(
        registry.diagnostics
    )
    return RegistryLoadResult(registry=registry, diagnostics=merged)


__all__ = ["RegistryLoadResult", "load_registry_file"]
