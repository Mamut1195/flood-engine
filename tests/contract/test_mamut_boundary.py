"""Anti-drift gate between ``mamut.engine.json`` and the package it names.

No scientific expected value participates. The gate proves the three
statements the descriptor makes about this package: the six ``call`` names
are exported and callable, each declared ``contract`` imports and is a
pydantic model, and -- the load-bearing one -- every contract field is named
after a real parameter of its function.

That third check exists because the generic MAMUT caller validates the
arguments against the contract and then spreads the validated model over the
function's keyword arguments. A field with no matching parameter raises a
``TypeError`` at call time, and a parameter with no matching field silently
takes its own default. Both are call-time failures on an operation the
catalog already offered, so they are caught here instead.
"""

from __future__ import annotations

import importlib
import inspect
import json
import tomllib
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

import flood_engine
from flood_engine.contracts import (
    CONTRACTS,
    EMPTY_NAMESPACES,
    OPERATIONS,
    PUBLISHED_CONTRACTS,
    WORKED_EXAMPLE_BACKED_OPERATIONS,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DESCRIPTOR_PATH = PROJECT_ROOT / "mamut.engine.json"
PYPROJECT_PATH = PROJECT_ROOT / "pyproject.toml"


def _descriptor() -> dict[str, Any]:
    payload: dict[str, Any] = json.loads(DESCRIPTOR_PATH.read_text(encoding="utf-8"))
    return payload


def _operations() -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = _descriptor()["operations"]
    return operations


def _import_attribute(dotted: str) -> Any:
    module_name, _, attribute = dotted.rpartition(".")
    return getattr(importlib.import_module(module_name), attribute)


OPERATION_IDS = tuple(operation["name"] for operation in _operations())


def test_descriptor_declares_the_in_process_package_it_needs() -> None:
    """The binding that shares the interpreter must name an importable package."""
    descriptor = _descriptor()

    assert descriptor["binding"] == "in-process"
    assert descriptor["package"] == flood_engine.__name__
    assert descriptor["version_from"] == "flood_engine.__version__"


def test_descriptor_python_range_matches_project_metadata() -> None:
    """A descriptor that promises a different interpreter than the build lies."""
    metadata = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))

    assert _descriptor()["requires_python"] == metadata["project"]["requires-python"]


def test_runtime_version_matches_project_metadata() -> None:
    """``version_from`` can only reproduce a number if it is the built number."""
    metadata = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))

    assert flood_engine.__version__ == metadata["project"]["version"]


def test_descriptor_license_matches_project_metadata() -> None:
    """The declared license is the real one, not a tier."""
    metadata = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))

    assert _descriptor()["license"] == metadata["project"]["license"]


@pytest.mark.parametrize("operation", _operations(), ids=OPERATION_IDS)
def test_every_declared_call_is_exported_and_callable(
    operation: dict[str, Any],
) -> None:
    """A name absent from the public API does not exist for a generic caller."""
    call = operation["call"]

    assert call in (flood_engine.__all__ or ())
    assert callable(getattr(flood_engine, call))


@pytest.mark.parametrize("operation", _operations(), ids=OPERATION_IDS)
def test_every_declared_contract_is_an_importable_pydantic_model(
    operation: dict[str, Any],
) -> None:
    """The descriptor's contract path is what publishes the parameter list."""
    contract = _import_attribute(operation["contract"])

    assert isinstance(contract, type)
    assert issubclass(contract, BaseModel)
    assert contract.model_config.get("extra") == "forbid"


@pytest.mark.parametrize("operation", _operations(), ids=OPERATION_IDS)
def test_contract_fields_are_exactly_the_function_parameters(
    operation: dict[str, Any],
) -> None:
    """Contract fields become keyword arguments, so the two sets must agree."""
    function = getattr(flood_engine, operation["call"])
    contract = _import_attribute(operation["contract"])

    parameters = set(inspect.signature(function).parameters)

    assert set(contract.model_fields) == parameters


@pytest.mark.parametrize("operation", _operations(), ids=OPERATION_IDS)
def test_operation_names_carry_the_engine_discipline(
    operation: dict[str, Any],
) -> None:
    """The first segment of an operation name is the discipline, by contract."""
    assert operation["name"].split(".")[0] == _descriptor()["discipline"]


def test_descriptor_and_capabilities_publish_the_same_operations() -> None:
    """Two lists of the same thing are one drift away from disagreeing."""
    published = flood_engine.capabilities()

    assert tuple(operation["name"] for operation in _operations()) == OPERATIONS
    assert published.operations == OPERATIONS


def test_capabilities_derive_the_contract_versions_from_the_classes() -> None:
    """A shipped contract cannot be missing from the published capabilities."""
    published = flood_engine.capabilities()

    assert published.contract_versions == CONTRACTS
    assert len(set(CONTRACTS)) == len(PUBLISHED_CONTRACTS)
    assert published.version == flood_engine.__version__


def test_descriptor_contracts_are_the_published_contracts() -> None:
    """The descriptor names the same classes the capability record counts."""
    declared = tuple(_import_attribute(op["contract"]) for op in _operations())

    assert declared == PUBLISHED_CONTRACTS


@pytest.mark.parametrize("namespace", EMPTY_NAMESPACES)
def test_declared_empty_namespaces_are_really_empty(namespace: str) -> None:
    """The honest claim of a gap has to keep being true."""
    module = importlib.import_module(f"flood_engine.{namespace}")

    public = [name for name in vars(module) if not name.startswith("_")]

    assert public == []


def test_no_operation_claims_a_worked_example_it_does_not_have() -> None:
    """Rule 4 is open, and the capability record says so instead of implying it."""
    assert set(WORKED_EXAMPLE_BACKED_OPERATIONS) <= set(OPERATIONS)
    assert WORKED_EXAMPLE_BACKED_OPERATIONS == ()
