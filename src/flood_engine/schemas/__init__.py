"""Canonical schema roots and deterministic in-memory schema export.

The schema owner publishes JSON Schema for the frozen domain models. Any
filesystem persistence belongs to adapters, never to this namespace.
"""

from .export import SchemaDocument, export_foundation_schemas, export_model_schema
from .models import (
    DEFERRED_DIMENSIONAL_MODELS,
    DEFERRED_DIMENSIONAL_REASON,
    FOUNDATION_SCHEMA_MODELS,
    FOUNDATION_SCHEMA_VERSION,
    SchemaManifest,
    build_schema_manifest,
)

__all__ = [
    "DEFERRED_DIMENSIONAL_MODELS",
    "DEFERRED_DIMENSIONAL_REASON",
    "FOUNDATION_SCHEMA_MODELS",
    "FOUNDATION_SCHEMA_VERSION",
    "SchemaDocument",
    "SchemaManifest",
    "build_schema_manifest",
    "export_foundation_schemas",
    "export_model_schema",
]
