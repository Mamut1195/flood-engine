"""V-01 checks for an isolated import of the built wheel."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DIST_DIR = PROJECT_ROOT / "dist"


def _uv_executable() -> str:
    uv_executable = shutil.which("uv")
    if uv_executable is None:
        pytest.fail("V-01 requires uv for locked and isolated environment checks")
    return uv_executable


def _isolated_python(virtual_environment: Path) -> Path:
    if os.name == "nt":
        return virtual_environment / "Scripts" / "python.exe"
    return virtual_environment / "bin" / "python"


def test_built_wheel_imports_from_isolated_install_not_source(tmp_path: Path) -> None:
    wheels = sorted(DIST_DIR.glob("*.whl"))
    assert len(wheels) == 1

    # This smoke deliberately installs the wheel outside the locked project
    # environment.  The locked-environment evidence is tested separately below.
    uv_executable = _uv_executable()

    virtual_environment = tmp_path / "isolated-environment"
    create_environment = subprocess.run(
        [uv_executable, "venv", "--python", "3.12", str(virtual_environment)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert create_environment.returncode == 0, (
        create_environment.stdout + create_environment.stderr
    )

    python_executable = _isolated_python(virtual_environment)
    install_wheel = subprocess.run(
        [
            uv_executable,
            "pip",
            "install",
            "--python",
            str(python_executable),
            str(wheels[0]),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert install_wheel.returncode == 0, install_wheel.stdout + install_wheel.stderr

    smoke_code = """
import importlib.metadata
from pathlib import Path
import sys

import flood_engine

module_path = Path(flood_engine.__file__).resolve()
source_path = Path(sys.argv[1]).resolve()
environment_path = Path(sys.prefix).resolve()
assert module_path.is_relative_to(environment_path), module_path
assert not module_path.is_relative_to(source_path), module_path
distribution = importlib.metadata.distribution("flood-engine")
assert distribution.metadata["Name"] == "flood-engine"
assert {
    part.strip() for part in distribution.metadata["Requires-Python"].split(",")
} == {">=3.12", "<3.13"}
print("environment=wheel-install-isolated")
print(f"python={sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
print(f"module={module_path}")
print(f"prefix={environment_path}")
"""
    smoke_import = subprocess.run(
        [str(python_executable), "-I", "-c", smoke_code, str(PROJECT_ROOT / "src")],
        cwd=tmp_path,
        env={key: value for key, value in os.environ.items() if key != "PYTHONPATH"},
        check=False,
        capture_output=True,
        text=True,
    )
    assert smoke_import.returncode == 0, smoke_import.stdout + smoke_import.stderr
    assert "environment=wheel-install-isolated" in smoke_import.stdout
    assert "python=3.12." in smoke_import.stdout
    assert "\\src\\" not in smoke_import.stdout
    assert "site-packages" in smoke_import.stdout


def test_locked_project_environment_is_validated_separately_from_wheel_smoke() -> None:
    """Prove the project lock gate independently of the wheel-install smoke."""

    uv_executable = _uv_executable()
    sync_locked = subprocess.run(
        [uv_executable, "sync", "--locked"],
        cwd=PROJECT_ROOT,
        env={key: value for key, value in os.environ.items() if key != "PYTHONPATH"},
        check=False,
        capture_output=True,
        text=True,
    )
    assert sync_locked.returncode == 0, sync_locked.stdout + sync_locked.stderr

    smoke_code = """
import importlib.metadata
from pathlib import Path
import sys

import flood_engine

module_path = Path(flood_engine.__file__).resolve()
source_path = Path(sys.argv[1]).resolve()
environment_path = Path(sys.prefix).resolve()
assert module_path.is_relative_to(source_path), module_path
assert not module_path.is_relative_to(
    environment_path / "Lib" / "site-packages"
), module_path
distribution = importlib.metadata.distribution("flood-engine")
assert distribution.metadata["Name"] == "flood-engine"
assert distribution.version == "0.1.0"
assert {
    part.strip() for part in distribution.metadata["Requires-Python"].split(",")
} == {">=3.12", "<3.13"}
print("environment=project-locked")
print(f"python={sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
print(f"module={module_path}")
print(f"prefix={environment_path}")
"""
    locked_environment = subprocess.run(
        [
            uv_executable,
            "run",
            "--locked",
            "python",
            "-I",
            "-c",
            smoke_code,
            str(PROJECT_ROOT / "src"),
        ],
        cwd=PROJECT_ROOT,
        env={key: value for key, value in os.environ.items() if key != "PYTHONPATH"},
        check=False,
        capture_output=True,
        text=True,
    )
    assert locked_environment.returncode == 0, (
        locked_environment.stdout + locked_environment.stderr
    )
    assert "environment=project-locked" in locked_environment.stdout
    assert "python=3.12." in locked_environment.stdout
