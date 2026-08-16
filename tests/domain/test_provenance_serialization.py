"""M1-T02 serialization round-trip tests for provenance and domain models.

Each model must survive a JSON round-trip unchanged; this is the M1-T02
serialization acceptance for provenance, decisions, and parameters.
"""

from __future__ import annotations

from datetime import UTC, datetime

from flood_engine.domain import EngineeringDecision, EngineeringParameter
from flood_engine.provenance import (
    Origin,
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
    SourceReference,
)
from flood_engine.units import CanonicalQuantity, QuantityKind


def test_m1t02_source_reference_round_trip() -> None:
    """Reference identity and optional metadata survive JSON serialization."""
    model = SourceReference(
        reference_id="reference-roundtrip",
        citation="Synthetic round-trip citation.",
        clause="4.1",
        edition="2019",
        original_units="m",
    )

    assert SourceReference.model_validate_json(model.model_dump_json()) == model


def test_m1t02_provenance_graph_round_trip() -> None:
    """References, nodes, and edges survive JSON serialization."""
    reference = SourceReference(reference_id="reference-graph")
    model = ProvenanceGraph(
        references=(reference,),
        nodes=(
            ProvenanceNode(
                node_id="observation",
                kind=ProvenanceNodeKind.OBSERVATION,
                origin=Origin.OBSERVED,
                reference_ids=("reference-graph",),
            ),
            ProvenanceNode(
                node_id="parameter",
                kind=ProvenanceNodeKind.ENGINEERING_PARAMETER,
                origin=Origin.DERIVED,
                reference_ids=("reference-graph",),
            ),
        ),
        edges=(ProvenanceEdge(upstream_id="observation", downstream_id="parameter"),),
    )

    assert ProvenanceGraph.model_validate_json(model.model_dump_json()) == model


def _decision() -> EngineeringDecision:
    reference = SourceReference(reference_id="reference-decision")
    graph = ProvenanceGraph(
        references=(reference,),
        nodes=(
            ProvenanceNode(
                node_id="decision-1",
                kind=ProvenanceNodeKind.ENGINEERING_DECISION,
                origin=Origin.USER_ADOPTED,
                reference_ids=("reference-decision",),
            ),
        ),
    )
    return EngineeringDecision(
        decision_id="decision-1",
        question="Synthetic structural decision question?",
        alternatives=("option-a", "option-b"),
        selected="option-a",
        reason="Synthetic structural reason.",
        warnings_acknowledged=("synthetic warning",),
        author="engineer@example.org",
        timestamp=datetime(2026, 8, 15, 12, 0, tzinfo=UTC),
        origin=Origin.USER_ADOPTED,
        provenance=graph,
    )


def test_m1t02_engineering_decision_round_trip() -> None:
    """A valid decision survives JSON serialization unchanged."""
    model = _decision()

    assert EngineeringDecision.model_validate_json(model.model_dump_json()) == model


def test_m1t02_engineering_parameter_round_trip() -> None:
    """An adopted parameter with timestamp survives JSON serialization."""
    model = EngineeringParameter(
        parameter_id="param-1",
        name="Synthetic adopted parameter",
        kind=QuantityKind.LENGTH,
        value=CanonicalQuantity(value_si=2.5, quantity=QuantityKind.LENGTH),
        origin=Origin.USER_ADOPTED,
        decision_id="decision-1",
        adopted_by="engineer@example.org",
        adopted_at=datetime(2026, 8, 15, 12, 0, tzinfo=UTC),
        provenance=ProvenanceGraph(
            nodes=(
                ProvenanceNode(
                    node_id="param-1",
                    kind=ProvenanceNodeKind.ENGINEERING_PARAMETER,
                    origin=Origin.USER_ADOPTED,
                ),
            )
        ),
    )

    assert EngineeringParameter.model_validate_json(model.model_dump_json()) == model
