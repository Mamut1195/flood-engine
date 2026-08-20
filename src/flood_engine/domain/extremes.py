"""Annual maxima extraction models (M2-T02 spec §2).

The recipe and the extracted entries are immutable domain values. The water
year label convention is structural: the label is the year in which the
water year period starts, so a start month of one reproduces calendar
years. No statistical frequency claim is attached to any field.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from itertools import pairwise

from pydantic import field_validator, model_validator

from flood_engine.diagnostics import DiagnosticCollection, merge_collections
from flood_engine.provenance import ProvenanceGraph
from flood_engine.units import CanonicalQuantity, QuantityKind

from .entity_base import EntityModel, entity_node_diagnostic


class ExtractionKind(StrEnum):
    """Closed extraction-recipe vocabulary; POT belongs to a sourced ticket."""

    ANNUAL_MAXIMA = "annual_maxima"


class IncompleteYearPolicy(StrEnum):
    """Explicit fate of water years below the declared completeness rule."""

    EXCLUDE = "exclude"
    INCLUDE = "include"


class ExtractionRecipe(EntityModel):
    """Caller-declared rules for one annual maxima extraction.

    Every rule is required: the engine never defaults a water year
    convention, a completeness threshold, or an incomplete-year policy.
    """

    kind: ExtractionKind
    water_year_start_month: int
    minimum_observations_per_year: int
    incomplete_policy: IncompleteYearPolicy

    @field_validator("water_year_start_month")
    @classmethod
    def _require_month(cls, value: int) -> int:
        """Reject a water year start that is not a calendar month."""
        if not 1 <= value <= 12:
            raise ValueError("water_year_start_month must be between 1 and 12")
        return value

    @field_validator("minimum_observations_per_year")
    @classmethod
    def _require_positive_threshold(cls, value: int) -> int:
        """Reject a completeness threshold that cannot be satisfied."""
        if value < 1:
            raise ValueError("minimum_observations_per_year must be at least 1")
        return value


class AnnualMaximaEntry(EntityModel):
    """One extracted annual maximum with its completeness evidence."""

    water_year_label: int
    timestamp: datetime
    value: CanonicalQuantity
    observation_count: int
    is_complete: bool

    @field_validator("timestamp")
    @classmethod
    def _require_timezone(cls, value: datetime) -> datetime:
        """Reject a naive maximum timestamp; the timeline policy applies."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("annual maxima timestamps must be timezone-aware")
        return value

    @field_validator("value")
    @classmethod
    def _require_intensity_kind(cls, value: CanonicalQuantity) -> CanonicalQuantity:
        """Require the rainfall intensity kind for an extracted maximum."""
        if value.quantity is not QuantityKind.RAINFALL_INTENSITY:
            raise ValueError(
                "annual maxima values must carry the rainfall_intensity kind"
            )
        return value

    @field_validator("observation_count")
    @classmethod
    def _require_non_negative_count(cls, value: int) -> int:
        """Reject a negative observation count."""
        if value < 0:
            raise ValueError("observation_count must be non-negative")
        return value


class AnnualMaximaResult(EntityModel):
    """Immutable outcome of one annual maxima extraction with provenance."""

    result_id: str
    name: str | None = None
    timezone: str
    source_series_id: str
    recipe: ExtractionRecipe
    entries: tuple[AnnualMaximaEntry, ...]
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @field_validator("result_id", "timezone", "source_series_id")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject incomplete result identity, timezone, or source reference."""
        if not value:
            raise ValueError("annual maxima result identity text must not be empty")
        return value

    @field_validator("name")
    @classmethod
    def _reject_empty_optional_text(cls, value: str | None) -> str | None:
        """Do not encode an absent name as an empty string."""
        if value == "":
            raise ValueError("optional result text must be omitted or non-empty")
        return value

    @field_validator("entries")
    @classmethod
    def _require_ordered_entries(
        cls, value: tuple[AnnualMaximaEntry, ...]
    ) -> tuple[AnnualMaximaEntry, ...]:
        """Require strictly increasing water year labels without repeats."""
        labels = [entry.water_year_label for entry in value]
        if any(later <= earlier for earlier, later in pairwise(labels)):
            raise ValueError(
                "annual maxima entries must be ordered by strictly "
                "increasing water year labels"
            )
        return value

    @model_validator(mode="after")
    def _validate_provenance(self) -> AnnualMaximaResult:
        """Enforce graph membership for the result identity."""
        generated = []
        if not self.provenance.contains_node(self.result_id):
            generated.append(
                entity_node_diagnostic(
                    entity_id=self.result_id, label="annual maxima result"
                )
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
        """Whether the result has no fatal structural diagnostic."""
        return not self.diagnostics.has_fatal


__all__ = [
    "AnnualMaximaEntry",
    "AnnualMaximaResult",
    "ExtractionKind",
    "ExtractionRecipe",
    "IncompleteYearPolicy",
]
