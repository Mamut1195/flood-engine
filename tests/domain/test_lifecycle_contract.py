"""V-05 contract tests for the in-memory scientific lifecycle.

No test in this module computes a scientific quantity or asserts a scientific
expected value.  The external API choices used here were checked immediately
before editing against Context7: ``/pydantic/pydantic`` for frozen Pydantic v2
models and validation errors, ``/websites/pint_readthedocs_io_en_stable`` for
registry identity and quantities, and ``/pytest-dev/pytest`` for ``raises`` and
fixtures.
"""

from __future__ import annotations

from array import array
from datetime import UTC, datetime

import pint
import pytest
from pydantic import ValidationError

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.domain import (
    Applicability,
    EngineeringDecision,
    InputDefinition,
    InputValue,
    MethodInvocation,
    MethodResult,
    Missingness,
    Origin,
    ResolvedInputSnapshot,
)
from flood_engine.provenance import (
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
    SourceReference,
)
from flood_engine.units import ureg
from flood_engine.units.registry import get_application_registry


def _reference() -> SourceReference:
    return SourceReference(
        reference_id="reference-contract",
        citation="synthetic in-memory contract reference",
    )


def _lifecycle_graph() -> ProvenanceGraph:
    reference = _reference()
    nodes = (
        ProvenanceNode(
            node_id="input-value",
            kind=ProvenanceNodeKind.OBSERVATION,
            origin=Origin.OBSERVED,
            reference_ids=(reference.reference_id,),
        ),
        ProvenanceNode(
            node_id="definition",
            kind=ProvenanceNodeKind.INPUT_DEFINITION,
            origin=Origin.USER_ADOPTED,
            reference_ids=(reference.reference_id,),
        ),
        ProvenanceNode(
            node_id="snapshot",
            kind=ProvenanceNodeKind.RESOLVED_INPUT_SNAPSHOT,
            origin=Origin.DERIVED,
            reference_ids=(reference.reference_id,),
        ),
        ProvenanceNode(
            node_id="invocation",
            kind=ProvenanceNodeKind.METHOD_INVOCATION,
            origin=Origin.DERIVED,
            reference_ids=(reference.reference_id,),
        ),
        ProvenanceNode(
            node_id="result",
            kind=ProvenanceNodeKind.CALCULATION_RESULT,
            origin=Origin.DERIVED,
            reference_ids=(reference.reference_id,),
        ),
    )
    edges = (
        ProvenanceEdge(upstream_id="input-value", downstream_id="definition"),
        ProvenanceEdge(upstream_id="definition", downstream_id="snapshot"),
        ProvenanceEdge(upstream_id="snapshot", downstream_id="invocation"),
        ProvenanceEdge(upstream_id="invocation", downstream_id="result"),
    )
    return ProvenanceGraph(references=(reference,), nodes=nodes, edges=edges)


def _decision_graph() -> ProvenanceGraph:
    reference = _reference()
    return ProvenanceGraph(
        references=(reference,),
        nodes=(
            ProvenanceNode(
                node_id="decision",
                kind=ProvenanceNodeKind.ENGINEERING_DECISION,
                origin=Origin.USER_ADOPTED,
                reference_ids=(reference.reference_id,),
            ),
        ),
    )


def _input_value(
    *,
    value: object = ureg.Quantity(3, "meter"),
    origin: Origin = Origin.OBSERVED,
    missingness: Missingness | None = None,
) -> InputValue:
    return InputValue(
        key="input-length",
        value=value,
        origin=origin,
        missingness=missingness,
        provenance_node_id="input-value",
    )


def _definition(graph: ProvenanceGraph) -> InputDefinition:
    return InputDefinition(
        definition_id="definition",
        values=(_input_value(),),
        provenance=graph,
    )


def _snapshot(graph: ProvenanceGraph) -> ResolvedInputSnapshot:
    return ResolvedInputSnapshot(
        snapshot_id="snapshot",
        source_definition_id="definition",
        values=(_input_value(),),
        provenance=graph,
    )


def _invocation(
    graph: ProvenanceGraph, snapshot: ResolvedInputSnapshot
) -> MethodInvocation:
    return MethodInvocation(
        invocation_id="invocation",
        method_id="foundation-contract",
        method_version="contract-v1",
        input_snapshot=snapshot,
        references=(_reference(),),
        software_identity="test-runtime",
        provenance=graph,
    )


