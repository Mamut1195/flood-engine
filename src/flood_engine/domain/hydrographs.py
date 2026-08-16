"""Canonical hydrograph entities (M1-T05 spec §3).

A ``Hydrograph`` is a discharge series over a timezone-aware, strictly
increasing timeline. Negative discharges are flagged with a warning
diagnostic: they are surfaced, never silently corrected or hidden. Peak and
volume quality metadata belong to M3-T05.
"""

from __future__ import annotations

from datetime import datetime
from itertools import pairwise

from pydantic import field_validator, model_validator

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
    merge_collections,
)
from flood_engine.provenance import ProvenanceGraph
from flood_engine.units import CanonicalQuantity, QuantityKind

from .entity_base import EntityModel, entity_node_diagnostic


class Hydrograph(EntityModel):
    """A discharge series with explicit quality diagnostics."""

    hydrograph_id: str
    name: str | None = None
    timestamps: tuple[datetime, ...]
    discharges: tuple[CanonicalQuantity, ...]
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @field_validator("hydrograph_id")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject an absent hydrograph identity."""
        if not value:
            raise ValueError("hydrograph identity must not be empty")
        return value

    @field_validator("name")
    @classmethod
    def _reject_empty_optional_text(cls, value: str | None) -> str | None:
        """Do not encode an absent name as an empty string."""
        if value == "":
            raise ValueError("optional hydrograph text must be omitted or non-empty")
        return value

    @field_validator("timestamps")
    @classmethod
    def _require_timeline(cls, value: tuple[datetime, ...]) -> tuple[datetime, ...]:
        """Require a non-empty, tz-aware, strictly increasing timeline."""
        if not value:
            raise ValueError("hydrograph requires at least one timestamp")
        for timestamp in value:
            if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                raise ValueError("hydrograph timestamps must be timezone-aware")
        if any(later <= earlier for earlier, later in pairwise(value)):
            raise ValueError("hydrograph timestamps must be strictly increasing")
        return value

    @field_validator("discharges")
    @classmethod
    def _require_discharges(
        cls, value: tuple[CanonicalQuantity, ...]
    ) -> tuple[CanonicalQuantity, ...]:
        """Require discharge-kind values; negativity is diagnosed, not raised."""
        if not value:
            raise ValueError("hydrograph requires at least one discharge")
        for discharge in value:
            if discharge.quantity is not QuantityKind.DISCHARGE:
                raise ValueError(
                    "hydrograph values must carry the discharge quantity kind"
                )
        return value

    @model_validator(mode="after")
    def _validate_series_and_provenance(self) -> Hydrograph:
        """Flag negative discharges and enforce graph membership."""
        if len(self.timestamps) != len(self.discharges):
            raise ValueError("timestamps and discharges must have the same length")

        generated: list[Diagnostic] = []
        if any(discharge.value_si < 0 for discharge in self.discharges):
            generated.append(
                Diagnostic(
                    code=FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT,
                    severity=Severity.WARNING,
                    message="hydrograph contains negative discharge values",
                    remediation="review the series before using it",
                    entity_id=self.hydrograph_id,
                )
            )
        if not self.provenance.contains_node(self.hydrograph_id):
            generated.append(
                entity_node_diagnostic(entity_id=self.hydrograph_id, label="hydrograph")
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
        """Whether the hydrograph has no fatal structural diagnostic."""
        return not self.diagnostics.has_fatal


__all__ = ["Hydrograph"]
