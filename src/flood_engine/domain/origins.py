"""Explicit origin vocabulary for important scientific values.

An origin is metadata supplied by the caller. This module deliberately does
not contain inference rules: a value's magnitude, shape, label, or identifier
never selects an origin for it.
"""

from __future__ import annotations

from flood_engine.provenance.model import Origin

# Aliases keep the vocabulary discoverable under the names used by the design
# without creating parallel enums that could drift from the canonical values.
OriginType = Origin
OriginKind = Origin


__all__ = ["Origin", "OriginKind", "OriginType"]
