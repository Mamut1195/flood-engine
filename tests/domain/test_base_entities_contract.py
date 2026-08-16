"""M1-T05 contract tests for base entities (watershed/rainfall/hydrograph/scenario).

Expectations are structural: quantity-kind coherence, timeline rules,
missingness semantics, provenance membership, and JSON round-trips. No
scientific value participates.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from flood_engine.domain import (
    Hydrograph,
    Missingness,
    RainfallEvent,
    ResolvedScenario,
    Scenario,
    ScenarioOverride,
    Subbasin,
    Watershed,
)
from flood_engine.provenance import (
    Origin,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
)
from flood_engine.units import CanonicalQuantity, QuantityKind

T0 = datetime(2026, 8, 15, 12, 0, tzinfo=UTC)
STEP = timedelta(hours=1)


def _graph(node_id: str) -> ProvenanceGraph:
    return ProvenanceGraph(
        nodes=(
            ProvenanceNode(
                node_id=node_id,
                kind=ProvenanceNodeKind.DERIVED_DATASET,
                origin=Origin.DERIVED,
            ),
        )
    )


def _area(value: float = 1.42e6) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=value, quantity=QuantityKind.AREA)


def _length(value: float = 1200.0) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=value, quantity=QuantityKind.LENGTH)


def _intensity(value: float = 2.36e-5) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=value, quantity=QuantityKind.RAINFALL_INTENSITY)


def _discharge(value: float = 13.0) -> CanonicalQuantity:
    return CanonicalQuantity(value_si=value, quantity=QuantityKind.DISCHARGE)


def test_m1t05_missingness_vocabulary_is_closed() -> None:
    """The missingness states match DATA_MODEL §25."""
    assert tuple(state.value for state in Missingness) == (
        "missing",
        "not_applicable",
        "unknown",
        "not_measured",
        "masked",
    )


def test_m1t05_watershed_with_channel_length_is_valid() -> None:
    """Complete characteristics and graph membership produce no diagnostics."""
    watershed = Watershed(
        watershed_id="watershed-1",
        name="Synthetic watershed",
        area=_area(),
        main_channel_length=_length(),
        provenance=_graph("watershed-1"),
    )

    assert watershed.is_valid
    assert watershed.diagnostics.items == ()


def test_m1t05_watershed_missingness_rules() -> None:
    """An absent characteristic requires explicit missingness and no more."""
    absent_valid = Watershed(
        watershed_id="watershed-1",
        name="Synthetic watershed",
        area=_area(),
        missingness=Missingness.NOT_APPLICABLE,
        provenance=_graph("watershed-1"),
    )
    assert absent_valid.is_valid

    with pytest.raises(ValidationError, match="explicit missingness"):
        Watershed(
            watershed_id="watershed-1",
            name="Synthetic watershed",
            area=_area(),
            provenance=_graph("watershed-1"),
        )

    with pytest.raises(ValidationError, match="cannot also carry missingness"):
        Watershed(
            watershed_id="watershed-1",
            name="Synthetic watershed",
            area=_area(),
            main_channel_length=_length(),
            missingness=Missingness.MISSING,
            provenance=_graph("watershed-1"),
        )


def test_m1t05_watershed_kind_mismatch_and_graph_gap() -> None:
    """Wrong quantity kinds raise; an absent graph node is a fatal diagnostic."""
    with pytest.raises(ValidationError, match="area quantity kind"):
        Watershed(
            watershed_id="watershed-1",
            name="Synthetic watershed",
            area=CanonicalQuantity(value_si=1.0, quantity=QuantityKind.LENGTH),
            missingness=Missingness.NOT_APPLICABLE,
            provenance=_graph("watershed-1"),
        )

    gapped = Watershed(
        watershed_id="watershed-missing",
        name="Synthetic watershed",
        area=_area(),
        missingness=Missingness.NOT_APPLICABLE,
        provenance=_graph("some-other-node"),
    )
    assert not gapped.is_valid
    assert "absent from its provenance graph" in gapped.diagnostics.items[0].message


def test_m1t05_subbasin_requires_parent_and_area_kind() -> None:
    """A subbasin references its watershed and validates its area kind."""
    subbasin = Subbasin(
        subbasin_id="subbasin-1",
        watershed_id="watershed-1",
        name="Synthetic subbasin",
        area=_area(3.1e5),
        provenance=_graph("subbasin-1"),
    )
    assert subbasin.is_valid

    with pytest.raises(ValidationError, match="area quantity kind"):
        Subbasin(
            subbasin_id="subbasin-1",
            watershed_id="watershed-1",
            name="Synthetic subbasin",
            area=CanonicalQuantity(value_si=1.0, quantity=QuantityKind.DURATION),
            provenance=_graph("subbasin-1"),
        )


def test_m1t05_rainfall_event_valid_uniform_series() -> None:
    """A uniform tz-aware series with matching lengths is valid."""
    event = RainfallEvent(
        event_id="event-1",
        timestamps=(T0, T0 + STEP, T0 + 2 * STEP),
        intensities=(_intensity(), _intensity(3.0e-5), _intensity(1.0e-5)),
        timezone="America/Guayaquil",
        provenance=_graph("event-1"),
    )

    assert event.is_valid
    assert event.diagnostics.items == ()


@pytest.mark.parametrize(
    ("timestamps", "intensities", "match"),
    [
        (
            (T0, T0 - STEP),
            (_intensity(), _intensity()),
            "strictly increasing",
        ),
        (
            (T0.replace(tzinfo=None), T0),
            (_intensity(), _intensity()),
            "timezone-aware",
        ),
        (
            (T0, T0 + STEP),
            (_intensity(),),
            "same length",
        ),
        (
            (T0, T0 + STEP, T0 + 3 * STEP),
            (_intensity(), _intensity(), _intensity()),
            "uniform timestep",
        ),
        (
            (T0,),
            (
                CanonicalQuantity(
                    value_si=-1.0, quantity=QuantityKind.RAINFALL_INTENSITY
                ),
            ),
            "non-negative",
        ),
        (
            (T0,),
            (CanonicalQuantity(value_si=1.0, quantity=QuantityKind.LENGTH),),
            "rainfall_intensity kind",
        ),
    ],
)
def test_m1t05_rainfall_event_rejects_invalid_series(
    timestamps: tuple[datetime, ...],
    intensities: tuple[CanonicalQuantity, ...],
    match: str,
) -> None:
    """Invalid timelines and intensities fail loudly at construction."""
    with pytest.raises(ValidationError, match=match):
        RainfallEvent(
            event_id="event-1",
            timestamps=timestamps,
            intensities=intensities,
            timezone="America/Guayaquil",
            provenance=_graph("event-1"),
        )


def test_m1t05_hydrograph_flags_negative_discharge_as_warning() -> None:
    """Negative discharge is surfaced as a warning, never silently fixed."""
    clean = Hydrograph(
        hydrograph_id="hydrograph-1",
        timestamps=(T0, T0 + STEP),
        discharges=(_discharge(5.0), _discharge(13.0)),
        provenance=_graph("hydrograph-1"),
    )
    assert clean.is_valid
    assert clean.diagnostics.items == ()

    flagged = Hydrograph(
        hydrograph_id="hydrograph-2",
        timestamps=(T0, T0 + STEP),
        discharges=(_discharge(-0.5), _discharge(13.0)),
        provenance=_graph("hydrograph-2"),
    )
    assert flagged.is_valid
    warning = flagged.diagnostics.items[0]
    assert warning.severity.value == "warning"
    assert "negative discharge" in warning.message


def test_m1t05_scenario_override_rules() -> None:
    """Override paths are unique and numeric values are finite."""
    scenario = Scenario(
        scenario_id="scenario-1",
        name="Synthetic scenario",
        parent_id="scenario-base",
        overrides=(
            ScenarioOverride(path="rainfall.return_period", value=100),
            ScenarioOverride(path="losses.coefficient", value=0.9),
        ),
        provenance=_graph("scenario-1"),
    )
    assert scenario.is_valid

    with pytest.raises(ValidationError, match="unique"):
        Scenario(
            scenario_id="scenario-1",
            name="Synthetic scenario",
            overrides=(
                ScenarioOverride(path="losses.curve_number", value=82),
                ScenarioOverride(path="losses.curve_number", value=85),
            ),
            provenance=_graph("scenario-1"),
        )

    with pytest.raises(ValidationError, match="finite"):
        ScenarioOverride(path="losses.coefficient", value=float("inf"))


def test_m1t05_resolved_scenario_is_flat_unique_and_aware() -> None:
    """Resolved scenarios carry unique values and an aware timestamp."""
    resolved = ResolvedScenario(
        scenario_id="scenario-1",
        resolved_values=(ScenarioOverride(path="losses.curve_number", value=82),),
        resolved_at=T0,
    )
    assert resolved.resolved_values[0].value == 82

    with pytest.raises(ValidationError, match="unique"):
        ResolvedScenario(
            scenario_id="scenario-1",
            resolved_values=(
                ScenarioOverride(path="a", value=1),
                ScenarioOverride(path="a", value=2),
            ),
            resolved_at=T0,
        )

    with pytest.raises(ValidationError, match="timezone-aware"):
        ResolvedScenario(
            scenario_id="scenario-1",
            resolved_values=(),
            resolved_at=T0.replace(tzinfo=None),
        )


def test_m1t05_entities_round_trip_through_json() -> None:
    """Every entity survives its own JSON round-trip unchanged."""
    models = (
        Watershed(
            watershed_id="watershed-1",
            name="Synthetic watershed",
            area=_area(),
            missingness=Missingness.NOT_APPLICABLE,
            provenance=_graph("watershed-1"),
        ),
        RainfallEvent(
            event_id="event-1",
            timestamps=(T0, T0 + STEP),
            intensities=(_intensity(), _intensity()),
            timezone="America/Guayaquil",
            provenance=_graph("event-1"),
        ),
        Hydrograph(
            hydrograph_id="hydrograph-1",
            timestamps=(T0, T0 + STEP),
            discharges=(_discharge(), _discharge(9.0)),
            provenance=_graph("hydrograph-1"),
        ),
        Scenario(
            scenario_id="scenario-1",
            name="Synthetic scenario",
            provenance=_graph("scenario-1"),
        ),
        ResolvedScenario(
            scenario_id="scenario-1",
            resolved_values=(ScenarioOverride(path="a", value=1),),
            resolved_at=T0,
        ),
    )
    for model in models:
        restored = type(model).model_validate_json(model.model_dump_json())
        assert restored == model
