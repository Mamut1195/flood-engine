"""Immutable in-memory method contracts for the foundation registry.

A method contract is a structural description of a future scientific method's
declared inputs and outputs. It carries no formula, coefficient, unit
conversion, applicability rule, or adopted design-code provision; those
remain blocked until a sourced method supplies them with references.
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class _ImmutableContractModel(BaseModel):
    """Pydantic v2 policy shared by method contract values."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


class MethodRange(_ImmutableContractModel):
    """A structural numeric bound pair for one declared input.

    A hard range is a structural limit; a recommended range documents the
    intended domain (HYDROLOGY_METHODS §24). Methods that later evaluate
    ranges emit diagnostics; this foundation only rejects malformed bounds.
    """

    lower: float | None = None
    upper: float | None = None

    @field_validator("lower", "upper")
    @classmethod
    def _require_finite_bound(cls, value: float | None) -> float | None:
        """Reject non-finite range bounds."""
        if value is not None and not math.isfinite(value):
            raise ValueError("range bounds must be finite")
        return value

    @model_validator(mode="after")
    def _require_consistent_bounds(self) -> MethodRange:
        """Reject ranges without bounds or with an inverted order."""
        if self.lower is None and self.upper is None:
            raise ValueError("a method range requires at least one bound")
        if (
            self.lower is not None
            and self.upper is not None
            and self.lower > self.upper
        ):
            raise ValueError("range lower bound must not exceed the upper bound")
        return self


class MethodInputSpec(_ImmutableContractModel):
    """One declared input of a method contract.

    ``quantity`` names the quantity kind as a caller-supplied label, for
    example ``length``. It is not parsed as a Pint unit and does not
    authorize any conversion; dimensional ingress remains owned by
    ``flood_engine.units``. Optional ranges are structural metadata.
    """

    input_id: str
    quantity: str
    hard_range: MethodRange | None = None
    recommended_range: MethodRange | None = None

    @field_validator("input_id", "quantity")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject an input declaration that cannot be identified."""
        if not value:
            raise ValueError("method input identity text must not be empty")
        return value


class MethodOutputSpec(_ImmutableContractModel):
    """One declared output of a method contract."""

    output_id: str
    quantity: str

    @field_validator("output_id", "quantity")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject an output declaration that cannot be identified."""
        if not value:
            raise ValueError("method output identity text must not be empty")
        return value


class MethodContract(_ImmutableContractModel):
    """Immutable input/output contract for one method identity.

    Every declared input is required by definition. The project contract does
    not allow a method to return a valid value while a mandatory parameter is
    missing, and this foundation deliberately has no optional default that
    could hide that rule. An absent input is expressed through the lifecycle
    ``Missingness`` vocabulary, never through a silent default.
    """

    method_id: str
    version: str
    inputs: tuple[MethodInputSpec, ...]
    outputs: tuple[MethodOutputSpec, ...]

    @field_validator("method_id", "version")
    @classmethod
    def _require_identity(cls, value: str) -> str:
        """Reject a contract without an explicit method identity."""
        if not value:
            raise ValueError("method identity text must not be empty")
        return value

    @field_validator("inputs")
    @classmethod
    def _require_unique_inputs(
        cls, value: tuple[MethodInputSpec, ...]
    ) -> tuple[MethodInputSpec, ...]:
        """Require at least one uniquely identified contract input."""
        if not value:
            raise ValueError("a method contract requires at least one input")
        input_ids = [spec.input_id for spec in value]
        if len(set(input_ids)) != len(input_ids):
            raise ValueError("method contract inputs must have unique identities")
        return value

    @field_validator("outputs")
    @classmethod
    def _require_unique_outputs(
        cls, value: tuple[MethodOutputSpec, ...]
    ) -> tuple[MethodOutputSpec, ...]:
        """Require at least one uniquely identified contract output."""
        if not value:
            raise ValueError("a method contract requires at least one output")
        output_ids = [spec.output_id for spec in value]
        if len(set(output_ids)) != len(output_ids):
            raise ValueError("method contract outputs must have unique identities")
        return value


__all__ = ["MethodContract", "MethodInputSpec", "MethodOutputSpec", "MethodRange"]
