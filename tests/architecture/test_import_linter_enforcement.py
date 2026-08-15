"""V-02 checks for allowed and forbidden import-linter edges."""

from __future__ import annotations

import configparser
import os
import shutil
import subprocess
from pathlib import Path

import pytest


def _write_package(root: Path, package_name: str) -> None:
    package_path = root.joinpath(*package_name.split("."))
    package_path.mkdir(parents=True, exist_ok=True)
    package_root = root
    for part in package_name.split("."):
        package_root /= part
        (package_root / "__init__.py").touch()


def _write_module(root: Path, module_name: str, source: str) -> None:
    package_name, _, module_basename = module_name.rpartition(".")
    _write_package(root, package_name)
    module_path = root.joinpath(*package_name.split("."), f"{module_basename}.py")
    module_path.write_text(source, encoding="utf-8")


def _write_forbidden_config(
    root: Path,
    *,
    contract_id: str,
    name: str,
    source_module: str,
    forbidden_module: str,
) -> Path:
    config = configparser.ConfigParser()
    config["importlinter"] = {"root_package": "flood_engine"}
    config[f"importlinter:contract:{contract_id}"] = {
        "name": name,
        "type": "forbidden",
        "source_modules": source_module,
        "forbidden_modules": forbidden_module,
    }
    config_path = root / ".importlinter"
    with config_path.open("w", encoding="utf-8") as config_file:
        config.write(config_file)
    return config_path


def _write_layers_config(root: Path) -> Path:
    config = configparser.ConfigParser()
    config["importlinter"] = {"root_package": "flood_engine"}
    config["importlinter:contract:inward-dependency"] = {
        "name": "Adapters may depend on the core",
        "type": "layers",
        "layers": "\n".join(
            ("flood_engine.adapters", "flood_engine.schemas", "flood_engine.domain")
        ),
    }
    config_path = root / ".importlinter"
    with config_path.open("w", encoding="utf-8") as config_file:
        config.write(config_file)
    return config_path


def _run_lint_imports(
    root: Path, config_path: Path
) -> subprocess.CompletedProcess[str]:
    executable = shutil.which("lint-imports")
    if executable is None:
        pytest.fail("V-02 requires lint-imports for the isolated enforcement harness")

    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(root)
    return subprocess.run(
        [executable, "--config", str(config_path), "--no-cache"],
        cwd=root,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )


def test_adapter_to_core_dependency_is_allowed_in_isolated_harness(
    tmp_path: Path,
) -> None:
    _write_module(
        tmp_path,
        "flood_engine.adapters.loader",
        "from flood_engine.schemas.model import SchemaModel\n",
    )
    _write_module(
        tmp_path,
        "flood_engine.schemas.model",
        "from flood_engine.domain.model import DomainModel\n",
    )
    _write_module(tmp_path, "flood_engine.domain.model", "")
    config_path = _write_layers_config(tmp_path)

    result = _run_lint_imports(tmp_path, config_path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_core_to_adapter_dependency_is_rejected_in_isolated_harness(
    tmp_path: Path,
) -> None:
    _write_module(
        tmp_path,
        "flood_engine.domain.model",
        "from flood_engine.adapters.io import read_model\n",
    )
    _write_module(tmp_path, "flood_engine.adapters.io", "")
    config_path = _write_forbidden_config(
        tmp_path,
        contract_id="core-adapter",
        name="Core cannot import adapters",
        source_module="flood_engine.domain",
        forbidden_module="flood_engine.adapters",
    )

    result = _run_lint_imports(tmp_path, config_path)

    assert result.returncode != 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    ("source_module", "forbidden_module"),
    [
        ("flood_engine.hydrology", "flood_engine.hydraulics"),
        ("flood_engine.hydraulics", "flood_engine.hydrology"),
    ],
    ids=["hydrology-to-hydraulics", "hydraulics-to-hydrology"],
)
def test_hydrology_and_hydraulics_cross_imports_are_rejected(
    tmp_path: Path,
    source_module: str,
    forbidden_module: str,
) -> None:
    source_leaf = f"{source_module}.edge"
    forbidden_leaf = f"{forbidden_module}.edge"
    _write_module(
        tmp_path,
        source_leaf,
        f"import {forbidden_leaf}\n",
    )
    _write_module(tmp_path, forbidden_leaf, "")
    config_path = _write_forbidden_config(
        tmp_path,
        contract_id="sibling-boundary",
        name="Hydrology and hydraulics remain independent",
        source_module=source_module,
        forbidden_module=forbidden_module,
    )

    result = _run_lint_imports(tmp_path, config_path)

    assert result.returncode != 0, result.stdout + result.stderr
