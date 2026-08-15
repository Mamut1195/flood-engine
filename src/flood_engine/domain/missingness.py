"""Explicit missingness states for input definitions."""

from __future__ import annotations

from enum import StrEnum


class Missingness(StrEnum):
    """Why an input value is not available or not applicable."""

    MISSING = "missing"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"
    NOT_MEASURED = "not_measured"
    MASKED = "masked"


MissingnessStatus = Missingness
MissingnessType = Missingness
MissingReason = Missingness


__all__ = ["MissingReason", "Missingness", "MissingnessStatus", "MissingnessType"]