def _result(
    graph: ProvenanceGraph,
    snapshot: ResolvedInputSnapshot,
    invocation: MethodInvocation,
    *,
    value: str | None = "synthetic-contract-value",
    diagnostics: DiagnosticCollection | None = None,
) -> MethodResult[str]:
    return MethodResult[str](
        result_id="result",
        method_id=invocation.method_id,
        method_version=invocation.method_version,
        inputs=snapshot,
        invocation_id=invocation.invocation_id,
        provenance=graph,
        applicability=Applicability.SUPPORTED,
        value=value,
        diagnostics=diagnostics or DiagnosticCollection(),
    )


def _fatal_diagnostic() -> Diagnostic:
    return Diagnostic(
        code=FoundationDiagnosticCode.PROVENANCE_INCOMPLETE,
        severity=Severity.FATAL,
        message="synthetic provenance fatal",
        remediation="supply the missing in-memory provenance value",
    )


def test_v05_origins_and_missingness_are_explicit() -> None:
    """The boundary does not infer origin or missingness from a value."""
    observed = _input_value(origin=Origin.OBSERVED)
    assumed = _input_value(origin=Origin.ASSUMED)
    missing = _input_value(value=None, missingness=Missingness.NOT_MEASURED)

    assert observed.origin is Origin.OBSERVED
    assert assumed.origin is Origin.ASSUMED
    assert observed.origin is not assumed.origin
    assert missing.value is None
    assert missing.missingness is Missingness.NOT_MEASURED

    with pytest.raises(ValidationError, match="explicit missingness"):
        _input_value(value=None)

    with pytest.raises(ValidationError, match="cannot also carry a value"):
        _input_value(missingness=Missingness.MISSING)

    with pytest.raises(ValidationError):
        InputValue(
            key="input-length",
            value=ureg.Quantity(3, "meter"),
            provenance_node_id="input-value",
        )


def test_v05_engineering_decision_is_separate_from_input_parameters() -> None:
    """A decision is explicit metadata, not an automatically adopted value."""
    decision = EngineeringDecision(
        decision_id="decision",
        question="synthetic contract question",
        alternatives=("choice-a", "choice-b"),
        selected="choice-a",
        reason="synthetic contract reason",
        author="contract-test",
        timestamp=datetime(2000, 1, 1, tzinfo=UTC),
        origin=Origin.USER_ADOPTED,
        provenance=_decision_graph(),
    )

    assert type(decision) is EngineeringDecision
    assert decision.is_valid
    assert "parameter" not in EngineeringDecision.model_fields
    assert "decision" not in InputValue.model_fields
    assert "engineering_decision" not in InputDefinition.model_fields

    payload = decision.model_dump()
    payload["parameter"] = "must not be silently adopted"
    with pytest.raises(ValidationError):
        EngineeringDecision.model_validate(payload)


def test_v05_lifecycle_states_are_distinct_and_linked_in_memory() -> None:
    """Definition, snapshot, invocation, and result remain separate states."""
    graph = _lifecycle_graph()
    definition = _definition(graph)
    snapshot = _snapshot(graph)
    invocation = _invocation(graph, snapshot)
    result = _result(graph, snapshot, invocation)

    assert type(definition) is InputDefinition
    assert type(snapshot) is ResolvedInputSnapshot
    assert type(invocation) is MethodInvocation
    assert type(result) is not type(definition)
    assert len({type(definition), type(snapshot), type(invocation), type(result)}) == 4

    assert definition.can_resolve
    assert snapshot.input_definition_id == definition.definition_id
    assert snapshot.is_ready
    assert invocation.snapshot is snapshot
    assert invocation.can_execute
    assert result.input_snapshot is snapshot
    assert result.invocation_id == invocation.invocation_id
    assert result.can_present_value

    assert "input_snapshot" not in InputDefinition.model_fields
    assert "invocation_id" not in ResolvedInputSnapshot.model_fields
    assert "value" not in MethodInvocation.model_fields


def test_v05_accepts_a_canonical_si_quantity_from_the_application_registry() -> None:
    """A lifecycle input retains a dimensional SI quantity and its registry."""
    input_value = _input_value()

    assert isinstance(input_value.value, pint.Quantity)
    assert input_value.value._REGISTRY is get_application_registry()
    assert input_value.value.units == ureg.meter


def test_v05_rejects_bare_float_and_foreign_registry_quantity() -> None:
    """Dimensional lifecycle values cannot lose units or cross registries."""
    with pytest.raises(ValidationError):
        _input_value(value=3.0)

    foreign_registry = pint.UnitRegistry(None)
    foreign_registry.define("meter = [length] = m")
    foreign_quantity = foreign_registry.Quantity(3, "meter")

    with pytest.raises(ValidationError, match="foreign Pint registry"):
        _input_value(value=foreign_quantity)


