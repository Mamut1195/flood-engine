"""Deterministic quality control for raw rainfall series (M2-T01 spec §3).

The QC inspects a frozen ``RainfallSeries`` and returns an immutable report.
It never deletes, fills, reorders, or corrects a raw value: findings are
counted and diagnosed, and the input remains byte-for-byte intact. All
findings use the closed boundary code ``FE-BOUNDARY-001``; the diagnostic
catalog is not extended.
"""

from __future__ import annotations

from datetime import datetime
from itertools import pairwise

from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.domain import RainfallQCReport, RainfallSeries


def _finding(
    *,
    severity: Severity,
    message: str,
    remediation: str,
    series_id: str,
    field: str,
) -> Diagnostic:
    """Create one bounded boundary diagnostic for a QC finding category."""
    return Diagnostic(
        code=FoundationDiagnosticCode.BOUNDARY_INVALID_INPUT,
        severity=severity,
        message=message,
        remediation=remediation,
        entity_id=series_id,
        field=field,
    )


def check_rainfall_series(series: RainfallSeries) -> RainfallQCReport:
    """Return the deterministic QC report for one raw rainfall series.

    Duplicates and out-of-order pairs are errors; missing, negative, gap, and
    sub-nominal findings are warnings; an undeclared nominal step yields one
    informational note because gaps are never inferred by heuristic.
    """
    timestamps = series.timestamps
    values = series.values

    seen_timestamps: dict[datetime, int] = {}
    first_duplicate_index: int | None = None
    duplicate_extra = 0
    for index, timestamp in enumerate(timestamps):
        occurrences = seen_timestamps.get(timestamp, 0)
        if occurrences > 0:
            duplicate_extra += 1
            if first_duplicate_index is None:
                first_duplicate_index = index
        seen_timestamps[timestamp] = occurrences + 1

    out_of_order_count = 0
    first_out_of_order_index: int | None = None
    for index, (earlier, later) in enumerate(pairwise(timestamps), start=1):
        if later < earlier:
            out_of_order_count += 1
            if first_out_of_order_index is None:
                first_out_of_order_index = index

    missing_count = 0
    first_missing_index: int | None = None
    negative_count = 0
    first_negative_index: int | None = None
    for index, observation in enumerate(values):
        if observation is None:
            missing_count += 1
            if first_missing_index is None:
                first_missing_index = index
        elif observation.value_si < 0:
            negative_count += 1
            if first_negative_index is None:
                first_negative_index = index

    is_monotonic = duplicate_extra == 0 and out_of_order_count == 0

    gaps_evaluated = series.nominal_step is not None and is_monotonic
    gap_count = 0
    sub_step_count = 0
    first_gap_index: int | None = None
    first_sub_step_index: int | None = None
    if gaps_evaluated:
        assert series.nominal_step is not None
        nominal_seconds = series.nominal_step.value_si
        for index, (earlier, later) in enumerate(pairwise(timestamps), start=1):
            interval_seconds = (later - earlier).total_seconds()
            if interval_seconds > nominal_seconds:
                gap_count += 1
                if first_gap_index is None:
                    first_gap_index = index
            elif interval_seconds < nominal_seconds:
                sub_step_count += 1
                if first_sub_step_index is None:
                    first_sub_step_index = index

    is_uniform = (
        gaps_evaluated and is_monotonic and gap_count == 0 and (sub_step_count == 0)
    )

    diagnostics: list[Diagnostic] = []
    if duplicate_extra > 0:
        diagnostics.append(
            _finding(
                severity=Severity.ERROR,
                message=(
                    f"rainfall series has {duplicate_extra} duplicate timestamp "
                    f"occurrence(s); first at index {first_duplicate_index}"
                ),
                remediation="supply one observation per timestamp",
                series_id=series.series_id,
                field="timestamps",
            )
        )
    if out_of_order_count > 0:
        diagnostics.append(
            _finding(
                severity=Severity.ERROR,
                message=(
                    f"rainfall series has {out_of_order_count} out-of-order "
                    f"pair(s); first at index {first_out_of_order_index}"
                ),
                remediation="supply timestamps in non-decreasing observation order",
                series_id=series.series_id,
                field="timestamps",
            )
        )
    if missing_count > 0:
        diagnostics.append(
            _finding(
                severity=Severity.WARNING,
                message=(
                    f"rainfall series has {missing_count} missing value(s); "
                    f"first at index {first_missing_index}"
                ),
                remediation="review the missing observations before use",
                series_id=series.series_id,
                field="values",
            )
        )
    if negative_count > 0:
        diagnostics.append(
            _finding(
                severity=Severity.WARNING,
                message=(
                    f"rainfall series has {negative_count} negative "
                    f"intensity value(s); first at index {first_negative_index}"
                ),
                remediation="review the negative intensities before use",
                series_id=series.series_id,
                field="values",
            )
        )
    if gap_count > 0:
        diagnostics.append(
            _finding(
                severity=Severity.WARNING,
                message=(
                    f"rainfall series has {gap_count} gap(s) larger than the "
                    f"declared nominal step; first at index {first_gap_index}"
                ),
                remediation="review the recording gaps before use",
                series_id=series.series_id,
                field="timestamps",
            )
        )
    if sub_step_count > 0:
        diagnostics.append(
            _finding(
                severity=Severity.WARNING,
                message=(
                    f"rainfall series has {sub_step_count} interval(s) shorter "
                    f"than the declared nominal step; first at index "
                    f"{first_sub_step_index}"
                ),
                remediation="review the irregular intervals before use",
                series_id=series.series_id,
                field="timestamps",
            )
        )
    if series.nominal_step is None:
        diagnostics.append(
            _finding(
                severity=Severity.INFO,
                message=(
                    "rainfall series declares no nominal step; gap evaluation "
                    "is unavailable and was skipped"
                ),
                remediation="declare the recording nominal_step to enable gap QC",
                series_id=series.series_id,
                field="nominal_step",
            )
        )

    return RainfallQCReport(
        series_id=series.series_id,
        observation_count=len(timestamps),
        missing_count=missing_count,
        negative_count=negative_count,
        duplicate_timestamp_count=duplicate_extra,
        out_of_order_count=out_of_order_count,
        gap_count=gap_count,
        sub_step_count=sub_step_count,
        gaps_evaluated=gaps_evaluated,
        is_monotonic=is_monotonic,
        is_uniform=is_uniform,
        diagnostics=DiagnosticCollection(diagnostics=tuple(diagnostics)),
    )


__all__ = ["check_rainfall_series"]
