"""Watershed and subbasin entities without GIS geometry.

A watershed is identity plus canonical quantities plus provenance. Geometry
belongs to application geo services (M4); this foundation never stores
raster or vector shapes.
"""

from __future__ import annotations

from pydantic import field_validator, model_validator

from flood_engine.diagnostics import DiagnosticCollection, merge_collections
from flood_engine.provenance import ProvenanceGraph
from flood_engine.units import CanonicalQuantity, QuantityKind

from .entity_base import EntityModel, entity_node_diagnostic
from .missingness import Missingness


class Watershed(EntityModel):
    """A delineated watershed with traceable characteristics."""

    watershed_id: str
    name: str
    area: CanonicalQuantity
    main_channel_length: CanonicalQuantity | None = None
    missingness: Missingness | None = None
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @field_validator("watershed_id", "name")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject incomplete watershed identity or description."""
        if not value:
            raise ValueError("watershed identity text must not be empty")
        return value

    @model_validator(mode="after")
    def _validate_quantities_and_provenance(self) -> Watershed:
        """Enforce quantity kinds, missingness rules, and graph membership."""
        if self.area.quantity is not QuantityKind.AREA:
            raise ValueError("watershed area must carry the area quantity kind")
        if self.main_channel_length is not None and (
            self.main_channel_length.quantity is not QuantityKind.LENGTH
        ):
            raise ValueError("main channel length must carry the length quantity kind")
        if self.main_channel_length is None and self.missingness is None:
            raise ValueError(
                "an absent main channel length requires an explicit missingness"
            )
        if self.main_channel_length is not None and self.missingness is not None:
            raise ValueError(
                "a present main channel length cannot also carry missingness"
            )

        generated = []
        if not self.provenance.contains_node(self.watershed_id):
            generated.append(
                entity_node_diagnostic(entity_id=self.watershed_id, label="watershed")
            )
        object.__setattr__(
            self,
            "diagnostics",
            merge_collections(
                self.diagnostics,
                DiagnosticCollection(diagnostics=tuple(generated)),
            ),
        )
        return self

    @property
    def is_valid(self) -> bool:
        """Whether the watershed has no fatal structural diagnostic."""
        return not self.diagnostics.has_fatal


class Subbasin(EntityModel):
    """A subbasin belonging to one watershed."""

    subbasin_id: str
    watershed_id: str
    name: str
    area: CanonicalQuantity
    provenance: ProvenanceGraph
    diagnostics: DiagnosticCollection = DiagnosticCollection()

    @field_validator("subbasin_id", "watershed_id", "name")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject incomplete subbasin identity fields."""
        if not value:
            raise ValueError("subbasin identity text must not be empty")
        return value

    @model_validator(mode="after")
    def _validate_quantities_and_provenance(self) -> Subbasin:
        """Enforce the area kind and graph membership."""
        if self.area.quantity is not QuantityKind.AREA:
            raise ValueError("subbasin area must carry the area quantity kind")

        generated = []
        if not self.provenance.contains_node(self.subbasin_id):
            generated.append(
                entity_node_diagnostic(entity_id=self.subbasin_id, label="subbasin")
            )
        object.__setattr__(
            self,
            "diagnostics",
            merge_collections(
                self.diagnostics,
                DiagnosticCollection(diagnostics=tuple(generated)),
            ),
        )
        return self

    @property
    def is_valid(self) -> bool:
        """Whether the subbasin has no fatal structural diagnostic."""
        return not self.diagnostics.has_fatal


__all__ = ["Subbasin", "Watershed"]
