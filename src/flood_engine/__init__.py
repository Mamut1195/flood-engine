"""flood-engine: deterministic, in-memory hydrology engine.

Public API:
    capabilities, check_rainfall_series, aggregate_rainfall_series,
    extract_annual_maxima, fit_gumbel_lmoments, fit_gev_lmoments,
    fit_lognormal_moments

The six functions above are the ones the MAMUT descriptor names, and this
module is where a generic caller looks for them: a name that is not exported
here does not exist for that caller, however complete its implementation is.
Their argument lists live in :mod:`flood_engine.contracts`.

Importing this package still performs no I/O and computes nothing. It binds
names that already existed in the scientific namespaces; the Pint registry is
created on first boundary use, not here.
"""

from __future__ import annotations

from flood_engine._version import __version__
from flood_engine.contracts import (
    CONTRACTS,
    EMPTY_NAMESPACES,
    OPERATIONS,
    WORKED_EXAMPLE_BACKED_OPERATIONS,
    AnnualMaximaV1,
    Capabilities,
    GevFitV1,
    GumbelFitV1,
    LognormalFitV1,
    RainfallAggregateV1,
    RainfallQCV1,
)
from flood_engine.diagnostics import (
    Diagnostic,
    DiagnosticCollection,
    FoundationDiagnosticCode,
    Severity,
)
from flood_engine.domain import (
    AnnualMaximaEntry,
    AnnualMaximaResult,
    ExtractionKind,
    ExtractionRecipe,
    IncompleteYearPolicy,
    RainfallQCReport,
    RainfallSeries,
)
from flood_engine.hydrology.frequency import (
    GevDistribution,
    GumbelDistribution,
    LognormalDistribution,
    fit_gev_lmoments,
    fit_gumbel_lmoments,
    fit_lognormal_moments,
)
from flood_engine.hydrology.rainfall import (
    aggregate_rainfall_series,
    check_rainfall_series,
    extract_annual_maxima,
    water_year_label,
)
from flood_engine.provenance import (
    Origin,
    ProvenanceEdge,
    ProvenanceGraph,
    ProvenanceNode,
    ProvenanceNodeKind,
    SourceReference,
)
from flood_engine.units import CanonicalQuantity, QuantityDisplay, QuantityKind


def capabilities() -> Capabilities:
    """Declare what this build supports.

    Every list is derived from :mod:`flood_engine.contracts`, not restated,
    so a new contract or operation cannot ship without appearing here -- and
    neither can a worked-example citation that nobody wrote.
    """
    return Capabilities(version=__version__)


__all__ = [
    "CONTRACTS",
    "EMPTY_NAMESPACES",
    "OPERATIONS",
    "WORKED_EXAMPLE_BACKED_OPERATIONS",
    "AnnualMaximaEntry",
    "AnnualMaximaResult",
    "AnnualMaximaV1",
    "CanonicalQuantity",
    "Capabilities",
    "Diagnostic",
    "DiagnosticCollection",
    "ExtractionKind",
    "ExtractionRecipe",
    "FoundationDiagnosticCode",
    "GevDistribution",
    "GevFitV1",
    "GumbelDistribution",
    "GumbelFitV1",
    "IncompleteYearPolicy",
    "LognormalDistribution",
    "LognormalFitV1",
    "Origin",
    "ProvenanceEdge",
    "ProvenanceGraph",
    "ProvenanceNode",
    "ProvenanceNodeKind",
    "QuantityDisplay",
    "QuantityKind",
    "RainfallAggregateV1",
    "RainfallQCReport",
    "RainfallQCV1",
    "RainfallSeries",
    "Severity",
    "SourceReference",
    "__version__",
    "aggregate_rainfall_series",
    "capabilities",
    "check_rainfall_series",
    "extract_annual_maxima",
    "fit_gev_lmoments",
    "fit_gumbel_lmoments",
    "fit_lognormal_moments",
    "water_year_label",
]
