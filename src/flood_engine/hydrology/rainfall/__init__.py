"""Rainfall series quality control and deterministic aggregation (M2-T01)."""

from .aggregation import aggregate_rainfall_series
from .qc import check_rainfall_series

__all__ = ["aggregate_rainfall_series", "check_rainfall_series"]
