"""Immutable foundation diagnostics and the in-memory fatal gate."""

from .catalog import (
    FOUNDATION_CODES,
    FOUNDATION_DIAGNOSTIC_CATALOG,
    FOUNDATION_DIAGNOSTIC_CODES,
    DiagnosticCode,
    DiagnosticCodeDefinition,
    DiagnosticFamily,
    FoundationDiagnosticCode,
    get_code_definition,
)
from .collection import DiagnosticCollection, FatalGate, merge_collections
from .model import SEVERITY_ORDER, Diagnostic, Severity

__all__ = [
    "FOUNDATION_CODES",
    "FOUNDATION_DIAGNOSTIC_CATALOG",
    "FOUNDATION_DIAGNOSTIC_CODES",
    "SEVERITY_ORDER",
    "Diagnostic",
    "DiagnosticCode",
    "DiagnosticCodeDefinition",
    "DiagnosticCollection",
    "DiagnosticFamily",
    "FatalGate",
    "FoundationDiagnosticCode",
    "Severity",
    "get_code_definition",
    "merge_collections",
]
