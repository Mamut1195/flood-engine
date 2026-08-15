"""V-06 contract tests for deterministic in-memory schema generation.

No test in this module asserts a scientific expected value.  It verifies the
design §8.1/§9 invariants: root models are frozen, the JSON Schema export is
deterministic and canonical, dimensional models are declared deferred, and no
filesystem, network, or process I/O participates in the export.
"""

from __future__ import annotations

import builtins
import json
import os
import socket
import subprocess

import pytest
from pydantic import ValidationError

from flood_engine.diagnostics import (
    Diagnostic,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.schemas import (
    DEFERRED_DIMENSIONAL_MODELS,
    DEFERRED_DIMENSIONAL_REASON,
    FOUNDATION_SCHEMA_MODELS,
    FOUNDATION_SCHEMA_VERSION,
    SchemaDocument,
    build_schema_manifest,
    export_foundation_schemas,
    export_model_schema,
)


def _deny_io(*args: object, **kwargs: object) -> None:
    raise AssertionError("V-06 schema generation attempted external I/O")


#: Filesystem, network, and process primitives blocked during the export.
#: ``os.getenv``/``os.putenv``/``os.unsetenv`` are intentionally absent: the
#: locked Pydantic 2.13 plugin loader reads ``PYDANTIC_DISABLE_PLUGINS`` on
#: every validator construction (``pydantic/plugin/_loader.py``), and the
#: pytest harness itself updates ``PYTEST_CURRENT_TEST`` through
#: ``os.putenv``. Both are dependency/harness internals, not engine I/O.
_IO_GUARD_TARGETS: tuple[tuple[object, str], ...] = (
    (builtins, "open"),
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
)


def test_i06_schema_export_is_deterministic_text() -> None:
    """Repeated exports return byte-identical JSON Schema text."""
    first = export_foundation_schemas()
    second = export_foundation_schemas()

    assert [document.json_schema for document in first] == [
        document.json_schema for document in second
    ]
    assert export_model_schema(Diagnostic).json_schema == (
        export_model_schema(Diagnostic).json_schema
    )


def test_i06_schema_export_requires_no_io(monkeypatch: pytest.MonkeyPatch) -> None:
    """Schema generation completes without filesystem, network, or process I/O."""
    with monkeypatch.context() as guard:
        for module, attribute in _IO_GUARD_TARGETS:
            guard.setattr(module, attribute, _deny_io)

        documents = export_foundation_schemas()
        manifest = build_schema_manifest()

    assert len(documents) == len(FOUNDATION_SCHEMA_MODELS)
    assert manifest.schema_version == FOUNDATION_SCHEMA_VERSION


def test_i06_each_root_exports_parseable_schema_with_matching_title() -> None:
    """Every root document parses as JSON and names its root model."""
    for document in export_foundation_schemas():
        parsed = json.loads(document.json_schema)
        assert parsed["title"] == document.name
        assert parsed["type"] == "object"
        assert document.schema_version == FOUNDATION_SCHEMA_VERSION


def test_i06_schema_text_is_canonically_ordered() -> None:
    """Export text equals its own sorted-key canonical form."""
    for document in export_foundation_schemas():
        parsed = json.loads(document.json_schema)
        canonical = json.dumps(parsed, indent=2, sort_keys=True, ensure_ascii=True)
        assert document.json_schema == canonical


def test_i06_manifest_matches_exported_roots() -> None:
    """The manifest names exactly the exported roots in the same order."""
    manifest = build_schema_manifest()
    documents = export_foundation_schemas()

    assert manifest.models == tuple(document.name for document in documents)
    assert manifest.models == tuple(
        model.__name__ for model in FOUNDATION_SCHEMA_MODELS
    )
    assert manifest.deferred_models == DEFERRED_DIMENSIONAL_MODELS


def test_i06_deferred_dimensional_models_are_declared_and_excluded() -> None:
    """Dimensional lifecycle models are listed and never exported in M0."""
    assert DEFERRED_DIMENSIONAL_MODELS == (
        "InputValue",
        "InputDefinition",
        "ResolvedInputSnapshot",
        "MethodInvocation",
        "MethodResult",
    )
    assert DEFERRED_DIMENSIONAL_REASON

    exported_names = {document.name for document in export_foundation_schemas()}
    assert exported_names.isdisjoint(DEFERRED_DIMENSIONAL_MODELS)


def test_i06_root_models_are_frozen() -> None:
    """Every exported root declares frozen Pydantic state."""
    for model in FOUNDATION_SCHEMA_MODELS:
        assert model.model_config.get("frozen") is True, model

    diagnostic = Diagnostic(
        code=FoundationDiagnosticCode.SCHEMA_INVALID,
        severity=Severity.INFO,
        message="structural schema check",
        remediation="none required for this contract test",
    )
    with pytest.raises(ValidationError, match="frozen"):
        diagnostic.message = "mutated"

    document = export_model_schema(Diagnostic)
    with pytest.raises(ValidationError, match="frozen"):
        document.json_schema = "{}"


def test_i06_schema_document_rejects_empty_text() -> None:
    """A schema document requires identity, version, and content."""
    with pytest.raises(ValidationError, match="must not be empty"):
        SchemaDocument(name="", schema_version="1.0.0", json_schema="{}")
