"""Benchmark manifest models and filesystem loading shell.

The foundation has no adopted scientific expected values, so manifests carry
structural contract data only: identity, quantity name, reference category,
source identity, and a per-case tolerance with an explicit reason. A global
tolerance is prohibited by the project contract; every case declares its own.
"""

from __future__ import annotations

import json
import math
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.domain import ScenarioValueData


class BenchmarkReferenceType(StrEnum):
    """Closed categories of independent evidence for a benchmark case."""

    ANALYTICAL = "analytical"
    TEXTBOOK = "textbook"
    INDEPENDENT = "independent"
    SOLVER_CROSS_CHECK = "solver_cross_check"
    REGRESSION = "regression"


class BenchmarkTolerance(BaseModel):
    """Per-case tolerance with a mandatory documented reason."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    absolute: float | None = None
    relative: float | None = None
    reason: str

    @field_validator("reason")
    @classmethod
    def _require_reason(cls, value: str) -> str:
        """Reject a tolerance nobody can justify."""
        if not value:
            raise ValueError("tolerance reason must not be empty")
        return value

    @field_validator("absolute", "relative")
    @classmethod
    def _require_positive_finite_bound(cls, value: float | None) -> float | None:
        """Reject degenerate tolerance bounds."""
        if value is None:
            return value
        if not math.isfinite(value) or value <= 0:
            raise ValueError("tolerance bounds must be positive and finite")
        return value

    @property
    def has_bound(self) -> bool:
        """Whether at least one numeric tolerance bound is declared."""
        return self.absolute is not None or self.relative is not None


class BenchmarkInput(BaseModel):
    """One named structural input declared by a benchmark case."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    key: str
    value: ScenarioValueData

    @field_validator("key")
    @classmethod
    def _require_key(cls, value: str) -> str:
        """Reject an input declaration without identity."""
        if not value:
            raise ValueError("benchmark input key must not be empty")
        return value

    @field_validator("value")
    @classmethod
    def _require_finite_scalar(cls, value: ScenarioValueData) -> ScenarioValueData:
        """Reject non-finite numeric input values."""
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("benchmark input values must be finite")
        return value


class BenchmarkExpected(BaseModel):
    """The expected value declared by a benchmark case."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    value: ScenarioValueData
    notes: str | None = None

    @field_validator("value")
    @classmethod
    def _require_finite_scalar(cls, value: ScenarioValueData) -> ScenarioValueData:
        """Reject non-finite numeric expected values."""
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("benchmark expected values must be finite")
        return value

    @field_validator("notes")
    @classmethod
    def _reject_empty_notes(cls, value: str | None) -> str | None:
        """Do not encode absent notes as an empty string."""
        if value == "":
            raise ValueError("benchmark notes must be omitted or non-empty")
        return value


class BenchmarkManifest(BaseModel):
    """Structural declaration of one benchmark case.

    The manifest carries no scientific content in the foundation: identity,
    registered case pointer, quantity name, reference category, source,
    per-case tolerance, inputs, and expected value.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    manifest_id: str
    case_id: str
    quantity: str
    reference_type: BenchmarkReferenceType
    source: str
    tolerance: BenchmarkTolerance
    inputs: tuple[BenchmarkInput, ...] = ()
    expected: BenchmarkExpected

    @field_validator("manifest_id", "case_id", "quantity", "source")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject a manifest that cannot be identified or traced."""
        if not value:
            raise ValueError("benchmark manifest text must not be empty")
        return value


class ManifestLoadResult(BaseModel):
    """Immutable outcome of one benchmark manifest load attempt."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    manifests: tuple[BenchmarkManifest, ...]
    diagnostics: DiagnosticCollection

    @property
    def is_valid(self) -> bool:
        """Whether the load produced a structurally clean manifest catalog."""
        return not self.diagnostics.has_fatal


def _manifest_diagnostic(
    *,
    message: str,
    remediation: str,
    entity_id: str | None = None,
    code: FoundationDiagnosticCode = FoundationDiagnosticCode.SCHEMA_INVALID,
) -> Diagnostic:
    """Create a manifest diagnostic without introducing a scientific code."""
    return Diagnostic(
        code=code,
        severity=Severity.FATAL,
        message=message,
        remediation=remediation,
        entity_id=entity_id,
    )


def _failed_manifest_load(diagnostic: Diagnostic) -> ManifestLoadResult:
    """Return an empty catalog carrying one fatal load diagnostic."""
    return ManifestLoadResult(
        manifests=(),
        diagnostics=DiagnosticCollection(diagnostics=(diagnostic,)),
    )


def load_manifest_file(path: str | Path) -> ManifestLoadResult:
    """Load one benchmark manifest document with explicit diagnostics.

    The foundation document shape is a JSON object with a ``manifests`` list;
    each item must satisfy ``BenchmarkManifest``. Invalid items are reported
    individually and never silently dropped.
    """
    source = Path(path)
    source_label = str(source)

    if not source.is_file():
        return _failed_manifest_load(
            _manifest_diagnostic(
                message=f"benchmark manifest file does not exist: {source_label}",
                remediation="supply an existing benchmark manifest path",
                entity_id=source_label,
                code=FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT,
            )
        )

    try:
        parsed: Any = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return _failed_manifest_load(
            _manifest_diagnostic(
                message=f"benchmark manifest is not valid JSON: {error}",
                remediation="repair the manifest so it parses as JSON",
                entity_id=source_label,
            )
        )

    if not isinstance(parsed, dict) or not isinstance(parsed.get("manifests"), list):
        return _failed_manifest_load(
            _manifest_diagnostic(
                message=(
                    "benchmark manifest must be a JSON object with a "
                    f"'manifests' list: {source_label}"
                ),
                remediation="supply manifests as a list of objects",
                entity_id=source_label,
            )
        )

    diagnostics: list[Diagnostic] = []
    manifests: list[BenchmarkManifest] = []
    for index, raw_manifest in enumerate(parsed["manifests"]):
        entity_label = f"{source_label}#manifests[{index}]"
        if not isinstance(raw_manifest, dict):
            diagnostics.append(
                _manifest_diagnostic(
                    message=(
                        f"benchmark manifest entry is not an object: {entity_label}"
                    ),
                    remediation="supply each manifest as a JSON object",
                    entity_id=entity_label,
                )
            )
            continue
        try:
            manifests.append(BenchmarkManifest.model_validate(raw_manifest))
        except ValidationError:
            diagnostics.append(
                _manifest_diagnostic(
                    message=(
                        "benchmark manifest does not satisfy the foundation "
                        f"contract: {entity_label}"
                    ),
                    remediation=(
                        "supply manifest_id, quantity, reference_type, source, "
                        "and a reasoned tolerance"
                    ),
                    entity_id=entity_label,
                )
            )

    return ManifestLoadResult(
        manifests=tuple(manifests),
        diagnostics=DiagnosticCollection(diagnostics=tuple(diagnostics)),
    )


__all__ = [
    "BenchmarkExpected",
    "BenchmarkInput",
    "BenchmarkManifest",
    "BenchmarkReferenceType",
    "BenchmarkTolerance",
    "ManifestLoadResult",
    "load_manifest_file",
]
