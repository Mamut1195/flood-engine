"""M2-T01 contract tests for deterministic rainfall series QC.

The fixtures exercise every finding category named by the ticket:
duplicate, missing, negative, and gap diagnostics, plus timezone policy and
report determinism. The QC never mutates the inspected series.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from flood_engine.diagnostics import Severity
from flood_engine.domain import RainfallSeries
from flood_engine.hydrology.rainfall import check_rainfall_series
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


_NOMINAL_STEP = _duration(3600.0)


def _series(
    *,
    timestamps: tuple[datetime, ...],
    values: tuple[CanonicalQuantity | None, ...],
    nominal_step: CanonicalQuantity | None = _NOMINAL_STEP,
    series_id: str = "series-qc",
) -> RainfallSeries:
    return RainfallSeries(
        series_id=series_id,
        timezone="UTC",
        timestamps=timestamps,
        values=values,
        nominal_step=nominal_step,
        provenance=_graph(series_id),
    )


def test_m2t01_clean_uniform_series_has_no_findings() -> None:
    """A uniform complete series produces a clean report without diagnostics."""
    series = _series(
        timestamps=tuple(T0 + index * HOUR for index in range(4)),
        values=tuple(_intensity(1.0e-6) for _ in range(4)),
    )

    report = check_rainfall_series(series)

    assert report.is_clean
    assert report.diagnostics.items == ()
    assert report.observation_count == 4
    assert report.is_monotonic
    assert report.is_uniform
    assert report.gaps_evaluated
    assert (
        report.missing_count
        == report.negative_count
        == report.duplicate_timestamp_count
        == report.out_of_order_count
        == report.gap_count
        == report.sub_step_count
        == 0
    )


def test_m2t01_duplicate_timestamps_are_errors() -> None:
    """The QA report identifies duplicate timestamps and counts extra copies."""
    series = _series(
        timestamps=(T0, T0, T0 + HOUR, T0 + 2 * HOUR),
        values=tuple(_intensity(1.0e-6) for _ in range(4)),
    )

    report = check_rainfall_series(series)

    assert report.duplicate_timestamp_count == 1
    assert not report.is_monotonic
    assert not report.is_uniform
    assert report.has_errors
    (finding,) = report.diagnostics.items
    assert finding.severity is Severity.ERROR
    assert "duplicate timestamp" in finding.message
    assert finding.entity_id == "series-qc"
    assert finding.field == "timestamps"


def test_m2t01_out_of_order_pairs_are_errors() -> None:
    """A decreasing pair is reported distinctly from duplication."""
    series = _series(
        timestamps=(T0, T0 + 2 * HOUR, T0 + HOUR),
        values=tuple(_intensity(1.0e-6) for _ in range(3)),
    )

    report = check_rainfall_series(series)

    assert report.out_of_order_count == 1
    assert report.duplicate_timestamp_count == 0
    assert report.has_errors
    assert any("out-of-order" in item.message for item in report.diagnostics.items)
    assert not report.gaps_evaluated
    assert report.gap_count == 0


def test_m2t01_missing_values_are_warnings_and_remain_in_place() -> None:
    """Missing observations are diagnosed, counted, and never deleted."""
    series = _series(
        timestamps=tuple(T0 + index * HOUR for index in range(4)),
        values=(_intensity(1.0e-6), None, _intensity(2.0e-6), None),
    )

    report = check_rainfall_series(series)

    assert report.missing_count == 2
    assert not report.is_clean
    assert not report.has_errors
    (finding,) = report.diagnostics.items
    assert finding.severity is Severity.WARNING
    assert "missing value" in finding.message
    assert series.values[1] is None
    assert series.values[3] is None


def test_m2t01_negative_intensities_are_warnings() -> None:
    """Negative raw intensities are surfaced, never corrected or hidden."""
    series = _series(
        timestamps=tuple(T0 + index * HOUR for index in range(3)),
        values=(_intensity(1.0e-6), _intensity(-5.0e-7), _intensity(2.0e-6)),
    )

    report = check_rainfall_series(series)

    assert report.negative_count == 1
    (finding,) = report.diagnostics.items
    assert finding.severity is Severity.WARNING
    assert "negative" in finding.message
    assert series.values[1] is not None
    assert series.values[1].value_si == pytest.approx(-5.0e-7)


def test_m2t01_gaps_are_detected_against_the_declared_nominal_step() -> None:
    """An interval larger than the nominal step is a counted gap warning."""
    series = _series(
        timestamps=(T0, T0 + HOUR, T0 + 4 * HOUR, T0 + 5 * HOUR),
        values=tuple(_intensity(1.0e-6) for _ in range(4)),
    )

    report = check_rainfall_series(series)

    assert report.gap_count == 1
    assert report.gaps_evaluated
    assert not report.is_uniform
    (finding,) = report.diagnostics.items
    assert finding.severity is Severity.WARNING
    assert "gap" in finding.message


def test_m2t01_sub_nominal_intervals_are_irregular() -> None:
    """An interval shorter than the nominal step breaks uniformity."""
    series = _series(
        timestamps=(T0, T0 + HOUR, T0 + HOUR + timedelta(minutes=30)),
        values=tuple(_intensity(1.0e-6) for _ in range(3)),
    )

    report = check_rainfall_series(series)

    assert report.sub_step_count == 1
    assert report.gap_count == 0
    assert not report.is_uniform
    assert any("shorter" in item.message for item in report.diagnostics.items)


def test_m2t01_absent_nominal_step_skips_gap_evaluation_with_info() -> None:
    """Without a declared step the QC reports info and never guesses gaps."""
    series = _series(
        timestamps=(T0, T0 + HOUR, T0 + 9 * HOUR),
        values=tuple(_intensity(1.0e-6) for _ in range(3)),
        nominal_step=None,
    )

    report = check_rainfall_series(series)

    assert not report.gaps_evaluated
    assert report.gap_count == 0
    assert report.is_monotonic
    assert not report.is_uniform
    assert report.is_clean
    (finding,) = report.diagnostics.items
    assert finding.severity is Severity.INFO
    assert "nominal step" in finding.message


def test_m2t01_naive_timestamps_never_reach_the_qc() -> None:
    """The timezone policy is enforced at construction, before any QC."""
    with pytest.raises(ValidationError, match="timezone-aware"):
        _series(
            timestamps=(datetime(2026, 8, 19, 0, 0),),
            values=(_intensity(1.0e-6),),
        )


def test_m2t01_qc_is_deterministic_and_does_not_touch_the_raw_series() -> None:
    """Repeated QC returns identical reports; the frozen input is intact."""
    series = _series(
        timestamps=(T0, T0, T0 + HOUR, T0 + 5 * HOUR),
        values=(_intensity(1.0e-6), None, _intensity(-1.0e-6), _intensity(2.0e-6)),
    )
    before = series.model_dump_json()

    first = check_rainfall_series(series)
    second = check_rainfall_series(series)

    assert first.model_dump() == second.model_dump()
    assert series.model_dump_json() == before
    assert first.duplicate_timestamp_count == 1
    assert first.missing_count == 1
    assert first.negative_count == 1
    # The duplicate breaks monotonicity, so gaps are not evaluated here.
    assert first.gap_count == 0
    assert len(first.diagnostics.items) == 3
