"""Deterministic in-memory JSON Schema export for the foundation roots.

This module never touches the filesystem; adapters own any persistence. The
export returns frozen ``SchemaDocument`` values whose text is produced with
canonical key ordering so repeated exports are identical.
"""

from __future__ import annotations

import json

from pydantic import BaseModel, ConfigDict, field_validator

from .models import FOUNDATION_SCHEMA_MODELS, FOUNDATION_SCHEMA_VERSION


class SchemaDocument(BaseModel):
    """One exported schema artifact held fully in memory."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    name: str
    schema_version: str
    json_schema: str

    @field_validator("name", "schema_version", "json_schema")
    @classmethod
    def _require_text(cls, value: str) -> str:
        """Reject a schema document without identity or content."""
        if not value:
            raise ValueError("schema document text must not be empty")
        return value


def export_model_schema(
    model: type[BaseModel], *, schema_version: str = FOUNDATION_SCHEMA_VERSION
) -> SchemaDocument:
    """Return the deterministic JSON Schema document for one root model.

    The text uses sorted keys and fixed indentation so two exports of the
    same model produce byte-identical values without any filesystem access.
    """
    schema_dictionary = model.model_json_schema()
    json_text = json.dumps(
        schema_dictionary,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
    )
    return SchemaDocument(
        name=model.__name__,
        schema_version=schema_version,
        json_schema=json_text,
    )


def export_foundation_schemas() -> tuple[SchemaDocument, ...]:
    """Return every foundation root schema in the declared deterministic order."""
    return tuple(export_model_schema(model) for model in FOUNDATION_SCHEMA_MODELS)


__all__ = ["SchemaDocument", "export_foundation_schemas", "export_model_schema"]
