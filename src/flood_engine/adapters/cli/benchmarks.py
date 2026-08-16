"""CLI handler: benchmark document execution and JSON reporting.

The handler composes the benchmark adapters: it loads a manifest document,
executes every registered case, and presents a JSON report. It owns no
comparison logic and no tolerance of its own.
"""

from __future__ import annotations

import json
from typing import Any

from flood_engine.adapters.benchmarks.cases import get_case
from flood_engine.adapters.benchmarks.loader import load_manifest_file
from flood_engine.adapters.benchmarks.runner import (
    BenchmarkOutcome,
    BenchmarkStatus,
    run_benchmark,
)


def run_benchmark_document(document_path: str) -> int:
    """Load, validate, and execute a benchmark document.

    Exit codes: 0 every manifest passed; 1 at least one fail/error; 2 fatal
    load diagnostics prevented execution.
    """
    result = load_manifest_file(document_path)
    if result.diagnostics.has_fatal:
        report: dict[str, Any] = {
            "status": "load_error",
            "diagnostics": [
                diagnostic.model_dump(mode="json")
                for diagnostic in result.diagnostics.items
            ],
        }
        print(json.dumps(report, indent=2, sort_keys=True))
        return 2

    outcomes: list[BenchmarkOutcome] = []
    for manifest in result.manifests:
        case = get_case(manifest.case_id)
        if case is None:
            outcomes.append(
                BenchmarkOutcome(
                    manifest_id=manifest.manifest_id,
                    status=BenchmarkStatus.ERROR,
                    message=f"unknown case_id: {manifest.case_id}",
                )
            )
            continue
        outcomes.append(run_benchmark(manifest, case=case))

    report = {
        "status": "completed",
        "results": [outcome.model_dump(mode="json") for outcome in outcomes],
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    if all(outcome.status is BenchmarkStatus.PASS for outcome in outcomes):
        return 0
    return 1


__all__ = ["run_benchmark_document"]
