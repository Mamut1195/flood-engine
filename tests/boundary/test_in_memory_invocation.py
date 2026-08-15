"""V-05 tests for a complete lifecycle invocation without external effects."""

from __future__ import annotations

import ast
import builtins
import os
import socket
import subprocess
from pathlib import Path

import pytest

from flood_engine.diagnostics import DiagnosticCollection
from flood_engine.domain import (
    Applicability,
    EngineeringDecision,
    InputDefinition,
    InputValue,
    MethodInvocation,
    MethodResult,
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

ResultModel = MethodResult[str]

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "src"
MODEL_FILES = (
    SOURCE_ROOT / "flood_engine" / "provenance" / "model.py",
    SOURCE_ROOT / "flood_engine" / "provenance" / "graph.py",
    SOURCE_ROOT / "flood_engine" / "domain" / "origins.py",
    SOURCE_ROOT / "flood_engine" / "domain" / "missingness.py",
    SOURCE_ROOT / "flood_engine" / "domain" / "decisions.py",
    SOURCE_ROOT / "flood_engine" / "domain" / "lifecycle.py",
)


def _reference() -> SourceReference:
    return SourceReference(
        reference_id="reference-contract",
        citation="synthetic in-memory contract reference",
    )


def _graph() -> ProvenanceGraph:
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


def _build_lifecycle() -> tuple[
    InputDefinition,
    ResolvedInputSnapshot,
    MethodInvocation,
    MethodResult[str],
    EngineeringDecision,
]:
    graph = _graph()
    input_value = InputValue(
        key="input-length",
        value=ureg.Quantity(3, "meter"),
        origin=Origin.OBSERVED,
        provenance_node_id="input-value",
    )
    definition = InputDefinition(
        definition_id="definition",
        values=(input_value,),
        provenance=graph,
    )
    snapshot = ResolvedInputSnapshot(
        snapshot_id="snapshot",
        source_definition_id=definition.definition_id,
        values=definition.values,
        provenance=graph,
    )
    invocation = MethodInvocation(
        invocation_id="invocation",
        method_id="foundation-contract",
        method_version="contract-v1",
        input_snapshot=snapshot,
        references=(_reference(),),
        software_identity="test-runtime",
        provenance=graph,
    )
    result = ResultModel(
        result_id="result",
        method_id=invocation.method_id,
        method_version=invocation.method_version,
        inputs=snapshot,
        invocation_id=invocation.invocation_id,
        provenance=graph,
        applicability=Applicability.SUPPORTED,
        value="synthetic-contract-value",
        diagnostics=DiagnosticCollection(),
    )
    decision = EngineeringDecision(
        decision_id="decision",
        question="synthetic contract question",
        alternatives=("choice-a",),
        selected="choice-a",
        reason="synthetic contract reason",
        author="contract-test",
        timestamp="2000-01-01T00:00:00Z",
        origin=Origin.USER_ADOPTED,
        provenance=ProvenanceGraph(
            references=(_reference(),),
            nodes=(
                ProvenanceNode(
                    node_id="decision",
                    kind=ProvenanceNodeKind.ENGINEERING_DECISION,
                    origin=Origin.USER_ADOPTED,
                    reference_ids=("reference-contract",),
                ),
            ),
        ),
    )
    return definition, snapshot, invocation, result, decision


def _deny_io(*args: object, **kwargs: object) -> None:
    raise AssertionError("V-05 lifecycle attempted external I/O")


def test_v05_complete_lifecycle_runs_in_memory_with_external_io_denied(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Construction of every lifecycle state needs no file, process, socket, or env."""
    with monkeypatch.context() as guard:
        for module, attribute in (
            (builtins, "open"),
            (os, "getenv"),
            (os, "putenv"),
            (os, "unsetenv"),
            (os, "system"),
            (os, "popen"),
            (socket, "socket"),
            (socket, "create_connection"),
            (socket, "create_server"),
            (socket, "getaddrinfo"),
            (subprocess, "Popen"),
            (subprocess, "run"),
            (subprocess, "call"),
            (subprocess, "check_call"),
            (subprocess, "check_output"),
        ):
            if hasattr(module, attribute):
                guard.setattr(module, attribute, _deny_io)

        definition, snapshot, invocation, result, decision = _build_lifecycle()

    assert definition.can_resolve
    assert snapshot.is_ready
    assert invocation.can_execute
    assert result.presented_value is not None
    assert decision.is_valid


def test_v05_models_have_no_external_boundary_imports_or_operations() -> None:
    """The model source has no path, job, logging, persistence, or I/O ownership."""
    forbidden_imports = {
        "httpx",
        "joblib",
        "logging",
        "os",
        "pathlib",
        "pickle",
        "requests",
        "socket",
        "sqlite3",
        "subprocess",
        "urllib",
        "yaml",
    }
    forbidden_calls = {
        "check_call",
        "check_output",
        "call",
        "create_connection",
        "create_server",
        "getaddrinfo",
        "getenv",
        "open",
        "popen",
        "print",
        "run",
        "socket",
    }
    forbidden_fields = {
        "cancel",
        "database",
        "job",
        "job_id",
        "log",
        "logger",
        "logs",
        "path",
        "paths",
        "persistence",
        "process",
        "process_id",
        "progress",
        "storage",
        "stderr",
        "stdout",
        "workspace",
    }

    model_types = (
        InputValue,
        InputDefinition,
        ResolvedInputSnapshot,
        MethodInvocation,
        MethodResult,
        EngineeringDecision,
        SourceReference,
        ProvenanceNode,
        ProvenanceEdge,
        ProvenanceGraph,
    )
    for model_type in model_types:
        assert forbidden_fields.isdisjoint(model_type.model_fields), model_type

    for source_file in MODEL_FILES:
        tree = ast.parse(source_file.read_text(encoding="utf-8"), str(source_file))
        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules.update(
                    alias.name.split(".")[0] for alias in node.names
                )
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                imported_modules.add(node.module.split(".")[0])

        assert forbidden_imports.isdisjoint(imported_modules), source_file
        operation_names = {
            node.func.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        assert forbidden_calls.isdisjoint(operation_names), source_file


def test_v05_lifecycle_models_do_not_expose_pint_mutation_as_domain_operations() -> (
    None
):
    """Lifecycle models do not add mutating methods around embedded quantities."""
    model_method_names = {
        name
        for model_type in (
            InputValue,
            InputDefinition,
            ResolvedInputSnapshot,
            MethodInvocation,
            MethodResult,
        )
        for name in dir(model_type)
    }

    assert "ito" not in model_method_names
    assert "ito_base_units" not in model_method_names
