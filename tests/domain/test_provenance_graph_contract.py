"""V-05 contract tests for explicit in-memory provenance DAG validation."""

from __future__ import annotations

from flood_engine.domain import Origin
from flood_engine.provenance import (
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
    SourceReference,
)


def _node(
    node_id: str,
    *,
    reference_ids: tuple[str, ...] = (),
) -> ProvenanceNode:
    return ProvenanceNode(
        node_id=node_id,
        kind=ProvenanceNodeKind.OBSERVATION,
        origin=Origin.OBSERVED,
        reference_ids=reference_ids,
    )


def _reference(reference_id: str = "reference-contract") -> SourceReference:
    return SourceReference(
        reference_id=reference_id,
        citation="synthetic in-memory contract reference",
    )


def test_v05_duplicate_node_ids_are_fatal_and_not_repaired() -> None:
    """Duplicate node identities remain visible as a fatal graph diagnostic."""
    graph = ProvenanceGraph(nodes=(_node("duplicate"), _node("duplicate")))

    assert graph.is_valid is False
    assert graph.topological_order() == ()
    assert any(
        diagnostic.message == "duplicate node ID: duplicate"
        for diagnostic in graph.diagnostics.items
    )


def test_v05_duplicate_reference_ids_are_fatal_and_not_repaired() -> None:
    """Duplicate source-reference identities are rejected structurally."""
    reference = _reference()
    graph = ProvenanceGraph(references=(reference, reference))

    assert graph.is_valid is False
    assert any(
        diagnostic.message == "duplicate reference ID: reference-contract"
        for diagnostic in graph.diagnostics.items
    )


def test_v05_dangling_edge_endpoints_are_fatal() -> None:
    """Every directed edge endpoint must be an explicitly supplied node."""
    graph = ProvenanceGraph(
        nodes=(_node("upstream"), _node("downstream")),
        edges=(
            ProvenanceEdge(upstream_id="missing-upstream", downstream_id="downstream"),
            ProvenanceEdge(upstream_id="upstream", downstream_id="missing-downstream"),
        ),
    )

    messages = tuple(diagnostic.message for diagnostic in graph.diagnostics.items)
    assert graph.is_valid is False
    assert any("missing upstream node" in message for message in messages)
    assert any("missing downstream node" in message for message in messages)


def test_v05_missing_source_reference_is_fatal() -> None:
    """A node cannot claim a source reference that the graph does not contain."""
    graph = ProvenanceGraph(
        nodes=(_node("node", reference_ids=("missing-reference",)),)
    )

    assert graph.is_valid is False
    assert any(
        "missing source reference: missing-reference" in diagnostic.message
        for diagnostic in graph.diagnostics.items
    )


def test_v05_cycle_is_fatal_and_has_no_topological_value() -> None:
    """A cyclic graph cannot be presented as an ordered provenance DAG."""
    graph = ProvenanceGraph(
        nodes=(_node("a"), _node("b"), _node("c")),
        edges=(
            ProvenanceEdge(upstream_id="a", downstream_id="b"),
            ProvenanceEdge(upstream_id="b", downstream_id="c"),
            ProvenanceEdge(upstream_id="c", downstream_id="a"),
        ),
    )

    assert graph.is_dag is False
    assert graph.is_valid is False
    assert graph.topological_order() == ()
    assert any(
        diagnostic.message == "provenance graph contains a cycle"
        for diagnostic in graph.diagnostics.items
    )


def test_v05_graph_diagnostics_order_is_repeatable() -> None:
    """Repeated validation does not reorder or suppress structural findings."""
    reference = _reference()
    graph = ProvenanceGraph(
        references=(reference, reference),
        nodes=(_node("duplicate"), _node("duplicate")),
        edges=(ProvenanceEdge(upstream_id="missing", downstream_id="duplicate"),),
    )

    first = tuple(
        (diagnostic.code, diagnostic.message, diagnostic.entity_id)
        for diagnostic in graph.diagnostics.items
    )
    second = tuple(
        (diagnostic.code, diagnostic.message, diagnostic.entity_id)
        for diagnostic in graph.diagnostics.items
    )

    assert first == second
    assert first == (
        (
            first[0][0],
            "duplicate node ID: duplicate",
            "duplicate",
        ),
        (
            first[1][0],
            "duplicate reference ID: reference-contract",
            "reference-contract",
        ),
        (
            first[2][0],
            "provenance edge has a missing upstream node: missing",
            "missing",
        ),
    )
