"""Benchmark runner: deterministic comparison of actual vs expected values.

Implements the structural comparison rules of the M1-T06 spec (§2). The
tolerance is always the one declared by the manifest; a global tolerance
does not exist. No hydrologic or hydraulic computation happens here.
"""

from __future__ import annotations

from collections.abc import Callable
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.domain import ScenarioValueData
from flood_engine.units import CanonicalQuantity, QuantityKind

from .loader import BenchmarkManifest

#: Signature of a registered benchmark case: pure function producing the
#: actual value for one manifest.
BenchmarkCase = Callable[[BenchmarkManifest], ScenarioValueData]


class BenchmarkStatus(StrEnum):
    """Closed outcome vocabulary for one benchmark execution."""

    PASS = "pass"
    FAIL = "fail"
    ERROR = "error"


class BenchmarkOutcome(BaseModel):
    """Immutable result of executing one benchmark manifest."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    manifest_id: str
    status: BenchmarkStatus
    message: str


def _numeric_parts(
    value: ScenarioValueData,
) -> tuple[float, QuantityKind | None] | None:
    """Return (magnitude, kind) for numeric values, or None otherwise."""
    if isinstance(value, CanonicalQuantity):
        return value.value_si, value.quantity
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value), None
    return None


def run_benchmark(
    manifest: BenchmarkManifest,
    *,
    case: BenchmarkCase,
) -> BenchmarkOutcome:
    """Execute one case and compare the actual value against the manifest."""
    try:
        actual = case(manifest)
    except Exception as error:
        return BenchmarkOutcome(
            manifest_id=manifest.manifest_id,
            status=BenchmarkStatus.ERROR,
            message=f"case raised {type(error).__name__}: {error}",
        )

    expected = manifest.expected.value
    actual_parts = _numeric_parts(actual)
    expected_parts = _numeric_parts(expected)

    if actual_parts is None or expected_parts is None:
        if actual == expected:
            return BenchmarkOutcome(
                manifest_id=manifest.manifest_id,
                status=BenchmarkStatus.PASS,
                message="exact equality",
            )
        return BenchmarkOutcome(
            manifest_id=manifest.manifest_id,
            status=BenchmarkStatus.FAIL,
            message=f"values differ: actual={actual!r} expected={expected!r}",
        )

    actual_magnitude, actual_kind = actual_parts
    expected_magnitude, expected_kind = expected_parts
    if actual_kind is not expected_kind:
        return BenchmarkOutcome(
            manifest_id=manifest.manifest_id,
            status=BenchmarkStatus.ERROR,
            message=(
                f"quantity kinds differ: actual={actual_kind} expected={expected_kind}"
            ),
        )

    tolerance = manifest.tolerance
    delta = abs(actual_magnitude - expected_magnitude)

    if tolerance.relative is not None and expected_magnitude == 0:
        return BenchmarkOutcome(
            manifest_id=manifest.manifest_id,
            status=BenchmarkStatus.ERROR,
            message="relative tolerance is undefined for a zero expected value",
        )

    within_absolute = tolerance.absolute is None or delta <= tolerance.absolute
    within_relative = tolerance.relative is None or (
        delta / abs(expected_magnitude) <= tolerance.relative
    )

    if within_absolute and within_relative:
        return BenchmarkOutcome(
            manifest_id=manifest.manifest_id,
            status=BenchmarkStatus.PASS,
            message=f"delta {delta!r} within the declared tolerance",
        )
    return BenchmarkOutcome(
        manifest_id=manifest.manifest_id,
        status=BenchmarkStatus.FAIL,
        message=(
            f"delta {delta!r} exceeds the declared tolerance "
            f"(absolute={tolerance.absolute}, relative={tolerance.relative})"
        ),
    )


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


__all__ = [
    "BenchmarkCase",
    "BenchmarkOutcome",
    "BenchmarkStatus",
    "run_benchmark",
    "validate_manifests",
]
