"""Immutable method contracts, metadata, and the in-memory registry.

No module in this namespace contains a formula, coefficient, unit
conversion, or applicability rule. Methods remain structural until a sourced
ticket supplies references, ranges, and validation cases.
"""

from .contracts import MethodContract, MethodInputSpec, MethodOutputSpec, MethodRange
from .metadata import MethodMetadata, MethodStatus
from .registry import MethodRegistry, MethodRegistryEntry

__all__ = [
    "MethodContract",
    "MethodInputSpec",
    "MethodMetadata",
    "MethodOutputSpec",
    "MethodRange",
    "MethodRegistry",
    "MethodRegistryEntry",
    "MethodStatus",
]
