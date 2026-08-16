"""Scenario entities with declarative inheritance (DATA_MODEL §11).

A ``Scenario`` declares overrides over an optional parent; a
``ResolvedScenario`` is the immutable flat result produced by a workflow
(M3-T07). This foundation validates structure only and never resolves a
scenario chain by itself.
"""

from __future__ import annotations

import math
from datetime import datetime

from pydantic import (
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
    field_validator,
    model_validator,
)

from flood_engine.diagnostics import DiagnosticCollection, merge_collections
from flood_engine.provenance import ProvenanceGraph
from flood_engine.units import CanonicalQuantity

from .entity_base import EntityModel, entity_node_diagnostic

type ScenarioValueData = (
    CanonicalQuantity | StrictBool | StrictInt | StrictFloat | StrictStr
)


class ScenarioOverride(EntityModel):
    """One declared override applied over a parent scenario."""

    path: str
    value: ScenarioValueData

    @field_validator("path")
    @classmethod
    def _require_path(cls, value: str) -> str:
        """Reject an override without a target path."""
        if not value:
            raise ValueError("scenario override path must not be empty")
        return value

    @field_validator("value")
    @classmethod
    def _require_finite_scalar(cls, value: ScenarioValueData) -> ScenarioValueData:
        """Reject non-finite numeric override values."""
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("scenario override values must be finite")
        return value


class Scenario(EntityModel):
    """A named set of assumptions with optional inheritance."""

    scenario_id: str
    name: str
    parent_id: str | None = None
    description: str | None = None
    overrides: tuple[ScenarioOverride, ...] = ()
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @field_validator("scenario_id", "name")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject incomplete scenario identity."""
        if not value:
            raise ValueError("scenario identity text must not be empty")
        return value

    @field_validator("parent_id", "description")
    @classmethod
    def _reject_empty_optional_text(cls, value: str | None) -> str | None:
        """Do not encode absent metadata as an empty string."""
        if value == "":
            raise ValueError("optional scenario text must be omitted or non-empty")
        return value

    @model_validator(mode="after")
    def _validate_overrides_and_provenance(self) -> Scenario:
        """Reject duplicate override paths and enforce graph membership."""
        paths = [override.path for override in self.overrides]
        if len(set(paths)) != len(paths):
            raise ValueError("scenario override paths must be unique")

        generated = []
        if not self.provenance.contains_node(self.scenario_id):
            generated.append(
                entity_node_diagnostic(entity_id=self.scenario_id, label="scenario")
            )
        object.__setattr__(
            self,
            "diagnostics",
            merge_collections(
                self.diagnostics,
                DiagnosticCollection(diagnostics=tuple(generated)),
            ),
        )
        return self

    @property
    def is_valid(self) -> bool:
        """Whether the scenario has no fatal structural diagnostic."""
        return not self.diagnostics.has_fatal


#: One resolved value inside a ``ResolvedScenario``; same shape as an
#: override, renamed so the two semantics never blur.
ScenarioValue = ScenarioOverride


class ResolvedScenario(EntityModel):
    """Immutable flat result of resolving one scenario chain."""

    scenario_id: str
    resolved_values: tuple[ScenarioValue, ...]
    resolved_at: datetime

    @field_validator("scenario_id")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject a resolved scenario without identity."""
        if not value:
            raise ValueError("resolved scenario identity must not be empty")
        return value

    @field_validator("resolved_at")
    @classmethod
    def _require_aware_timestamp(cls, value: datetime) -> datetime:
        """Require a timezone-aware resolution timestamp (DATA_MODEL §24)."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("resolved_at must be timezone-aware")
        return value

    @field_validator("resolved_values")
    @classmethod
    def _require_unique_paths(
        cls, value: tuple[ScenarioValue, ...]
    ) -> tuple[ScenarioValue, ...]:
        """A resolved scenario never carries contradictory duplicate values."""
        paths = [item.path for item in value]
        if len(set(paths)) != len(paths):
            raise ValueError("resolved scenario value paths must be unique")
        return value


__all__ = [
    "ResolvedScenario",
    "Scenario",
    "ScenarioOverride",
    "ScenarioValue",
    "ScenarioValueData",
]
