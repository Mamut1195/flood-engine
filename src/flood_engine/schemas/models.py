"""Canonical foundation schema roots and the schema manifest.

The roots are the frozen Pydantic models that M0 can fully represent in JSON
Schema. The dimensional lifecycle models embed Pint quantities whose exact
Pydantic/Pint serialization is deferred by the architecture design (§7.2 and
§12) and are declared here as deferred instead of being exported.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, field_validator

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCodeDefinition,
    DiagnosticCollection,
    FatalGate,
)
from flood_engine.domain import (
    AnnualMaximaEntry,
    AnnualMaximaResult,
    EngineeringDecision,
    EngineeringParameter,
    ExtractionRecipe,
    Hydrograph,
    RainfallEvent,
    RainfallQCReport,
    RainfallSeries,
    ResolvedScenario,
    Scenario,
    ScenarioOverride,
    Subbasin,
    Watershed,
)
from flood_engine.methods import (
    MethodContract,
    MethodInputSpec,
    MethodMetadata,
    MethodOutputSpec,
    MethodRange,
    MethodRegistry,
    MethodRegistryEntry,
)
from flood_engine.provenance import (
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    SourceReference,
)
from flood_engine.units import CanonicalQuantity, QuantityDisplay

#: Foundation schema version for the M0 root contracts.
#: Bumped to 1.1.0 by M1-T04: backward-compatible field additions
#: (MethodRange, input ranges, applicability, function pointer).
#: Bumped to 1.2.0 by M1-T05: new entity roots (watershed, rainfall,
#: hydrograph, scenario families).
#: Bumped to 1.3.0 by M2-T01: new roots RainfallSeries and RainfallQCReport.
#: Bumped to 1.4.0 by M2-T02: new roots ExtractionRecipe, AnnualMaximaEntry,
#: and AnnualMaximaResult.
FOUNDATION_SCHEMA_VERSION = "1.4.0"

#: Root models exported deterministically by ``flood_engine.schemas.export``.
FOUNDATION_SCHEMA_MODELS: tuple[type[BaseModel], ...] = (
    Diagnostic,
    DiagnosticCodeDefinition,
    DiagnosticCollection,
    FatalGate,
    QuantityDisplay,
    CanonicalQuantity,
    SourceReference,
    ProvenanceNode,
    ProvenanceEdge,
    ProvenanceGraph,
    EngineeringDecision,
    EngineeringParameter,
    Watershed,
    Subbasin,
    RainfallEvent,
    RainfallSeries,
    RainfallQCReport,
    ExtractionRecipe,
    AnnualMaximaEntry,
    AnnualMaximaResult,
    Hydrograph,
    Scenario,
    ScenarioOverride,
    ResolvedScenario,
    MethodInputSpec,
    MethodOutputSpec,
    MethodRange,
    MethodContract,
    MethodMetadata,
    MethodRegistryEntry,
    MethodRegistry,
)

#: Dimensional lifecycle models deliberately excluded from the M0 export.
DEFERRED_DIMENSIONAL_MODELS: tuple[str, ...] = (
    "InputValue",
    "InputDefinition",
    "ResolvedInputSnapshot",
    "MethodInvocation",
    "MethodResult",
)

#: Why the deferred models are absent from the M0 schema export.
DEFERRED_DIMENSIONAL_REASON = (
    "Pint quantity serialization with Pydantic is deferred by the architecture "
    "design (§7.2, §12) and belongs to M1-T01/M1-T05; exporting these models "
    "now would publish an unsupported dimensional representation."
)


class SchemaManifest(BaseModel):
    """Immutable description of one foundation schema export.

    The manifest carries no timestamp, host name, or environment data so a
    repeated build produces the same value.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    schema_version: str
    models: tuple[str, ...]
    deferred_models: tuple[str, ...]
    deferred_reason: str

    @field_validator("schema_version", "deferred_reason")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject a manifest that cannot describe its export."""
        if not value:
            raise ValueError("schema manifest text must not be empty")
        return value

    @field_validator("models", "deferred_models")
    @classmethod
    def _require_unique_names(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Require uniquely named schema entries while preserving order."""
        if any(not name for name in value):
            raise ValueError("schema manifest names must be non-empty")
        if len(set(value)) != len(value):
            raise ValueError("schema manifest names must be unique")
        return value


def build_schema_manifest() -> SchemaManifest:
    """Return the deterministic manifest for the foundation schema roots."""
    return SchemaManifest(
        schema_version=FOUNDATION_SCHEMA_VERSION,
        models=tuple(model.__name__ for model in FOUNDATION_SCHEMA_MODELS),
        deferred_models=DEFERRED_DIMENSIONAL_MODELS,
        deferred_reason=DEFERRED_DIMENSIONAL_REASON,
    )


__all__ = [
    "DEFERRED_DIMENSIONAL_MODELS",
    "DEFERRED_DIMENSIONAL_REASON",
    "FOUNDATION_SCHEMA_MODELS",
    "FOUNDATION_SCHEMA_VERSION",
    "SchemaManifest",
    "build_schema_manifest",
]
