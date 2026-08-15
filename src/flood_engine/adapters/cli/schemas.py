"""Filesystem writer for the canonical foundation JSON Schema artifacts.

This module is the single place where the schema export leaves memory. It
receives the deterministic in-memory documents from ``flood_engine.schemas``
and writes them in a stable, repeatable layout. The pure exporter never
touches the filesystem; only this adapter does.
"""

from __future__ import annotations

import json
from pathlib import Path

from flood_engine.schemas import (
    SchemaDocument,
    build_schema_manifest,
    export_foundation_schemas,
)

#: Artifact name for the exported schema manifest.
MANIFEST_FILE_NAME = "manifest.json"


def schema_file_name(document: SchemaDocument) -> str:
    """Return the deterministic artifact name for one schema document."""
    return f"{document.name}.schema.json"


def write_foundation_schemas(output_directory: str | Path) -> tuple[Path, ...]:
    """Write every foundation schema artifact plus the manifest.

    Files are written as UTF-8 with LF endings and canonical key ordering so
    repeated generation is byte-identical across platforms. Existing
    artifacts are overwritten and directories are created as needed.
    """
    target = Path(output_directory)
    target.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    for document in export_foundation_schemas():
        artifact_path = target / schema_file_name(document)
        artifact_path.write_text(
            document.json_schema + "\n",
            encoding="utf-8",
            newline="\n",
        )
        written.append(artifact_path)

    manifest = build_schema_manifest()
    manifest_text = (
        json.dumps(
            manifest.model_dump(),
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
        )
        + "\n"
    )
    manifest_path = target / MANIFEST_FILE_NAME
    manifest_path.write_text(manifest_text, encoding="utf-8", newline="\n")
    written.append(manifest_path)

    return tuple(written)


__all__ = ["MANIFEST_FILE_NAME", "schema_file_name", "write_foundation_schemas"]
