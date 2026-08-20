"""Deterministic annual maxima extraction (M2-T02 spec §3).

The extractor groups the non-absent observations of a raw rainfall series by
caller-declared water years and keeps one maximum per year. Incomplete years
follow the declared policy; years whose values are all absent never produce
an entry because a maximum is never invented. The persisted recipe and the
derived provenance edge make the extraction reproducible and traceable.
"""

from __future__ import annotations

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.domain import (
    AnnualMaximaEntry,
    AnnualMaximaResult,
    ExtractionRecipe,
    IncompleteYearPolicy,
    RainfallSeries,
)
from flood_engine.provenance import (
    Origin,
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
)
from flood_engine.units import CanonicalQuantity


def water_year_label(year: int, month: int, start_month: int) -> int:
    """Return the water year label for a timestamp (spec §2 convention).

    The label is the year in which the water year period starts, so a start
    month of one reproduces calendar years.
    """
    return year if month >= start_month else year - 1


def extract_annual_maxima(
    series: RainfallSeries,
    *,
    recipe: ExtractionRecipe,
    result_id: str,
    name: str | None = None,
    label: str | None = None,
) -> AnnualMaximaResult:
    """Return the immutable annual maxima result for one raw series.

    The source must have valid provenance; quality findings on the raw series
    do not block extraction because the extractor never corrects values.
    """
    if not series.is_valid:
        raise ValueError("source rainfall series has a fatal provenance diagnostic")
    if not result_id:
        raise ValueError("annual maxima result identity must not be empty")

    start_month = recipe.water_year_start_month
    minimum = recipe.minimum_observations_per_year

    grouped: dict[int, list[tuple[int, CanonicalQuantity]]] = {}
    observation_counts: dict[int, int] = {}
    for index, (timestamp, observation) in enumerate(
        zip(series.timestamps, series.values, strict=True)
    ):
        year_label = water_year_label(timestamp.year, timestamp.month, start_month)
        observation_counts[year_label] = observation_counts.get(year_label, 0) + 1
        if observation is None:
            continue
        grouped.setdefault(year_label, []).append((index, observation))

    entries: list[AnnualMaximaEntry] = []
    excluded_labels: list[int] = []
    empty_labels: list[int] = []
    for year_label in sorted(observation_counts):
        count = observation_counts[year_label]
        candidates = grouped.get(year_label, [])
        if not candidates:
            empty_labels.append(year_label)
            continue

        is_complete = count >= minimum
        if not is_complete and recipe.incomplete_policy is IncompleteYearPolicy.EXCLUDE:
            excluded_labels.append(year_label)
            continue

        best_index, best_quantity = candidates[0]
        for index, quantity in candidates[1:]:
            if quantity.value_si > best_quantity.value_si:
                best_index, best_quantity = index, quantity

        entries.append(
            AnnualMaximaEntry(
                water_year_label=year_label,
                timestamp=series.timestamps[best_index],
                value=best_quantity,
                observation_count=count,
                is_complete=is_complete,
            )
        )

    diagnostics: list[Diagnostic] = []
    if excluded_labels:
        diagnostics.append(
            _extraction_diagnostic(
                severity=Severity.WARNING,
                message=(
                    f"{len(excluded_labels)} incomplete water year(s) excluded "
                    f"by recipe: {_format_labels(excluded_labels)}"
                ),
                remediation=(
                    "lower minimum_observations_per_year or adopt the include "
                    "policy if partial years are acceptable"
                ),
                entity_id=result_id,
            )
        )
    if empty_labels:
        diagnostics.append(
            _extraction_diagnostic(
                severity=Severity.WARNING,
                message=(
                    f"{len(empty_labels)} water year(s) have no usable value "
                    f"and produced no maximum: {_format_labels(empty_labels)}"
                ),
                remediation="review the missing observations in the source series",
                entity_id=result_id,
            )
        )
    if not entries:
        diagnostics.append(
            _extraction_diagnostic(
                severity=Severity.WARNING,
                message="annual maxima extraction produced no entry",
                remediation="verify the source series values and the recipe",
                entity_id=result_id,
            )
        )

    derived_graph = ProvenanceGraph(
        references=series.provenance.references,
        nodes=(
            *series.provenance.nodes,
            ProvenanceNode(
                node_id=result_id,
                kind=ProvenanceNodeKind.DERIVED_DATASET,
                origin=Origin.DERIVED,
                label=label,
            ),
        ),
        edges=(
            *series.provenance.edges,
            ProvenanceEdge(
                upstream_id=series.series_id,
                downstream_id=result_id,
            ),
        ),
    )

    return AnnualMaximaResult(
        result_id=result_id,
        name=name,
        timezone=series.timezone,
        source_series_id=series.series_id,
        recipe=recipe,
        entries=tuple(entries),
        provenance=derived_graph,
        diagnostics=DiagnosticCollection(diagnostics=tuple(diagnostics)),
    )


def _extraction_diagnostic(
    *, severity: Severity, message: str, remediation: str, entity_id: str
) -> Diagnostic:
    """Create one bounded boundary diagnostic for an extraction outcome."""
    return Diagnostic(
        code=FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT,
        severity=severity,
        message=message,
        remediation=remediation,
        entity_id=entity_id,
    )


def _format_labels(labels: list[int]) -> str:
    """Render water year labels deterministically for diagnostic text."""
    return ", ".join(str(label) for label in labels)


__all__ = ["extract_annual_maxima", "water_year_label"]
