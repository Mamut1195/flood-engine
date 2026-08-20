"""Raw rainfall observation series and its immutable QC report (M2-T01).

A ``RainfallSeries`` is raw boundary material: timezone-aware timestamps in
supplied order, intensity values that may be absent (``None``) or negative,
and an optional declared nominal recording step. Duplicates, disorder,
missing, and negative values are tolerated at construction and diagnosed by
the deterministic QC of M2-T01; nothing is deleted or corrected here. The
canonical uniform form remains ``RainfallEvent`` (M1-T05).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from flood_engine.diagnostics import DiagnosticCollection, Severity, merge_collections
from flood_engine.provenance import ProvenanceGraph
from flood_engine.units import CanonicalQuantity, QuantityKind

from .entity_base import EntityModel, entity_node_diagnostic


class RainfallSeries(EntityModel):
    """A raw intensity series preserved exactly as supplied by the boundary."""

    series_id: str
    name: str | None = None
    timezone: str
    timestamps: tuple[datetime, ...]
    values: tuple[CanonicalQuantity | None, ...]
    nominal_step: CanonicalQuantity | None = None
    spatial_support: str | None = None
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @field_validator("series_id", "timezone")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject incomplete series identity or timezone convention."""
        if not value:
            raise ValueError("rainfall series identity text must not be empty")
        return value

    @field_validator("name", "spatial_support")
    @classmethod
    def _reject_empty_optional_text(cls, value: str | None) -> str | None:
        """Do not encode absent metadata as an empty string."""
        if value == "":
            raise ValueError("optional series text must be omitted or non-empty")
        return value

    @field_validator("timestamps")
    @classmethod
    def _require_timeline(cls, value: tuple[datetime, ...]) -> tuple[datetime, ...]:
        """Require a non-empty tz-aware timeline; order issues are QC material."""
        if not value:
            raise ValueError("rainfall series requires at least one timestamp")
        for timestamp in value:
            if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                raise ValueError("rainfall series timestamps must be timezone-aware")
        return value

    @field_validator("values")
    @classmethod
    def _require_values(
        cls, value: tuple[CanonicalQuantity | None, ...]
    ) -> tuple[CanonicalQuantity | None, ...]:
        """Require the intensity kind; absence and negativity are QC material."""
        if not value:
            raise ValueError("rainfall series requires at least one value slot")
        for observation in value:
            if observation is not None and (
                observation.quantity is not QuantityKind.RAINFALL_INTENSITY
            ):
                raise ValueError(
                    "rainfall series values must carry the rainfall_intensity kind"
                )
        return value

    @field_validator("nominal_step")
    @classmethod
    def _require_nominal_step(
        cls, value: CanonicalQuantity | None
    ) -> CanonicalQuantity | None:
        """Require a declared positive duration when a nominal step is supplied."""
        if value is None:
            return None
        if value.quantity is not QuantityKind.DURATION:
            raise ValueError("nominal_step must carry the duration quantity kind")
        if value.value_si <= 0:
            raise ValueError("nominal_step must be a positive duration")
        return value

    @model_validator(mode="after")
    def _validate_series_and_provenance(self) -> RainfallSeries:
        """Enforce length coherence and graph membership; never run QC here."""
        if len(self.timestamps) != len(self.values):
            raise ValueError("timestamps and values must have the same length")

        generated = []
        if not self.provenance.contains_node(self.series_id):
            generated.append(
                entity_node_diagnostic(
                    entity_id=self.series_id, label="rainfall series"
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
        """Whether the series has no fatal structural diagnostic."""
        return not self.diagnostics.has_fatal


class RainfallQCReport(BaseModel):
    """Deterministic QC outcome for one raw rainfall series.

    The report counts findings and carries bounded diagnostics (one per
    finding category, naming the first offending index). It never mutates the
    inspected series: the frozen input remains byte-for-byte intact.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    series_id: str
    observation_count: int
    missing_count: int
    negative_count: int
    duplicate_timestamp_count: int
    out_of_order_count: int
    gap_count: int
    sub_step_count: int
    gaps_evaluated: bool
    is_monotonic: bool
    is_uniform: bool
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @field_validator("series_id")
    @classmethod
    def _require_series_id(cls, value: str) -> str:
        """Reject a report that cannot name the inspected series."""
        if not value:
            raise ValueError("QC report series_id must not be empty")
        return value

    @field_validator(
        "observation_count",
        "missing_count",
        "negative_count",
        "duplicate_timestamp_count",
        "out_of_order_count",
        "gap_count",
        "sub_step_count",
    )
    @classmethod
    def _require_non_negative_count(cls, value: int) -> int:
        """Reject negative counts; a QC report never hides magnitude."""
        if value < 0:
            raise ValueError("QC report counts must be non-negative")
        return value

    @property
    def has_errors(self) -> bool:
        """Whether the report contains any diagnostic of error severity."""
        return any(
            diagnostic.severity is Severity.ERROR
            for diagnostic in self.diagnostics.items
        )

    @property
    def is_clean(self) -> bool:
        """Whether the report carries no error and no warning diagnostic."""
        return not any(
            diagnostic.severity in (Severity.ERROR, Severity.WARNING)
            for diagnostic in self.diagnostics.items
        )


__all__ = ["RainfallQCReport", "RainfallSeries"]
