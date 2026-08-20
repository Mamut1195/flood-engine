"""Rainfall series quality control, aggregation, and extremes (M2-T01/T02)."""

from .aggregation import aggregate_rainfall_series
from .extremes import extract_annual_maxima, water_year_label
from .qc import check_rainfall_series

__all__ = [
    "aggregate_rainfall_series",
    "check_rainfall_series",
    "extract_annual_maxima",
    "water_year_label",
]
