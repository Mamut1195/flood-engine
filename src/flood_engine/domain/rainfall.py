"""Canonical rainfall event entities (M1-T05 spec §3).

A ``RainfallEvent`` is a uniform-step intensity series with timezone-aware,
strictly increasing timestamps. Irregular series are QC material (M2-T01);
the canonical event is uniform by construction and never interpolates.
"""

from __future__ import annotations

from datetime import datetime
from itertools import pairwise

from pydantic import field_validator, model_validator

from flood_engine.diagnostics import DiagnosticCollection, merge_collections
from flood_engine.provenance import ProvenanceGraph
from flood_engine.units import CanonicalQuantity, QuantityKind

from .entity_base import EntityModel, entity_node_diagnostic


class RainfallEvent(EntityModel):
    """Uniform-step rainfall intensities over a canonical timeline."""

    event_id: str
    name: str | None = None
    timestamps: tuple[datetime, ...]
    intensities: tuple[CanonicalQuantity, ...]
    timezone: str
    spatial_support: str | None = None
    temporal_pattern: str | None = None
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @field_validator("event_id", "timezone")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject incomplete event identity or timezone convention."""
        if not value:
            raise ValueError("rainfall event identity text must not be empty")
        return value

    @field_validator("name", "spatial_support", "temporal_pattern")
    @classmethod
    def _reject_empty_optional_text(cls, value: str | None) -> str | None:
        """Do not encode absent metadata as an empty string."""
        if value == "":
            raise ValueError("optional event text must be omitted or non-empty")
        return value

    @field_validator("timestamps")
    @classmethod
    def _require_timeline(cls, value: tuple[datetime, ...]) -> tuple[datetime, ...]:
        """Require a non-empty, tz-aware, strictly increasing timeline."""
        if not value:
            raise ValueError("rainfall event requires at least one timestamp")
        for timestamp in value:
            if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                raise ValueError("rainfall timestamps must be timezone-aware")
        if any(later <= earlier for earlier, later in pairwise(value)):
            raise ValueError("rainfall timestamps must be strictly increasing")
        return value

    @field_validator("intensities")
    @classmethod
    def _require_intensities(
        cls, value: tuple[CanonicalQuantity, ...]
    ) -> tuple[CanonicalQuantity, ...]:
        """Require non-negative intensities of the correct quantity kind."""
        if not value:
            raise ValueError("rainfall event requires at least one intensity")
        for intensity in value:
            if intensity.quantity is not QuantityKind.RAINFALL_INTENSITY:
                raise ValueError(
                    "rainfall intensities must carry the rainfall_intensity kind"
                )
            if intensity.value_si < 0:
                raise ValueError("rainfall intensities must be non-negative")
        return value

    @model_validator(mode="after")
    def _validate_series_and_provenance(self) -> RainfallEvent:
        """Enforce series consistency and graph membership."""
        if len(self.timestamps) != len(self.intensities):
            raise ValueError("timestamps and intensities must have the same length")
        if len(self.timestamps) >= 3:
            intervals = {
                later - earlier for earlier, later in pairwise(self.timestamps)
            }
            if len(intervals) != 1:
                raise ValueError("canonical rainfall events require a uniform timestep")

        generated = []
        if not self.provenance.contains_node(self.event_id):
            generated.append(
                entity_node_diagnostic(entity_id=self.event_id, label="rainfall event")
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
        """Whether the event has no fatal structural diagnostic."""
        return not self.diagnostics.has_fatal


__all__ = ["RainfallEvent"]
