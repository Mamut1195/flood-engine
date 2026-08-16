"""Canonical hashing for immutable domain models.

Implements the conceptual hash required by M1-T02 over the canonicalization
rules of ``mamut-flood-docs/DATA_MODEL.md`` section 22. The result is a
structure/value digest for in-memory domain models; it is not an asset,
path, or project reproducibility claim (that scope remains deferred by the
architecture design §12).
"""

from __future__ import annotations

import hashlib
import json

from pydantic import BaseModel


def canonical_json(
    model: BaseModel,
    *,
    exclude_fields: frozenset[str] = frozenset(),
) -> str:
    """Return the canonical JSON text of a domain model.

    Canonicalization rules (M1-T02 spec §2): JSON-compatible dump, sorted
    keys, compact separators, and the CPython shortest-roundtrip float
    representation. Field exclusion is always explicit; the default excludes
    nothing.
    """
    payload = model.model_dump(mode="json")
    if exclude_fields:
        payload = {
            key: value for key, value in payload.items() if key not in exclude_fields
        }
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )


def canonical_hash(
    model: BaseModel,
    *,
    exclude_fields: frozenset[str] = frozenset(),
) -> str:
    """Return the SHA-256 hex digest of the model's canonical JSON text."""
    canonical_text = canonical_json(model, exclude_fields=exclude_fields)
    return hashlib.sha256(canonical_text.encode("utf-8")).hexdigest()


__all__ = ["canonical_hash", "canonical_json"]
