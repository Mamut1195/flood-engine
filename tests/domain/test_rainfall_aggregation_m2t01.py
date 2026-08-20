"""M2-T01 contract tests for deterministic rainfall series aggregation.

Window means are exact hand-computed arithmetic over synthetic fixtures; no
scientific expected value participates. The tests also prove the provenance
edge from source to derived series and every rejection path.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from flood_engine.domain import RainfallSeries
from flood_engine.hydrology.rainfall import (
    aggregate_rainfall_series,
    check_rainfall_series,
)
from flood_engine.provenance import (
    Origin,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
    SourceReference,
)
from flood_engine.units import CanonicalQuantity, QuantityKind

T0 = datetime(2026, 8, 19, 0, 0, tzinfo=UTC)
HOUR = timedelta(hours=1)


def _graph(node_id: str) -> ProvenanceGraph:
    return ProvenanceGraph(
        references=(SourceReference(reference_id="station-1"),),
        nodes=(
            ProvenanceNode(
                node_id=node_id,
                kind=ProvenanceNodeKind.OBSERVATION,
                origin=Origin.OBSERVED,
                reference_ids=("station-1",),
            ),
        ),
    )


def _intensity(value: float) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=value, quantity=QuantityKind.RAINFALL_INTENSITY)


def _duration(seconds: float) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=seconds, quantity=QuantityKind.DURATION)


def _series(
    magnitudes: tuple[float, ...],
    *,
    nominal_seconds: float = 3600.0,
    series_id: str = "series-source",
    nominal_step: CanonicalQuantity | None = None,
    values: tuple[CanonicalQuantity | None, ...] | None = None,
    timestamps: tuple[datetime, ...] | None = None,
) -> RainfallSeries:
    count = len(magnitudes) if timestamps is None else len(timestamps)
    return RainfallSeries(
        series_id=series_id,
        timezone="UTC",
        timestamps=timestamps or tuple(T0 + index * HOUR for index in range(count)),
        values=values or tuple(_intensity(magnitude) for magnitude in magnitudes),
        nominal_step=nominal_step or _duration(nominal_seconds),
        provenance=_graph(series_id),
    )


def test_m2t01_aggregation_computes_exact_window_means() -> None:
    """Six hourly values aggregated to 3h yield the two hand-computed means."""
    series = _series((1.0e-6, 2.0e-6, 3.0e-6, 4.0e-6, 5.0e-6, 6.0e-6))

    derived = aggregate_rainfall_series(
        series,
        target_step=_duration(10800.0),
        new_series_id="series-3h",
        name="Synthetic 3h series",
        label="3h aggregation",
    )

    assert tuple(value.value_si for value in derived.values) == pytest.approx(
        [2.0e-6, 5.0e-6]
    )
    assert derived.timestamps == (T0, T0 + 3 * HOUR)
    assert derived.nominal_step == _duration(10800.0)
    assert derived.timezone == "UTC"
    assert derived.name == "Synthetic 3h series"


def test_m2t01_aggregation_records_derived_provenance_edge() -> None:
    """The derived graph extends the source graph with one node and one edge."""
    series = _series((1.0e-6, 2.0e-6, 3.0e-6, 4.0e-6))

    derived = aggregate_rainfall_series(
        series,
        target_step=_duration(7200.0),
        new_series_id="series-2h",
    )

    graph = derived.provenance
    assert graph.contains_node("series-source")
    assert graph.contains_node("series-2h")
    assert graph.node_kind("series-2h") is ProvenanceNodeKind.DERIVED_DATASET
    assert any(
        edge.upstream_id == "series-source" and edge.downstream_id == "series-2h"
        for edge in graph.edges
    )
    assert graph.reference_ids == ("station-1",)
    assert derived.is_valid
    assert derived.diagnostics.items == ()
    assert check_rainfall_series(derived).is_clean


def test_m2t01_aggregation_rejects_dirty_sources() -> None:
    """Missing, negative, and duplicate findings block aggregation."""
    missing = _series(
        (1.0e-6, 2.0e-6),
        values=(None, _intensity(2.0e-6)),
    )
    negative = _series((1.0e-6, -2.0e-6, 3.0e-6, 4.0e-6))
    duplicated = _series(
        (1.0e-6, 2.0e-6),
        timestamps=(T0, T0),
    )

    for dirty in (missing, negative, duplicated):
        with pytest.raises(ValueError, match="QC-clean"):
            aggregate_rainfall_series(
                dirty,
                target_step=_duration(7200.0),
                new_series_id="series-2h",
            )


def test_m2t01_aggregation_rejects_unusable_target_steps() -> None:
    """Non-integer, unit, and non-duration targets are rejected explicitly."""
    series = _series((1.0e-6, 2.0e-6, 3.0e-6, 4.0e-6))

    with pytest.raises(ValueError, match="integer multiple"):
        aggregate_rainfall_series(
            series,
            target_step=_duration(5400.0),
            new_series_id="series-x",
        )

    with pytest.raises(ValueError, match="integer multiple"):
        aggregate_rainfall_series(
            series,
            target_step=_duration(3600.0),
            new_series_id="series-x",
        )

    with pytest.raises(ValueError, match="duration quantity kind"):
        aggregate_rainfall_series(
            series,
            target_step=_intensity(1.0e-6),
            new_series_id="series-x",
        )

    with pytest.raises(ValueError, match="positive duration"):
        aggregate_rainfall_series(
            series,
            target_step=_duration(0.0),
            new_series_id="series-x",
        )


def test_m2t01_aggregation_rejects_partial_windows() -> None:
    """A length not divisible by the window is never truncated or padded."""
    series = _series((1.0e-6, 2.0e-6, 3.0e-6, 4.0e-6, 5.0e-6))

    with pytest.raises(ValueError, match="divisible"):
        aggregate_rainfall_series(
            series,
            target_step=_duration(7200.0),
            new_series_id="series-2h",
        )


def test_m2t01_aggregation_requires_declared_nominal_step() -> None:
    """A source without nominal step cannot be aggregated heuristically."""
    series = RainfallSeries(
        series_id="series-nostep",
        timezone="UTC",
        timestamps=(T0, T0 + HOUR),
        values=(_intensity(1.0e-6), _intensity(2.0e-6)),
        nominal_step=None,
        provenance=_graph("series-nostep"),
    )

    with pytest.raises(ValueError, match="nominal step"):
        aggregate_rainfall_series(
            series,
            target_step=_duration(7200.0),
            new_series_id="series-2h",
        )


def test_m2t01_aggregation_rejects_invalid_source_provenance() -> None:
    """A source absent from its own graph cannot feed a derived series."""
    broken = RainfallSeries(
        series_id="series-broken",
        timezone="UTC",
        timestamps=(T0, T0 + HOUR),
        values=(_intensity(1.0e-6), _intensity(2.0e-6)),
        nominal_step=_duration(3600.0),
        provenance=_graph("some-other-node"),
    )

    with pytest.raises(ValueError, match="fatal provenance"):
        aggregate_rainfall_series(
            broken,
            target_step=_duration(7200.0),
            new_series_id="series-2h",
        )
