"""M1-T02 contract tests for canonical hashing of frozen domain models.

The expectations are structural: stability, sensitivity, and explicit
exclusion. No scientific value participates.
"""

from __future__ import annotations

import hashlib
import json

from flood_engine.domain import canonical_hash, canonical_json
from flood_engine.provenance import SourceReference


def _reference(
    *,
    reference_id: str = "reference-hash",
    citation: str = "Synthetic in-memory reference for hashing.",
) -> SourceReference:
    return SourceReference(reference_id=reference_id, citation=citation)


def test_m1t02_identical_models_hash_identically() -> None:
    """Equal values produce equal canonical hashes, repeatedly."""
    first = _reference()
    second = _reference()

    assert canonical_hash(first) == canonical_hash(second)
    assert canonical_hash(first) == canonical_hash(first)


def test_m1t02_hash_changes_with_values() -> None:
    """A different citation or identity changes the digest."""
    base = _reference()

    assert canonical_hash(base) != canonical_hash(
        _reference(citation="A different synthetic citation.")
    )
    assert canonical_hash(base) != canonical_hash(
        _reference(reference_id="reference-other")
    )


def test_m1t02_canonical_text_is_sorted_and_compact() -> None:
    """Canonical JSON is key-sorted, compact, and JSON-stable."""
    model = _reference()

    text = canonical_json(model)
    parsed = json.loads(text)

    assert text == json.dumps(parsed, sort_keys=True, separators=(",", ":"))
    assert list(parsed.keys()) == sorted(parsed.keys())


def test_m1t02_hash_matches_sha256_of_canonical_text() -> None:
    """The digest is exactly SHA-256 of the canonical UTF-8 text."""
    model = _reference()

    expected = hashlib.sha256(canonical_json(model).encode("utf-8")).hexdigest()

    assert canonical_hash(model) == expected


def test_m1t02_exclusion_is_explicit_and_semantic() -> None:
    """Explicit exclusion changes the hash and hides only named fields."""
    base = _reference(citation="Synthetic citation A")
    other = _reference(citation="Synthetic citation B")
    excluded = frozenset({"citation"})

    assert canonical_hash(base) != canonical_hash(base, exclude_fields=excluded)
    assert canonical_hash(base, exclude_fields=excluded) == canonical_hash(
        other, exclude_fields=excluded
    )
    assert canonical_hash(base) != canonical_hash(other)


def test_m1t02_construction_order_does_not_change_the_hash() -> None:
    """Keyword construction order is not part of the canonical form."""
    forward = SourceReference(
        reference_id="reference-order", citation="Synthetic order citation."
    )
    backward = SourceReference(
        citation="Synthetic order citation.", reference_id="reference-order"
    )

    assert canonical_hash(forward) == canonical_hash(backward)
