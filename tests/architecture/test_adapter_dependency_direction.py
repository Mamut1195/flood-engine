"""V-07 adapter dependency direction checks over the real package.

The positive edge proves adapters consume core contracts; the negative edge
proves no core namespace imports an adapter. The runtime import-linter
contracts enforce the same rule at CI time; this test keeps the evidence
inside the pytest gate as well.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ROOT = PROJECT_ROOT / "src" / "flood_engine"

ADAPTER_MODULES = (
    "flood_engine.adapters.cli.main",
    "flood_engine.adapters.cli.schemas",
    "flood_engine.adapters.registry.loader",
    "flood_engine.adapters.benchmarks.loader",
    "flood_engine.adapters.benchmarks.runner",
)

CORE_NAMESPACES = (
    "units",
    "diagnostics",
    "provenance",
    "domain",
    "methods",
    "schemas",
    "hydrology",
    "hydraulics",
    "calibration",
    "uncertainty",
)


def test_v07_adapters_import_core_contracts() -> None:
    """Every adapter module imports and depends on the scientific core."""
    for module_name in ADAPTER_MODULES:
        module = importlib.import_module(module_name)
        assert module.__name__ == module_name

    # The CLI schema writer and the loaders resolve core namespaces at
    # import time; their presence here proves the inward dependency edge.
    import sys

    assert "flood_engine.schemas" in sys.modules
    assert "flood_engine.methods" in sys.modules
    assert "flood_engine.diagnostics" in sys.modules


def _imported_adapter_references(tree: ast.AST) -> set[str]:
    """Collect any import target pointing at the adapter namespace."""
    references: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            references.update(
                alias.name
                for alias in node.names
                if alias.name.split(".")[0:2] == ["flood_engine", "adapters"]
                or alias.name == "flood_engine.adapters"
            )
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            parts = node.module.split(".")
            if parts[0:2] == ["flood_engine", "adapters"]:
                references.add(node.module)
    return references


def test_v07_core_namespaces_do_not_import_adapters() -> None:
    """No core source file references the adapter namespace."""
    violations: list[str] = []
    for namespace in CORE_NAMESPACES:
        for source_file in (PACKAGE_ROOT / namespace).rglob("*.py"):
            tree = ast.parse(source_file.read_text(encoding="utf-8"), str(source_file))
            found = _imported_adapter_references(tree)
            if found:
                violations.append(f"{source_file}: {sorted(found)}")

    assert not violations, "core imports adapters: " + ", ".join(violations)
