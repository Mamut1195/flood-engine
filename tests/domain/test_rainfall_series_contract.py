"""M2-T01 contract tests for the raw RainfallSeries entity.

Expectations are structural: raw tolerance of duplicates/disorder/negative
and absent values, timezone and kind rules, provenance membership, JSON
round-trips, and immutability. No scientific value participates.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from flood_engine.domain import RainfallSeries
from flood_engine.provenance import (
    Origin,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
)
from flood_engine.units import CanonicalQuantity, QuantityKind

T0 = datetime(2026, 8, 19, 0, 0, tzinfo=UTC)
HOUR = timedelta(hours=1)


def _graph(node_id: str) -> ProvenanceGraph:
    return ProvenanceGraph(
        nodes=(
            ProvenanceNode(
                node_id=node_id,
                kind=ProvenanceNodeKind.OBSERVATION,
                origin=Origin.OBSERVED,
            ),
        )
    )


def _intensity(value: float) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=value, quantity=QuantityKind.RAINFALL_INTENSITY)


def _duration(seconds: float) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=seconds, quantity=QuantityKind.DURATION)


def _clean_series(
    *,
    series_id: str = "series-1",
    count: int = 4,
    nominal_step: CanonicalQuantity | None = None,
) -> RainfallSeries:
    return RainfallSeries(
        series_id=series_id,
        timezone="UTC",
        timestamps=tuple(T0 + index * HOUR for index in range(count)),
        values=tuple(_intensity(1.0e-6 * (index + 1)) for index in range(count)),
        nominal_step=nominal_step or _duration(3600.0),
        provenance=_graph(series_id),
    )


def test_m2t01_clean_series_is_valid_without_diagnostics() -> None:
    """A complete raw series with its provenance node carries no diagnostic."""
    series = _clean_series()

    assert series.is_valid
    assert series.diagnostics.items == ()


def test_m2t01_raw_series_tolerates_duplicates_disorder_and_negatives() -> None:
    """Raw quality findings are QC material, not construction errors."""
    timestamps = (T0, T0, T0 + HOUR, T0 + 2 * HOUR)
    values = (_intensity(1.0e-6), _intensity(-2.0e-6), None, _intensity(3.0e-6))

    series = RainfallSeries(
        series_id="series-raw",
        timezone="UTC",
        timestamps=timestamps,
        values=values,
        nominal_step=_duration(3600.0),
        provenance=_graph("series-raw"),
    )

    assert series.is_valid
    assert series.diagnostics.items == ()
    assert series.timestamps == timestamps
    assert series.values == values


def test_m2t01_series_identity_and_metadata_rules() -> None:
    """Identity text is required; optional text is omitted or non-empty."""
    with pytest.raises(ValidationError, match="identity text"):
        RainfallSeries(
            series_id="",
            timezone="UTC",
            timestamps=(T0,),
            values=(_intensity(1.0e-6),),
            provenance=_graph("series-1"),
        )

    with pytest.raises(ValidationError, match="must not be empty"):
        RainfallSeries(
            series_id="series-1",
            timezone="",
            timestamps=(T0,),
            values=(_intensity(1.0e-6),),
            provenance=_graph("series-1"),
        )

    with pytest.raises(ValidationError, match="omitted or non-empty"):
        RainfallSeries(
            series_id="series-1",
            name="",
            timezone="UTC",
            timestamps=(T0,),
            values=(_intensity(1.0e-6),),
            provenance=_graph("series-1"),
        )


def test_m2t01_naive_timestamps_are_rejected() -> None:
    """The timezone policy of DATA_MODEL §24 applies to raw series too."""
    with pytest.raises(ValidationError, match="timezone-aware"):
        RainfallSeries(
            series_id="series-1",
            timezone="UTC",
            timestamps=(datetime(2026, 8, 19, 0, 0),),
            values=(_intensity(1.0e-6),),
            provenance=_graph("series-1"),
        )


def test_m2t01_value_kind_and_length_rules() -> None:
    """Values must carry the rainfall intensity kind and match the timeline."""
    with pytest.raises(ValidationError, match="rainfall_intensity kind"):
        RainfallSeries(
            series_id="series-1",
            timezone="UTC",
            timestamps=(T0,),
            values=(CanonicalQuantity(value_si=1.0, quantity=QuantityKind.LENGTH),),
            provenance=_graph("series-1"),
        )

    with pytest.raises(ValidationError, match="same length"):
        RainfallSeries(
            series_id="series-1",
            timezone="UTC",
            timestamps=(T0, T0 + HOUR),
            values=(_intensity(1.0e-6),),
            provenance=_graph("series-1"),
        )


def test_m2t01_nominal_step_kind_and_positivity_rules() -> None:
    """A declared nominal step must be a positive duration."""
    with pytest.raises(ValidationError, match="duration quantity kind"):
        RainfallSeries(
            series_id="series-1",
            timezone="UTC",
            timestamps=(T0,),
            values=(_intensity(1.0e-6),),
            nominal_step=_intensity(1.0e-6),
            provenance=_graph("series-1"),
        )

    with pytest.raises(ValidationError, match="positive duration"):
        RainfallSeries(
            series_id="series-1",
            timezone="UTC",
            timestamps=(T0,),
            values=(_intensity(1.0e-6),),
            nominal_step=_duration(0.0),
            provenance=_graph("series-1"),
        )


def test_m2t01_absent_provenance_node_is_fatal() -> None:
    """The entity pattern flags a series absent from its own graph."""
    gapped = RainfallSeries(
        series_id="series-missing",
        timezone="UTC",
        timestamps=(T0,),
        values=(_intensity(1.0e-6),),
        provenance=_graph("some-other-node"),
    )

    assert not gapped.is_valid
    assert "absent from its provenance graph" in gapped.diagnostics.items[0].message


def test_m2t01_series_json_round_trip_preserves_missingness() -> None:
    """Serialization preserves absent values and the declared nominal step."""
    series = RainfallSeries(
        series_id="series-rt",
        timezone="UTC",
        timestamps=(T0, T0 + HOUR),
        values=(None, _intensity(2.0e-6)),
        nominal_step=_duration(3600.0),
        provenance=_graph("series-rt"),
    )

    restored = RainfallSeries.model_validate_json(series.model_dump_json())

    assert restored == series
    assert restored.values[0] is None


def test_m2t01_series_is_immutable() -> None:
    """A raw series cannot be mutated in place; QC must not edit it."""
    series = _clean_series()

    with pytest.raises(ValidationError, match="frozen"):
        series.name = "mutated"
