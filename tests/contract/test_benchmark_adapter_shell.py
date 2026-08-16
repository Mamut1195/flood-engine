"""V-07 contract tests for the benchmark adapter shell.

The foundation has no scientific expected values; these tests exercise only
manifest structure, the closed reference vocabulary, per-case tolerance
reasons, and duplicate detection.
"""

from __future__ import annotations

from pathlib import Path

from flood_engine.adapters.benchmarks.loader import (
    BenchmarkExpected,
    BenchmarkManifest,
    BenchmarkTolerance,
    load_manifest_file,
)
from flood_engine.adapters.benchmarks.runner import validate_manifests
from flood_engine.diagnostics import FoundationDiagnosticCode

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "contract"


def test_v07_valid_manifest_document_loads_cleanly() -> None:
    """A well-formed manifest catalog loads without diagnostics."""
    result = load_manifest_file(FIXTURES / "benchmarks_valid.json")

    assert result.is_valid
    assert result.diagnostics.items == ()
    assert len(result.manifests) == 1
    manifest = result.manifests[0]
    assert manifest.manifest_id == "foundation_structural_001"
    assert manifest.reference_type.value == "analytical"
    assert manifest.tolerance.has_bound


def test_v07_duplicate_manifest_identities_are_detected() -> None:
    """The runner reports duplicate catalog identities as fatal."""
    result = load_manifest_file(FIXTURES / "benchmarks_duplicate.json")

    assert len(result.manifests) == 2
    catalog = validate_manifests(result.manifests)
    assert catalog.has_fatal
    duplicate = catalog.fatal_diagnostics[0]
    assert duplicate.code is FoundationDiagnosticCode.SCHEMA_INVALID
    assert "duplicate benchmark manifest identity" in duplicate.message


def test_v07_tolerance_without_reason_is_rejected() -> None:
    """A tolerance lacking its documented reason becomes a diagnostic."""
    result = load_manifest_file(FIXTURES / "benchmarks_missing_tolerance_reason.json")

    assert not result.is_valid
    assert result.manifests == ()
    diagnostic = result.diagnostics.fatal_diagnostics[0]
    assert "does not satisfy the foundation contract" in diagnostic.message


def test_v07_reference_vocabulary_is_closed() -> None:
    """An unknown reference category becomes a diagnostic, not a default."""
    result = load_manifest_file(FIXTURES / "benchmarks_bad_reference_type.json")

    assert not result.is_valid
    assert result.manifests == ()
    assert len(result.diagnostics.fatal_diagnostics) == 1


def test_v07_missing_manifest_file_reports_boundary_fatal() -> None:
    """An absent manifest path is reported instead of created."""
    result = load_manifest_file(FIXTURES / "benchmarks_absent.json")

    assert not result.is_valid
    diagnostic = result.diagnostics.fatal_diagnostics[0]
    assert diagnostic.code is FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT


def test_v07_tolerance_without_bound_is_diagnosed_by_runner() -> None:
    """A manifest with only a reason but no numeric bound is blocked."""
    manifest = BenchmarkManifest(
        manifest_id="foundation_structural_unbounded",
        case_id="foundation.identity.v1",
        quantity="duration",
        reference_type="analytical",
        source="fixture-reference-synthetic",
        tolerance=BenchmarkTolerance(
            reason="Synthetic fixture checking the unbounded tolerance rule."
        ),
        expected=BenchmarkExpected(value=5400.0),
    )

    catalog = validate_manifests((manifest,))

    assert catalog.has_fatal
    assert "no numeric tolerance bound" in catalog.fatal_diagnostics[0].message


def test_v07_clean_catalog_passes_runner_validation() -> None:
    """A structurally clean catalog produces no runner diagnostics."""
    result = load_manifest_file(FIXTURES / "benchmarks_valid.json")

    assert validate_manifests(result.manifests).items == ()
