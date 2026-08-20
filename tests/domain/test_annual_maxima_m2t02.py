"""M2-T02 contract tests for annual maxima extraction.

Expected maxima are evident values of synthetic fixtures computed by hand;
no statistical claim participates. The suite covers calendar and water-year
grouping, boundary dates, completeness policies, all-missing years, tie
determinism, provenance, and recipe serialization.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from flood_engine.domain import (
    AnnualMaximaEntry,
    AnnualMaximaResult,
    ExtractionKind,
    ExtractionRecipe,
    IncompleteYearPolicy,
    RainfallSeries,
)
from flood_engine.hydrology.rainfall import (
    extract_annual_maxima,
    water_year_label,
)
from flood_engine.provenance import (
    Origin,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
)
from flood_engine.units import CanonicalQuantity, QuantityKind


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


def _series(
    records: tuple[tuple[datetime, CanonicalQuantity | None], ...],
    *,
    series_id: str = "series-extremes",
) -> RainfallSeries:
    return RainfallSeries(
        series_id=series_id,
        timezone="UTC",
        timestamps=tuple(timestamp for timestamp, _ in records),
        values=tuple(value for _, value in records),
        provenance=_graph(series_id),
    )


def _recipe(
    *,
    start_month: int = 1,
    minimum: int = 1,
    policy: IncompleteYearPolicy = IncompleteYearPolicy.EXCLUDE,
) -> ExtractionRecipe:
    return ExtractionRecipe(
        kind=ExtractionKind.ANNUAL_MAXIMA,
        water_year_start_month=start_month,
        minimum_observations_per_year=minimum,
        incomplete_policy=policy,
    )


def _entry(label: int) -> AnnualMaximaEntry:
    return AnnualMaximaEntry(
        water_year_label=label,
        timestamp=datetime(2024, 1, 1, tzinfo=UTC),
        value=_intensity(1.0e-6),
        observation_count=1,
        is_complete=True,
    )


def test_m2t02_calendar_annual_maxima_match_hand_computed_values() -> None:
    """Three calendar years yield their evident per-year maxima."""
    records = (
        (datetime(2024, 3, 1, tzinfo=UTC), _intensity(1.0e-6)),
        (datetime(2024, 7, 1, tzinfo=UTC), _intensity(5.0e-6)),
        (datetime(2025, 2, 1, tzinfo=UTC), _intensity(9.0e-6)),
        (datetime(2025, 8, 1, tzinfo=UTC), _intensity(2.0e-6)),
        (datetime(2026, 1, 1, tzinfo=UTC), _intensity(3.0e-6)),
    )

    result = extract_annual_maxima(
        _series(records),
        recipe=_recipe(),
        result_id="result-1",
    )

    assert tuple(entry.water_year_label for entry in result.entries) == (
        2024,
        2025,
        2026,
    )
    assert tuple(entry.value.value_si for entry in result.entries) == pytest.approx(
        [5.0e-6, 9.0e-6, 3.0e-6]
    )
    assert result.entries[0].timestamp == datetime(2024, 7, 1, tzinfo=UTC)
    assert all(entry.is_complete for entry in result.entries)
    assert result.diagnostics.items == ()
    assert result.is_valid


def test_m2t02_water_year_boundary_dates_fall_in_the_expected_label() -> None:
    """With an October start, Sep 30 and Oct 1 split the water year."""
    assert water_year_label(2025, 9, 10) == 2024
    assert water_year_label(2025, 10, 10) == 2025
    assert water_year_label(2026, 9, 10) == 2025
    assert water_year_label(2025, 1, 1) == 2025

    records = (
        (datetime(2025, 9, 30, tzinfo=UTC), _intensity(1.0e-6)),
        (datetime(2025, 10, 1, tzinfo=UTC), _intensity(2.0e-6)),
    )

    result = extract_annual_maxima(
        _series(records),
        recipe=_recipe(start_month=10),
        result_id="result-wy",
    )

    assert tuple(entry.water_year_label for entry in result.entries) == (2024, 2025)
    assert tuple(entry.value.value_si for entry in result.entries) == pytest.approx(
        [1.0e-6, 2.0e-6]
    )


def test_m2t02_incomplete_year_exclude_policy_reports_the_exclusion() -> None:
    """A year below the threshold is absent from entries and diagnosed."""
    records = (
        (datetime(2024, 1, 1, tzinfo=UTC), _intensity(1.0e-6)),
        (datetime(2024, 6, 1, tzinfo=UTC), _intensity(4.0e-6)),
        (datetime(2025, 6, 1, tzinfo=UTC), _intensity(7.0e-6)),
    )

    result = extract_annual_maxima(
        _series(records),
        recipe=_recipe(minimum=2, policy=IncompleteYearPolicy.EXCLUDE),
        result_id="result-exclude",
    )

    assert tuple(entry.water_year_label for entry in result.entries) == (2024,)
    assert result.entries[0].value.value_si == pytest.approx(4.0e-6)
    (finding,) = result.diagnostics.items
    assert "excluded" in finding.message
    assert "2025" in finding.message


def test_m2t02_incomplete_year_include_policy_flags_the_entry() -> None:
    """The include policy keeps the maximum and marks the year incomplete."""
    records = (
        (datetime(2024, 1, 1, tzinfo=UTC), _intensity(1.0e-6)),
        (datetime(2024, 6, 1, tzinfo=UTC), _intensity(4.0e-6)),
        (datetime(2025, 6, 1, tzinfo=UTC), _intensity(7.0e-6)),
    )

    result = extract_annual_maxima(
        _series(records),
        recipe=_recipe(minimum=2, policy=IncompleteYearPolicy.INCLUDE),
        result_id="result-include",
    )

    assert tuple(entry.water_year_label for entry in result.entries) == (2024, 2025)
    assert result.entries[1].is_complete is False
    assert result.entries[1].observation_count == 1
    assert result.diagnostics.items == ()


def test_m2t02_all_missing_year_produces_no_entry_but_is_diagnosed() -> None:
    """A year whose values are all absent never invents a maximum."""
    records = (
        (datetime(2024, 1, 1, tzinfo=UTC), _intensity(1.0e-6)),
        (datetime(2025, 1, 1, tzinfo=UTC), None),
        (datetime(2025, 2, 1, tzinfo=UTC), None),
    )

    result = extract_annual_maxima(
        _series(records),
        recipe=_recipe(minimum=1),
        result_id="result-empty",
    )

    assert tuple(entry.water_year_label for entry in result.entries) == (2024,)
    assert result.entries[0].observation_count == 1
    (finding,) = result.diagnostics.items
    assert "no usable value" in finding.message
    assert "2025" in finding.message


def test_m2t02_ties_resolve_to_the_first_supplied_timestamp() -> None:
    """Equal maxima keep the earliest observation deterministically."""
    records = (
        (datetime(2024, 2, 1, tzinfo=UTC), _intensity(3.0e-6)),
        (datetime(2024, 5, 1, tzinfo=UTC), _intensity(3.0e-6)),
    )

    result = extract_annual_maxima(
        _series(records),
        recipe=_recipe(),
        result_id="result-tie",
    )

    (entry,) = result.entries
    assert entry.timestamp == datetime(2024, 2, 1, tzinfo=UTC)


def test_m2t02_extraction_requires_valid_source_and_identity() -> None:
    """A fatal provenance gap or an empty identity blocks extraction."""
    broken = RainfallSeries(
        series_id="series-broken",
        timezone="UTC",
        timestamps=(datetime(2024, 1, 1, tzinfo=UTC),),
        values=(_intensity(1.0e-6),),
        provenance=_graph("some-other-node"),
    )

    with pytest.raises(ValueError, match="fatal provenance"):
        extract_annual_maxima(broken, recipe=_recipe(), result_id="result-1")

    with pytest.raises(ValueError, match="identity"):
        extract_annual_maxima(
            _series(((datetime(2024, 1, 1, tzinfo=UTC), _intensity(1.0e-6)),)),
            recipe=_recipe(),
            result_id="",
        )


def test_m2t02_result_records_derived_provenance_edge() -> None:
    """The result graph links the source series to the derived result."""
    result = extract_annual_maxima(
        _series(((datetime(2024, 1, 1, tzinfo=UTC), _intensity(1.0e-6)),)),
        recipe=_recipe(),
        result_id="result-prov",
        label="annual maxima",
    )

    graph = result.provenance
    assert graph.contains_node("series-extremes")
    assert graph.contains_node("result-prov")
    assert graph.node_kind("result-prov") is ProvenanceNodeKind.DERIVED_DATASET
    assert any(
        edge.upstream_id == "series-extremes" and edge.downstream_id == "result-prov"
        for edge in graph.edges
    )
    assert result.source_series_id == "series-extremes"
    assert result.timezone == "UTC"


def test_m2t02_recipe_rules_and_round_trip() -> None:
    """The recipe rejects undeclared-style inputs and serializes losslessly."""
    with pytest.raises(ValidationError, match="between 1 and 12"):
        _recipe(start_month=13)
    with pytest.raises(ValidationError, match="at least 1"):
        _recipe(minimum=0)

    recipe = _recipe(start_month=10, minimum=3, policy=IncompleteYearPolicy.INCLUDE)
    restored = ExtractionRecipe.model_validate_json(recipe.model_dump_json())
    assert restored == recipe
    assert recipe.kind is ExtractionKind.ANNUAL_MAXIMA


def test_m2t02_result_entries_must_be_strictly_ordered() -> None:
    """The result model itself rejects repeated or decreasing labels."""
    entry = _entry(2024)

    with pytest.raises(ValidationError, match="increasing water year labels"):
        AnnualMaximaResult(
            result_id="result-bad",
            timezone="UTC",
            source_series_id="series-extremes",
            recipe=_recipe(),
            entries=(entry, entry),
            provenance=_graph("result-bad"),
        )


def test_m2t02_result_is_immutable() -> None:
    """An extraction result cannot be mutated in place."""
    result = extract_annual_maxima(
        _series(((datetime(2024, 1, 1, tzinfo=UTC), _intensity(1.0e-6)),)),
        recipe=_recipe(),
        result_id="result-frozen",
    )

    with pytest.raises(ValidationError, match="frozen"):
        result.name = "mutated"
