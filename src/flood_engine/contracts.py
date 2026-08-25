"""Versioned call contracts for the operations published to MAMUT.

Contracts are versioned by name (``"rainfall-qc.v1"``), never "the API". A
new version is additive: once shipped, ``v1`` stays byte-stable.

What these models are, and what the domain models are not
--------------------------------------------------------
The scientific package already owns *domain* models -- ``RainfallSeries``,
``ExtractionRecipe``, ``CanonicalQuantity``. Each of those is **one argument**
of one function, not the set of arguments of a call. A caller that only has
the domain models still has to know that ``aggregate_rainfall_series`` takes
a series plus a target step plus a new identity plus two optional labels, and
that knowledge lived nowhere machine-readable.

Each model below is that missing thing: the complete, validated argument list
of exactly one published operation, with ``extra="forbid"`` so a misspelled
argument comes back named instead of silently falling back to a default.

Why every field is named after a parameter, and why there is no
``contract_version`` field
--------------------------------------------------------------
The generic caller validates the arguments against the contract and then
spreads the validated model over the function's keyword arguments, field by
field. That makes two properties load-bearing:

1. **A field name is a parameter name.** ``RainfallAggregateV1.target_step``
   exists because ``aggregate_rainfall_series`` has a ``target_step``
   parameter. A field with no matching parameter arrives anyway and raises a
   ``TypeError`` that names it.
2. **A field is not metadata.** Sibling engines carry their contract version
   as a literal *field* because their functions take the whole contract as a
   single argument. Here the fields become keyword arguments, so a
   ``contract_version`` field would be handed to a physics function that has
   no such parameter. The version therefore lives on the class as
   ``CONTRACT_VERSION`` -- a ``ClassVar``, invisible to pydantic's field set
   and to the call -- and reaches callers through ``capabilities()``.

``tests/contract/test_mamut_boundary.py`` enforces the field-to-parameter
correspondence for all six operations, so a renamed parameter breaks a test
instead of a call.
"""

from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field

from flood_engine.domain import ExtractionRecipe, RainfallSeries
from flood_engine.units import CanonicalQuantity


