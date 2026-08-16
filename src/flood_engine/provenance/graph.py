"""Pure in-memory provenance DAG validation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)

from .model import (
    ProvenanceEdge,
    ProvenanceNode,
    ProvenanceNodeKind,
    SourceReference,
)


class ProvenanceGraph(BaseModel):
    """An immutable graph with explicit validation diagnostics.

    Invalid graph semantics are represented by fatal diagnostics instead of a
    best-effort repair. The graph never resolves a reference or filesystem
    location. ``topological_order`` is empty while the fatal gate is closed,
    so an invalid graph cannot accidentally be used as a valid value source.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        populate_by_name=True,
    )

    references: tuple[SourceReference, ...] = ()
    nodes: tuple[ProvenanceNode, ...] = ()
    edges: tuple[ProvenanceEdge, ...] = ()

    @property
    def diagnostics(self) -> DiagnosticCollection:
        """Return deterministic structural diagnostics for this graph."""
        return DiagnosticCollection(diagnostics=self._diagnostic_items())

    @property
    def has_fatal(self) -> bool:
        """Whether graph structure or references block safe use."""
        return self.diagnostics.has_fatal

    @property
    def is_valid(self) -> bool:
        """Whether this value is a valid DAG with no dangling references."""
        return not self.has_fatal

    @property
    def is_dag(self) -> bool:
        """Whether the graph has no cycle, independent of other errors."""
        return not self._has_cycle()

    @property
    def node_ids(self) -> tuple[str, ...]:
        """Return node identifiers in their supplied deterministic order."""
        return tuple(node.node_id for node in self.nodes)

    @property
    def reference_ids(self) -> tuple[str, ...]:
        """Return reference identifiers in their supplied deterministic order."""
        return tuple(reference.reference_id for reference in self.references)

    def contains_node(self, node_id: str) -> bool:
        """Check membership without resolving or constructing a node."""
        return node_id in self.node_ids

    def node_kind(self, node_id: str) -> ProvenanceNodeKind | None:
        """Return an explicit node kind, or ``None`` for an absent ID."""
        for node in self.nodes:
            if node.node_id == node_id:
                return node.kind
        return None

    def upstream_of(self, node_id: str) -> tuple[str, ...]:
        """Return the transitive upstream closure of a node.

        The closure is ordered deterministically by the supplied node order.
        An absent node identity yields an empty closure instead of a guess.
        """
        node_ids = self.node_ids
        if node_id not in set(node_ids):
            return ()

        order_index = {nid: index for index, nid in enumerate(node_ids)}
        predecessors: dict[str, list[str]] = {nid: [] for nid in node_ids}
        for edge in self.edges:
            if edge.upstream_id in order_index and (edge.downstream_id in order_index):
                predecessors[edge.downstream_id].append(edge.upstream_id)

        seen: set[str] = set()
        pending = list(predecessors[node_id])
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            pending.extend(predecessors[current])

        return tuple(sorted(seen, key=order_index.__getitem__))

    def topological_order(self) -> tuple[str, ...]:
        """Return a stable upstream-to-downstream order for a valid graph."""
        if not self.is_valid:
            return ()

        node_ids = self.node_ids
        order_index = {node_id: index for index, node_id in enumerate(node_ids)}
        adjacency: dict[str, list[str]] = {node_id: [] for node_id in node_ids}
        indegree = dict.fromkeys(node_ids, 0)
        for edge in self.edges:
            adjacency[edge.upstream_id].append(edge.downstream_id)
            indegree[edge.downstream_id] += 1

        ready = [node_id for node_id in node_ids if indegree[node_id] == 0]
        result: list[str] = []
        while ready:
            ready.sort(key=order_index.__getitem__)
            current = ready.pop(0)
            result.append(current)
            for downstream_id in adjacency[current]:
                indegree[downstream_id] -= 1
                if indegree[downstream_id] == 0:
                    ready.append(downstream_id)
        return tuple(result)

    def _diagnostic_items(self) -> tuple[Diagnostic, ...]:
        """Build graph diagnostics without mutating the frozen model."""
        diagnostics: list[Diagnostic] = []

        node_counts: dict[str, int] = {}
        for node in self.nodes:
            node_counts[node.node_id] = node_counts.get(node.node_id, 0) + 1
        for node in self.nodes:
            if node_counts[node.node_id] > 1 and not any(
                diagnostic.entity_id == node.node_id
                and "duplicate node" in diagnostic.message
                for diagnostic in diagnostics
            ):
                diagnostics.append(
                    _provenance_fatal(
                        message=f"duplicate node ID: {node.node_id}",
                        remediation=(
                            "supply one unique node ID for each provenance entity"
                        ),
                        entity_id=node.node_id,
                    )
                )

        reference_counts: dict[str, int] = {}
        for reference in self.references:
            reference_counts[reference.reference_id] = (
                reference_counts.get(reference.reference_id, 0) + 1
            )
        for reference in self.references:
            if reference_counts[reference.reference_id] > 1 and not any(
                diagnostic.entity_id == reference.reference_id
                and "duplicate reference" in diagnostic.message
                for diagnostic in diagnostics
            ):
                diagnostics.append(
                    _provenance_fatal(
                        message=f"duplicate reference ID: {reference.reference_id}",
                        remediation=(
                            "supply one unique reference ID for each source reference"
                        ),
                        entity_id=reference.reference_id,
                    )
                )

        node_id_set = set(node_counts)
        reference_id_set = set(reference_counts)
        for edge in self.edges:
            if edge.upstream_id not in node_id_set:
                diagnostics.append(
                    _provenance_fatal(
                        message=(
                            "provenance edge has a missing upstream node: "
                            f"{edge.upstream_id}"
                        ),
                        remediation="supply every edge endpoint as a graph node",
                        entity_id=edge.upstream_id,
                    )
                )
            if edge.downstream_id not in node_id_set:
                diagnostics.append(
                    _provenance_fatal(
                        message=(
                            "provenance edge has a missing downstream node: "
                            f"{edge.downstream_id}"
                        ),
                        remediation="supply every edge endpoint as a graph node",
                        entity_id=edge.downstream_id,
                    )
                )

        for node in self.nodes:
            for reference_id in node.reference_ids:
                if reference_id not in reference_id_set:
                    diagnostics.append(
                        _provenance_fatal(
                            message=(
                                "provenance node has a missing source reference: "
                                f"{reference_id}"
                            ),
                            remediation=(
                                "supply the referenced SourceReference explicitly"
                            ),
                            entity_id=node.node_id,
                        )
                    )

        if (
            not any("cycle" in diagnostic.message for diagnostic in diagnostics)
            and self._has_cycle()
        ):
            diagnostics.append(
                _provenance_fatal(
                    message="provenance graph contains a cycle",
                    remediation="provide a directed acyclic provenance graph",
                )
            )

        return tuple(diagnostics)

    def _has_cycle(self) -> bool:
        """Detect a cycle using Kahn's algorithm without modifying the graph."""
        node_ids = self.node_ids
        if len(set(node_ids)) != len(node_ids):
            # Duplicate identities are already a fatal graph error. Returning
            # False avoids pretending the ambiguous graph has a meaningful
            # cycle classification.
            return False

        node_id_set = set(node_ids)
        indegree = dict.fromkeys(node_ids, 0)
        adjacency: dict[str, list[str]] = {node_id: [] for node_id in node_ids}
        for edge in self.edges:
            if (
                edge.upstream_id not in node_id_set
                or edge.downstream_id not in node_id_set
            ):
                continue
            adjacency[edge.upstream_id].append(edge.downstream_id)
            indegree[edge.downstream_id] += 1

        ready = [node_id for node_id in node_ids if indegree[node_id] == 0]
        visited = 0
        while ready:
            current = ready.pop(0)
            visited += 1
            for downstream_id in adjacency[current]:
                indegree[downstream_id] -= 1
                if indegree[downstream_id] == 0:
                    ready.append(downstream_id)
        return visited != len(node_ids)


def _provenance_fatal(
    *, message: str, remediation: str, entity_id: str | None = None
) -> Diagnostic:
    """Create a foundation diagnostic without introducing a new code family."""
    return Diagnostic(
        code=FoundationDiagnosticCode.PROVENANCE_INCOMPLETE,
        severity=Severity.FATAL,
        message=message,
        remediation=remediation,
        entity_id=entity_id,
    )


__all__ = ["ProvenanceGraph"]