def test_v05_lifecycle_models_are_shallow_and_deeply_immutable() -> None:
    """Frozen models and nested tuples prevent both surface and deep mutation."""
    graph = _lifecycle_graph()
    input_value = _input_value()
    supplied_values = [input_value]
    definition = InputDefinition(
        definition_id="definition",
        values=supplied_values,
        provenance=graph,
    )
    supplied_values.append(_input_value(origin=Origin.ASSUMED))
    snapshot = _snapshot(graph)
    invocation = _invocation(graph, snapshot)
    result = _result(graph, snapshot, invocation)
    decision = EngineeringDecision(
        decision_id="decision",
        question="synthetic contract question",
        alternatives=["choice-a", "choice-b"],
        selected="choice-a",
        reason="synthetic contract reason",
        author="contract-test",
        timestamp=datetime(2000, 1, 1, tzinfo=UTC),
        origin=Origin.USER_ADOPTED,
        provenance=_decision_graph(),
    )

    assert isinstance(definition.values, tuple)
    assert len(definition.values) == 1
    assert isinstance(graph.nodes, tuple)
    assert isinstance(graph.edges, tuple)
    assert isinstance(decision.alternatives, tuple)

    with pytest.raises(ValidationError, match="frozen"):
        definition.definition_id = "mutated-definition"
    with pytest.raises(TypeError):
        definition.values[0] = input_value
    with pytest.raises(ValidationError, match="frozen"):
        definition.values[0].origin = Origin.ASSUMED
    with pytest.raises(ValidationError, match="frozen"):
        result.inputs.values[0].key = "mutated-key"
    with pytest.raises(ValidationError, match="frozen"):
        graph.nodes[0].label = "mutated-label"
    with pytest.raises(TypeError):
        graph.nodes[0] = graph.nodes[0]
    with pytest.raises(ValidationError, match="frozen"):
        decision.provenance.nodes = ()
    with pytest.raises(TypeError):
        decision.alternatives[0] = "mutated-choice"


def test_v05_quantity_is_not_mutable_through_the_frozen_model_surface() -> None:
    """The public model surface rejects assignment of a replacement quantity."""
    input_value = _input_value()

    with pytest.raises(ValidationError, match="frozen"):
        input_value.value = ureg.Quantity(4, "meter")


def test_v05_quantity_magnitude_is_deeply_immutable() -> None:
    """A mutable Pint magnitude cannot remain inside a frozen lifecycle model.

    The foundation ingress policy accepts only immutable scalar magnitudes
    (``flood_engine.units.canonical``), so a mutable ``array`` magnitude is
    rejected at construction rather than copied or stored.  Rejection keeps
    this V-05 invariant consistent with ``MethodResult`` rejection of mutable
    values and with the deferred array-representation decision (design §7.2).

    Defect record: ``docs/verification/defect-v05-mutable-magnitude.md``.
    """
    with pytest.raises(TypeError, match="immutable supported scalar"):
        _input_value(value=ureg.Quantity(array("d", [3.0]), "meter"))


def test_v05_valid_provenance_dag_has_repeatable_deterministic_order() -> None:
    """A valid graph remains a DAG and returns the same order on every read."""
    first = _lifecycle_graph()
    second = _lifecycle_graph()

    assert first.is_valid
    assert first.is_dag
    assert first.diagnostics.items == ()
    assert first.topological_order() == (
        "input-value",
        "definition",
        "snapshot",
        "invocation",
        "result",
    )
    assert first.topological_order() == first.topological_order()
    assert first.topological_order() == second.topological_order()
    assert first.diagnostics.items == second.diagnostics.items


def test_v05_fatal_gate_never_exposes_a_presentable_value() -> None:
    """A fatal diagnostic blocks presentation and a value cannot bypass it."""
    graph = _lifecycle_graph()
    snapshot = _snapshot(graph)
    invocation = _invocation(graph, snapshot)
    fatal = DiagnosticCollection(diagnostics=(_fatal_diagnostic(),))
    blocked = _result(
        graph,
        snapshot,
        invocation,
        value=None,
        diagnostics=fatal,
    )

    assert blocked.diagnostics.has_fatal
    assert blocked.fatal_gate.is_blocked
    assert blocked.is_blocked
    assert blocked.can_present_value is False
    assert blocked.presented_value is None

    with pytest.raises(ValidationError, match="fatal diagnostic"):
        _result(
            graph,
            snapshot,
            invocation,
            value="must-not-be-presented",
            diagnostics=fatal,
        )
