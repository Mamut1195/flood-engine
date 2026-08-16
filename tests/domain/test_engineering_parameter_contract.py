"""M1-T02 contract tests for EngineeringParameter traceability.

Expectations are structural: origin-dependent graph rules, explicit adoption
requirements, and deterministic upstream tracing. No scientific value
participates.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from flood_engine.domain import EngineeringParameter
from flood_engine.provenance import (
    Origin,
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
    SourceReference,
)
from flood_engine.units import CanonicalQuantity, QuantityKind


def _reference() -> SourceReference:
    return SourceReference(
        reference_id="reference-parameter",
        citation="Synthetic in-memory parameter reference.",
    )


def _length_value() -> CanonicalQuantity:
    return CanonicalQuantity(value_si=2.5, quantity=QuantityKind.LENGTH)


def _node(
    node_id: str,
    kind: ProvenanceNodeKind,
    origin: Origin,
    reference_ids: tuple[str, ...] = (),
) -> ProvenanceNode:
    return ProvenanceNode(
        node_id=node_id, kind=kind, origin=origin, reference_ids=reference_ids
    )


def _observed_graph() -> ProvenanceGraph:
    return ProvenanceGraph(
        nodes=(
            _node("param-1", ProvenanceNodeKind.ENGINEERING_PARAMETER, Origin.OBSERVED),
        )
    )


def _derived_graph() -> ProvenanceGraph:
    reference = _reference()
    return ProvenanceGraph(
        references=(reference,),
        nodes=(
            _node(
                "source-ref",
                ProvenanceNodeKind.SOURCE_REFERENCE,
                Origin.OBSERVED,
                (reference.reference_id,),
            ),
            _node(
                "invocation",
                ProvenanceNodeKind.METHOD_INVOCATION,
                Origin.DERIVED,
                (reference.reference_id,),
            ),
            _node(
                "param-1",
                ProvenanceNodeKind.ENGINEERING_PARAMETER,
                Origin.DERIVED,
                (reference.reference_id,),
            ),
        ),
        edges=(
            ProvenanceEdge(upstream_id="source-ref", downstream_id="invocation"),
            ProvenanceEdge(upstream_id="invocation", downstream_id="param-1"),
        ),
    )


def test_m1t02_observed_root_parameter_is_valid() -> None:
    """A root origin needs no upstream edge and produces no diagnostics."""
    parameter = EngineeringParameter(
        parameter_id="param-1",
        name="Synthetic observed parameter",
        kind=QuantityKind.LENGTH,
        value=_length_value(),
        origin=Origin.OBSERVED,
        provenance=_observed_graph(),
    )

    assert parameter.is_valid
    assert parameter.diagnostics.items == ()
    assert parameter.trace == ()


def test_m1t02_derived_parameter_traces_source_through_derivation() -> None:
    """A produced parameter exposes the complete upstream closure."""
    parameter = EngineeringParameter(
        parameter_id="param-1",
        name="Synthetic derived parameter",
        kind=QuantityKind.LENGTH,
        value=_length_value(),
        origin=Origin.DERIVED,
        method_id="foundation.synthetic_method",
        provenance=_derived_graph(),
    )

    assert parameter.is_valid
    assert parameter.trace == ("source-ref", "invocation")


def test_m1t02_derived_parameter_without_upstream_is_fatal() -> None:
    """A produced parameter must be connected to what produced it."""
    parameter = EngineeringParameter(
        parameter_id="param-1",
        name="Synthetic disconnected parameter",
        kind=QuantityKind.LENGTH,
        value=_length_value(),
        origin=Origin.DERIVED,
        provenance=_observed_graph(),
    )

    assert not parameter.is_valid
    fatal = parameter.diagnostics.fatal_diagnostics[0]
    assert "no upstream provenance edge" in fatal.message


def test_m1t02_user_adoption_requires_decision_and_adopter() -> None:
    """Adoption without decision or adopter is blocked explicitly."""
    incomplete = EngineeringParameter(
        parameter_id="param-1",
        name="Synthetic adopted parameter",
        kind=QuantityKind.LENGTH,
        value=_length_value(),
        origin=Origin.USER_ADOPTED,
        provenance=_observed_graph(),
    )

    assert not incomplete.is_valid
    messages = [d.message for d in incomplete.diagnostics.items]
    assert any("explicit decision" in message for message in messages)
    assert any("lacks an adopter" in message for message in messages)

    adopted = EngineeringParameter(
        parameter_id="param-1",
        name="Synthetic adopted parameter",
        kind=QuantityKind.LENGTH,
        value=_length_value(),
        origin=Origin.USER_ADOPTED,
        decision_id="decision-1",
        adopted_by="engineer@example.org",
        provenance=_observed_graph(),
    )

    assert adopted.is_valid


def test_m1t02_value_kind_mismatch_is_rejected() -> None:
    """The recorded value must match the declared quantity kind."""
    with pytest.raises(ValidationError, match="quantity kind"):
        EngineeringParameter(
            parameter_id="param-1",
            name="Synthetic mismatched parameter",
            kind=QuantityKind.LENGTH,
            value=CanonicalQuantity(value_si=1.0, quantity=QuantityKind.DURATION),
            origin=Origin.OBSERVED,
            provenance=_observed_graph(),
        )


def test_m1t02_parameter_must_exist_in_its_graph() -> None:
    """A parameter absent from the graph is a fatal provenance gap."""
    parameter = EngineeringParameter(
        parameter_id="param-missing",
        name="Synthetic missing-node parameter",
        kind=QuantityKind.LENGTH,
        value=_length_value(),
        origin=Origin.OBSERVED,
        provenance=_observed_graph(),
    )

    assert not parameter.is_valid
    first = parameter.diagnostics.items[0]
    assert "absent from its provenance graph" in first.message


def test_m1t02_parameter_state_is_deeply_immutable() -> None:
    """Frozen models and tuples block surface and nested mutation."""
    parameter = EngineeringParameter(
        parameter_id="param-1",
        name="Synthetic observed parameter",
        kind=QuantityKind.LENGTH,
        value=_length_value(),
        origin=Origin.OBSERVED,
        provenance=_observed_graph(),
    )

    with pytest.raises(ValidationError, match="frozen"):
        parameter.origin = Origin.ASSUMED
    with pytest.raises(ValidationError, match="frozen"):
        parameter.provenance.nodes = ()


def test_m1t02_upstream_of_unknown_node_is_empty() -> None:
    """Tracing an absent identity returns an empty closure, not a guess."""
    assert _derived_graph().upstream_of("not-a-node") == ()
