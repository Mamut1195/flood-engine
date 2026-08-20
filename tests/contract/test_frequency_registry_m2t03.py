"""M2-T03 contract tests for the sourced frequency registry document."""

from __future__ import annotations

from pathlib import Path

from flood_engine.adapters.registry.loader import load_registry_file
from flood_engine.methods import MethodStatus

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FREQUENCY_DOCUMENT = (
    PROJECT_ROOT / "method_registry" / "v1" / "frequency-distributions.json"
)

EXPECTED_METHOD_IDS = (
    "hydrology.frequency.gumbel_lmoments",
    "hydrology.frequency.gev_lmoments",
    "hydrology.frequency.lognormal_moments",
)


def test_m2t03_frequency_registry_document_loads_cleanly() -> None:
    """The sourced frequency document is a valid golden registry."""
    result = load_registry_file(FREQUENCY_DOCUMENT)

    assert result.is_valid
    assert result.registry.method_ids == EXPECTED_METHOD_IDS
    assert result.diagnostics.items == ()


def test_m2t03_frequency_entries_carry_references_and_pointers() -> None:
    """Implemented entries keep the explicit-reference rule with pointers."""
    result = load_registry_file(FREQUENCY_DOCUMENT)

    for method_id in EXPECTED_METHOD_IDS:
        entry = result.registry.get_entry(method_id, "1")
        assert entry is not None
        assert entry.metadata.status is MethodStatus.IMPLEMENTED
        assert entry.metadata.references
        assert all(ref.reference_id for ref in entry.metadata.references)
        assert entry.metadata.validation_case_ids
        assert entry.metadata.function is not None
        assert entry.metadata.function.startswith("flood_engine.hydrology.frequency")
