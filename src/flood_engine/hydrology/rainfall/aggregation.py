"""Deterministic temporal aggregation of clean rainfall series (M2-T01 §4).

Aggregation resamples a uniform raw series to a coarser step that is an
integer multiple of the declared nominal step, using the arithmetic window
mean of the intensities. The operation is invariant-preserving arithmetic,
not an adopted hydrologic formulation. A dirty source is rejected instead of
cleaned: nothing is deleted, filled, or extrapolated.
"""

from __future__ import annotations

from flood_engine.domain import RainfallSeries
from flood_engine.provenance import (
    Origin,
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
)
from flood_engine.units import CanonicalQuantity, QuantityKind

from .qc import check_rainfall_series


def aggregate_rainfall_series(
    series: RainfallSeries,
    *,
    target_step: CanonicalQuantity,
    new_series_id: str,
    name: str | None = None,
    label: str | None = None,
) -> RainfallSeries:
    """Return a derived series aggregated to ``target_step`` with provenance.

    The source must be valid, QC-clean (no error/warning finding), uniform,
    and exactly divisible into whole windows; otherwise ``ValueError`` is
    raised. The result graph extends the source graph with one derived node
    and one edge from the source series identity.
    """
    if not series.is_valid:
        raise ValueError("source rainfall series has a fatal provenance diagnostic")
    report = check_rainfall_series(series)
    if not report.is_clean:
        raise ValueError(
            "source rainfall series must be QC-clean before aggregation; "
            "findings are never corrected silently"
        )
    if series.nominal_step is None:
        raise ValueError("source rainfall series must declare a nominal step")
    if not new_series_id:
        raise ValueError("aggregated rainfall series identity must not be empty")
    if target_step.quantity is not QuantityKind.DURATION:
        raise ValueError("target_step must carry the duration quantity kind")
    if target_step.value_si <= 0:
        raise ValueError("target_step must be a positive duration")

    nominal_seconds = series.nominal_step.value_si
    ratio = target_step.value_si / nominal_seconds
    if ratio != int(ratio) or int(ratio) < 2:
        raise ValueError(
            "target_step must be an integer multiple (>= 2) of the nominal step"
        )
    window = int(ratio)

    observation_count = len(series.timestamps)
    if observation_count % window != 0:
        raise ValueError(
            "series length must be divisible by the aggregation window; "
            "partial windows are never truncated or invented"
        )

    aggregated_values: list[CanonicalQuantity] = []
    for start in range(0, observation_count, window):
        window_magnitudes: list[float] = []
        for value in series.values[start : start + window]:
            if value is None:
                raise ValueError("QC-clean series cannot contain missing values")
            window_magnitudes.append(value.value_si)
        aggregated_values.append(
            CanonicalQuantity(
                value_si=sum(window_magnitudes) / window,
                quantity=QuantityKind.RAINFALL_INTENSITY,
            )
        )

    aggregated_timestamps = tuple(
        series.timestamps[start] for start in range(0, observation_count, window)
    )

    derived_graph = ProvenanceGraph(
        references=series.provenance.references,
        nodes=(
            *series.provenance.nodes,
            ProvenanceNode(
                node_id=new_series_id,
                kind=ProvenanceNodeKind.DERIVED_DATASET,
                origin=Origin.DERIVED,
                label=label,
            ),
        ),
        edges=(
            *series.provenance.edges,
            ProvenanceEdge(
                upstream_id=series.series_id,
                downstream_id=new_series_id,
            ),
        ),
    )

    return RainfallSeries(
        series_id=new_series_id,
        name=name,
        timezone=series.timezone,
        timestamps=aggregated_timestamps,
        values=tuple(aggregated_values),
        nominal_step=target_step,
        spatial_support=series.spatial_support,
        provenance=derived_graph,
    )


__all__ = ["aggregate_rainfall_series"]
