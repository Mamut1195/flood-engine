"""V-02 checks for the approved production package topology."""

from __future__ import annotations

import ast
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = PROJECT_ROOT / "src"
PACKAGE_ROOT = SOURCE_ROOT / "flood_engine"

EXPECTED_PACKAGE_DIRECTORIES = frozenset(
    {
        ".",
        "units",
        "diagnostics",
        "provenance",
        "domain",
        "methods",
        "schemas",
        "hydrology",
        "hydrology/rainfall",
        "hydrology/frequency",
        "hydrology/idf",
        "hydrology/design_storm",
        "hydrology/losses",
        "hydrology/runoff",
        "hydrology/hydrographs",
        "hydrology/routing",
        "hydrology/concentration_time",
        "hydraulics",
        "hydraulics/open_channel",
        "hydraulics/structures",
        "calibration",
        "uncertainty",
        "adapters",
        "adapters/cli",
        "adapters/registry",
        "adapters/benchmarks",
    }
)
FORBIDDEN_GENERIC_NAMES = frozenset({"utils", "helpers", "services", "core"})
EXPECTED_RESERVED_DIRECTORIES = frozenset(
    {
        "method_registry/v1",
        "schemas/v1",
        "benchmarks/manifests",
    }
)


def _package_directories() -> set[str]:
    return {
        init_file.parent.relative_to(PACKAGE_ROOT).as_posix()
        for init_file in PACKAGE_ROOT.rglob("__init__.py")
    }


def test_production_package_tree_matches_v02_skeleton() -> None:
    assert _package_directories() == EXPECTED_PACKAGE_DIRECTORIES


def test_reserved_distribution_directories_match_v02_skeleton() -> None:
    actual_directories = {
        directory.relative_to(PROJECT_ROOT).as_posix()
        for directory in PROJECT_ROOT.glob("*/v1")
    }
    actual_directories.update(
        directory.relative_to(PROJECT_ROOT).as_posix()
        for directory in (PROJECT_ROOT / "benchmarks").glob("*/")
    )

    assert actual_directories == EXPECTED_RESERVED_DIRECTORIES


def test_production_tree_has_no_generic_architecture_names() -> None:
    package_directories = {
        path.name
        for path in PACKAGE_ROOT.rglob("__init__.py")
        if path.parent != PACKAGE_ROOT
    }

    assert package_directories.isdisjoint(FORBIDDEN_GENERIC_NAMES)


def _is_tests_module(module_name: str | None) -> bool:
    return "tests" in (module_name or "").split(".")


def test_production_modules_do_not_import_tests() -> None:
    violations: list[str] = []

    for source_file in PACKAGE_ROOT.rglob("*.py"):
        tree = ast.parse(source_file.read_text(encoding="utf-8"), str(source_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_modules = [alias.name for alias in node.names]
                if any(_is_tests_module(module) for module in imported_modules):
                    violations.append(f"{source_file}:{node.lineno}")
            elif isinstance(node, ast.ImportFrom):
                if _is_tests_module(node.module) or any(
                    alias.name.split(".")[0] == "tests" for alias in node.names
                ):
                    violations.append(f"{source_file}:{node.lineno}")

    assert not violations, "production imports tests: " + ", ".join(violations)
