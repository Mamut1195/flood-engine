"""M1-T06 contract tests for the benchmark runner and CLI.

Expectations are structural: pass/fail/error reporting under per-case
tolerances and CLI exit codes. No scientific case participates.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from flood_engine.adapters.benchmarks.cases import get_case
from flood_engine.adapters.benchmarks.loader import (
    BenchmarkExpected,
    BenchmarkManifest,
    BenchmarkReferenceType,
    BenchmarkTolerance,
)
from flood_engine.adapters.benchmarks.runner import (
    BenchmarkStatus,
    run_benchmark,
)
from flood_engine.adapters.cli.main import main
from flood_engine.units import CanonicalQuantity, QuantityKind

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFESTS = PROJECT_ROOT / "benchmarks" / "manifests"


def _manifest(
    *,
    case_id: str = "foundation.identity.v1",
    expected_value: object = 5400.0,
    absolute: float | None = None,
    relative: float | None = None,
) -> BenchmarkManifest:
    return BenchmarkManifest(
        manifest_id="foundation-runner-case",
        case_id=case_id,
        quantity="duration",
        reference_type=BenchmarkReferenceType.ANALYTICAL,
        source="flood-engine M1-T06 runner tests",
        tolerance=BenchmarkTolerance(
            absolute=absolute,
            relative=relative,
            reason="Synthetic structural tolerance for runner tests.",
        ),
        expected=BenchmarkExpected(value=expected_value),
    )


def test_m1t06_identity_case_passes_within_tolerance() -> None:
    """The identity case demonstrates pass reporting."""
    case = get_case("foundation.identity.v1")
    assert case is not None

    outcome = run_benchmark(_manifest(absolute=1e-9), case=case)

    assert outcome.status is BenchmarkStatus.PASS


def test_m1t06_offset_case_fails_beyond_tolerance() -> None:
    """The offset case demonstrates fail reporting with the delta."""
    case = get_case("foundation.offset.v1")
    assert case is not None
    manifest = _manifest(case_id="foundation.offset.v1", absolute=1e-9)

    outcome = run_benchmark(manifest, case=case)

    assert outcome.status is BenchmarkStatus.FAIL
    assert "exceeds the declared tolerance" in outcome.message


def test_m1t06_offset_case_passes_when_tolerance_covers_it() -> None:
    """A case-specific tolerance larger than the offset passes."""
    case = get_case("foundation.offset.v1")
    assert case is not None
    manifest = _manifest(case_id="foundation.offset.v1", absolute=0.75)

    outcome = run_benchmark(manifest, case=case)

    assert outcome.status is BenchmarkStatus.PASS


def test_m1t06_relative_tolerance_is_enforced() -> None:
    """Relative bounds are evaluated against the expected magnitude."""
    case = get_case("foundation.offset.v1")
    assert case is not None

    failing = _manifest(case_id="foundation.offset.v1", relative=1e-6)
    assert run_benchmark(failing, case=case).status is BenchmarkStatus.FAIL

    covering = _manifest(case_id="foundation.offset.v1", relative=1e-3)
    assert run_benchmark(covering, case=case).status is BenchmarkStatus.PASS


def test_m1t06_zero_expected_with_relative_bound_is_an_error() -> None:
    """Relative tolerance is undefined for a zero expected value."""
    case = get_case("foundation.identity.v1")
    assert case is not None
    manifest = _manifest(expected_value=0.0, relative=1e-6)

    outcome = run_benchmark(manifest, case=case)

    assert outcome.status is BenchmarkStatus.ERROR
    assert "undefined for a zero expected value" in outcome.message


def test_m1t06_quantity_kind_mismatch_is_an_error() -> None:
    """Canonical quantities must match kinds before comparison."""

    def mismatched_length(manifest: BenchmarkManifest) -> object:
        return CanonicalQuantity(value_si=5400.0, quantity=QuantityKind.LENGTH)

    manifest = _manifest(
        expected_value=CanonicalQuantity(
            value_si=5400.0, quantity=QuantityKind.DURATION
        ),
        absolute=1e-9,
    )

    outcome = run_benchmark(manifest, case=mismatched_length)

    assert outcome.status is BenchmarkStatus.ERROR
    assert "quantity kinds differ" in outcome.message


def test_m1t06_nonnumeric_values_use_exact_equality() -> None:
    """Strings compare exactly; no tolerance applies."""

    def text_case(manifest: BenchmarkManifest) -> object:
        return manifest.expected.value

    manifest = _manifest(expected_value="synthetic-label", absolute=None)

    outcome = run_benchmark(manifest, case=text_case)

    assert outcome.status is BenchmarkStatus.PASS


def test_m1t06_case_exceptions_are_reported_not_swallowed() -> None:
    """A raising case produces an error outcome with the exception type."""

    def raising_case(manifest: BenchmarkManifest) -> object:
        raise ValueError("synthetic case failure")

    outcome = run_benchmark(_manifest(), case=raising_case)

    assert outcome.status is BenchmarkStatus.ERROR
    assert "ValueError" in outcome.message


@pytest.mark.parametrize(
    ("document", "expected_exit"),
    [
        ("foundation_identity.json", 0),
        ("foundation_offset.json", 1),
    ],
)
def test_m1t06_cli_reports_pass_and_fail(
    document: str,
    expected_exit: int,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The CLI executes documents and encodes outcomes in exit codes."""
    exit_code = main(["benchmark", "run", str(MANIFESTS / document)])
    captured = capsys.readouterr()

    assert exit_code == expected_exit
    report = json.loads(captured.out)
    assert report["status"] == "completed"
    expected_status = "pass" if expected_exit == 0 else "fail"
    assert report["results"][0]["status"] == expected_status


def test_m1t06_cli_reports_unknown_cases_as_errors(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An unregistered case_id becomes an error outcome, exit code 1."""
    document = tmp_path / "unknown_case.json"
    document.write_text(
        json.dumps(
            {
                "manifests": [
                    {
                        "manifest_id": "unknown-case-001",
                        "case_id": "foundation.does_not_exist",
                        "quantity": "duration",
                        "reference_type": "analytical",
                        "source": "M1-T06 runner tests",
                        "tolerance": {
                            "absolute": 1e-9,
                            "reason": "Synthetic structural tolerance.",
                        },
                        "expected": {"value": 1.0},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    exit_code = main(["benchmark", "run", str(document)])
    captured = capsys.readouterr()

    assert exit_code == 1
    report = json.loads(captured.out)
    assert report["results"][0]["status"] == "error"
    assert "unknown case_id" in report["results"][0]["message"]


def test_m1t06_cli_malformed_document_returns_load_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Fatal load diagnostics prevent execution and return exit code 2."""
    missing = MANIFESTS / "does_not_exist.json"

    exit_code = main(["benchmark", "run", str(missing)])
    captured = capsys.readouterr()

    assert exit_code == 2
    report = json.loads(captured.out)
    assert report["status"] == "load_error"
    assert report["diagnostics"]
