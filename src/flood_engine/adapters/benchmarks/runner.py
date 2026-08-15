"""Structural validation shell for benchmark manifest catalogs.

The foundation has no adopted scientific expected values, so this runner
validates catalog structure only. Executing a scientific case remains
blocked until a sourced method, an independent expected value, and a
justified tolerance exist for that case.
"""

from __future__ import annotations

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)

from .loader import BenchmarkManifest


def validate_manifests(
    manifests: tuple[BenchmarkManifest, ...],
) -> DiagnosticCollection:
    """Return deterministic structural diagnostics for a manifest catalog.

    The foundation check detects duplicate manifest identities. It never
    invents a missing tolerance, source, or expected value.
    """
    diagnostics: list[Diagnostic] = []
    seen_identities: set[str] = set()

    for manifest in manifests:
        if not manifest.tolerance.has_bound:
            diagnostics.append(
                Diagnostic(
                    code=FoundationDiagnosticCode.SCHEMA_INVALID,
                    severity=Severity.FATAL,
                    message=(
                        "benchmark manifest declares no numeric tolerance "
                        f"bound: {manifest.manifest_id}"
                    ),
                    remediation=(
                        "declare an absolute or relative tolerance bound "
                        "with its reason"
                    ),
                    entity_id=manifest.manifest_id,
                )
            )
        if manifest.manifest_id in seen_identities:
            diagnostics.append(
                Diagnostic(
                    code=FoundationDiagnosticCode.SCHEMA_INVALID,
                    severity=Severity.FATAL,
                    message=(
                        f"duplicate benchmark manifest identity: {manifest.manifest_id}"
                    ),
                    remediation=(
                        "supply each benchmark identity only once per catalog"
                    ),
                    entity_id=manifest.manifest_id,
                )
            )
        seen_identities.add(manifest.manifest_id)

    return DiagnosticCollection(diagnostics=tuple(diagnostics))


__all__ = ["validate_manifests"]
