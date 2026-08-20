"""M1-T04 contract tests for the complete method registry loader.

Expectations are structural golden loads and precise diagnostics for
duplicates, missing references, and malformed ranges. No scientific method,
coefficient, or expected value appears.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from pydantic import ValidationError

from flood_engine.adapters.registry.loader import load_registry_file
from flood_engine.methods import MethodRange, MethodStatus

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "contract"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DISTRIBUTED_SAMPLES = (
    PROJECT_ROOT / "method_registry" / "v1" / "foundation-samples.json"
)


def test_m1t04_full_document_loads_deterministically() -> None:
    """A complete registry document loads identically on every read."""
    first = load_registry_file(FIXTURES / "registry_full.json")
    second = load_registry_file(FIXTURES / "registry_full.json")

    assert first.is_valid
    assert first.diagnostics.items == ()
    assert first.registry == second.registry
    assert first.diagnostics.items == second.diagnostics.items

    entry = first.registry.get_entry("foundation.full_example", "1")
    assert entry is not None
    assert entry.metadata.status is MethodStatus.SOURCED
    assert entry.metadata.applicability == (
        "Synthetic applicability statement; no scientific content.",
    )
    assert entry.metadata.function == ("flood_engine.foundation.synthetic_placeholder")

    flow_length = entry.contract.inputs[0]
    assert flow_length.hard_range == MethodRange(lower=0.0)
    assert flow_length.recommended_range == MethodRange(lower=10.0, upper=10000.0)


def test_m1t04_empty_document_loads_as_empty_valid_registry() -> None:
    """An empty entries list is a valid registry, not an error."""
    result = load_registry_file(FIXTURES / "registry_empty.json")

    assert result.is_valid
    assert result.registry.method_ids == ()
    assert result.diagnostics.items == ()


def test_m1t04_sourced_state_without_reference_is_fatal() -> None:
    """A non-candidate state requires the reference that justifies it."""
    result = load_registry_file(FIXTURES / "registry_missing_reference.json")

    assert not result.is_valid
    fatals = result.diagnostics.fatal_diagnostics
    assert len(fatals) == 1
    assert "requires an explicit reference" in fatals[0].message
    assert fatals[0].entity_id == "foundation.unsourced@1"


def test_m1t04_malformed_ranges_are_reported_per_entry() -> None:
    """Inverted and non-finite ranges become precise entry diagnostics."""
    result = load_registry_file(FIXTURES / "registry_invalid_range.json")

    assert not result.is_valid
    assert result.registry.method_ids == ()
    messages = [diagnostic.message for diagnostic in result.diagnostics.items]
    assert any("entries[0]" in message for message in messages)
    assert any("entries[1]" in message for message in messages)
    assert all(
        "does not satisfy the foundation schema" in message for message in messages
    )


def test_m1t04_range_model_rejects_degenerate_bounds() -> None:
    """The range model itself rejects empty, inverted, and non-finite bounds."""
    with pytest.raises(ValidationError, match="at least one bound"):
        MethodRange()
    with pytest.raises(ValidationError, match="upper bound"):
        MethodRange(lower=1.0, upper=0.0)
    with pytest.raises(ValidationError, match="finite"):
        MethodRange(lower=0.0, upper=math.inf)

    assert MethodRange(upper=10.0).lower is None
    assert MethodRange(lower=0.0, upper=0.0).upper == 0.0


def test_m1t04_distributed_sample_document_loads_cleanly() -> None:
    """The shipped sample registry is itself a valid golden document."""
    result = load_registry_file(DISTRIBUTED_SAMPLES)

    assert result.is_valid
    assert result.registry.method_ids == (
        "foundation.sample_structural",
        "hydrology.extremes.annual_maxima",
    )
    assert result.diagnostics.items == ()