class _BoundaryModel(BaseModel):
    """Pydantic policy shared by every model that crosses the MAMUT boundary."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


class _CallContract(_BoundaryModel):
    """Base of the published call contracts.

    ``CONTRACT_VERSION`` is a ``ClassVar`` and never a field: see the module
    docstring for why a field here would become a keyword argument.
    """

    CONTRACT_VERSION: ClassVar[str]


class RainfallQCV1(_CallContract):
    """Arguments of the deterministic rainfall series quality control."""

    CONTRACT_VERSION: ClassVar[str] = "rainfall-qc.v1"

    series: RainfallSeries = Field(
        description=(
            "The raw rainfall series to inspect, exactly as supplied. It is "
            "never modified: findings are counted and diagnosed."
        )
    )


class RainfallAggregateV1(_CallContract):
    """Arguments of the temporal aggregation of a clean rainfall series."""

    CONTRACT_VERSION: ClassVar[str] = "rainfall-aggregate.v1"

    series: RainfallSeries = Field(
        description=(
            "The source series. It must be QC-clean, uniform, and declare a "
            "nominal step; a dirty source is rejected, never cleaned."
        )
    )
    target_step: CanonicalQuantity = Field(
        description=(
            "Target recording step, a duration quantity that is an integer "
            "multiple (at least two) of the source nominal step."
        )
    )
    new_series_id: str = Field(
        description="Identity of the derived series in the provenance graph."
    )
    name: str | None = Field(
        default=None, description="Optional human-readable name of the derived series."
    )
    label: str | None = Field(
        default=None,
        description="Optional label of the derived node in the provenance graph.",
    )


class AnnualMaximaV1(_CallContract):
    """Arguments of the annual maxima extraction."""

    CONTRACT_VERSION: ClassVar[str] = "annual-maxima.v1"

    series: RainfallSeries = Field(
        description=(
            "The source series. Quality findings do not block extraction "
            "because no value is ever corrected."
        )
    )
    recipe: ExtractionRecipe = Field(
        description=(
            "The caller-declared extraction rules: water year start month, "
            "completeness threshold, and incomplete-year policy. Nothing here "
            "has a default."
        )
    )
    result_id: str = Field(
        description="Identity of the extraction result in the provenance graph."
    )
    name: str | None = Field(
        default=None, description="Optional human-readable name of the result."
    )
    label: str | None = Field(
        default=None,
        description="Optional label of the result node in the provenance graph.",
    )


class GumbelFitV1(_CallContract):
    """Arguments of the Gumbel fit by L-moments."""

    CONTRACT_VERSION: ClassVar[str] = "gumbel-fit.v1"

    values: tuple[CanonicalQuantity, ...] = Field(
        description=(
            "The frequency sample, as rainfall intensity quantities. Order "
            "does not matter; at least two observations are required."
        )
    )


class GevFitV1(_CallContract):
    """Arguments of the GEV fit by L-moments."""

    CONTRACT_VERSION: ClassVar[str] = "gev-fit.v1"

    values: tuple[CanonicalQuantity, ...] = Field(
        description=(
            "The frequency sample, as rainfall intensity quantities. Order "
            "does not matter; at least three observations are required."
        )
    )


class LognormalFitV1(_CallContract):
    """Arguments of the lognormal fit by moments of the log-transformed variate."""

    CONTRACT_VERSION: ClassVar[str] = "lognormal-fit.v1"

    values: tuple[CanonicalQuantity, ...] = Field(
        description=(
            "The frequency sample, as rainfall intensity quantities. Every "
            "observation must be strictly positive."
        )
    )


PUBLISHED_CONTRACTS: tuple[type[_CallContract], ...] = (
    RainfallQCV1,
    RainfallAggregateV1,
    AnnualMaximaV1,
    GumbelFitV1,
    GevFitV1,
    LognormalFitV1,
)
"""Every call contract this build ships, in the order the descriptor lists them."""

CONTRACTS: tuple[str, ...] = tuple(
    contract.CONTRACT_VERSION for contract in PUBLISHED_CONTRACTS
)
"""Contract version names, derived from the classes so they cannot be restated wrong."""

OPERATIONS: tuple[str, ...] = (
    "hidrologia.qc_serie_lluvia",
    "hidrologia.agregacion_serie_lluvia",
    "hidrologia.maximos_anuales",
    "hidrologia.ajuste_gumbel",
    "hidrologia.ajuste_gev",
    "hidrologia.ajuste_lognormal",
)
"""The MAMUT operation names, in the same order as :data:`PUBLISHED_CONTRACTS`."""

EMPTY_NAMESPACES: tuple[str, ...] = (
    "hydrology.idf",
    "hydrology.design_storm",
    "hydrology.concentration_time",
    "hydrology.losses",
    "hydrology.runoff",
    "hydrology.hydrographs",
    "hydrology.routing",
    "hydraulics.open_channel",
    "hydraulics.structures",
    "calibration",
    "uncertainty",
)
"""Namespaces that exist in the tree and compute nothing yet.

Published on purpose. A caller that can read *what is missing* asks a
different question than one that only sees what is present, and the
descriptor's ``does_not`` says the same thing in prose.
"""

WORKED_EXAMPLE_BACKED_OPERATIONS: tuple[str, ...] = ()
"""Operations that reproduce a published worked example with its source cited.

Empty, and stated rather than omitted. The expected values of the frequency
suite were derived through an independent computation path and recorded in
``docs/verification/M2-T03.md``, which satisfies this repository's own rule
that expected values never come from the implementation under test -- but it
is not a worked example from a code or a textbook with edition, page, or
table. No operation may be listed here without that citation.
"""


class Capabilities(_BoundaryModel):
    """What this build supports, as data.

    Everything here is derived from a module-level constant instead of being
    restated, so a contract or an operation cannot ship without appearing.
    """

    engine: str = "flood-engine"
    version: str
    contract_versions: tuple[str, ...] = CONTRACTS
    operations: tuple[str, ...] = OPERATIONS
    empty_namespaces: tuple[str, ...] = EMPTY_NAMESPACES
    worked_example_backed_operations: tuple[str, ...] = WORKED_EXAMPLE_BACKED_OPERATIONS


__all__ = [
    "CONTRACTS",
    "EMPTY_NAMESPACES",
    "OPERATIONS",
    "PUBLISHED_CONTRACTS",
    "WORKED_EXAMPLE_BACKED_OPERATIONS",
    "AnnualMaximaV1",
    "Capabilities",
    "GevFitV1",
    "GumbelFitV1",
    "LognormalFitV1",
    "RainfallAggregateV1",
    "RainfallQCV1",
]
