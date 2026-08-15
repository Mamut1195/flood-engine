"""V-01 checks for build artifacts and their install metadata."""

from __future__ import annotations

import re
import tarfile
import tomllib
import zipfile
from collections.abc import Callable
from email import policy
from email.message import Message
from email.parser import Parser
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DIST_DIR = PROJECT_ROOT / "dist"
ALLOWED_RUNTIME_DISTRIBUTIONS = frozenset({"pint", "pydantic"})


def _artifact_paths(pattern: str) -> list[Path]:
    return sorted(DIST_DIR.glob(pattern))


def _wheel_metadata(path: Path) -> Message:
    with zipfile.ZipFile(path) as archive:
        metadata_paths = [
            name for name in archive.namelist() if name.endswith(".dist-info/METADATA")
        ]
        assert len(metadata_paths) == 1
        return Parser(policy=policy.default).parsestr(
            archive.read(metadata_paths[0]).decode("utf-8")
        )


def _wheel_members(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        return archive.namelist()


def _sdist_metadata(path: Path) -> Message:
    with tarfile.open(path, mode="r:gz") as archive:
        metadata_paths = [
            member.name
            for member in archive.getmembers()
            if member.name.endswith("/PKG-INFO")
        ]
        assert len(metadata_paths) == 1
        metadata_file = archive.extractfile(metadata_paths[0])
        assert metadata_file is not None
        return Parser(policy=policy.default).parsestr(
            metadata_file.read().decode("utf-8")
        )


def _sdist_members(path: Path) -> list[str]:
    with tarfile.open(path, mode="r:gz") as archive:
        return archive.getnames()


def _is_import_linter_cache_member(member: str) -> bool:
    return ".import_linter_cache" in member


def _distribution_name(requirement: str) -> str:
    match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", requirement)
    assert match is not None
    return re.sub(r"[-_.]+", "-", match.group(1)).lower()


def _requires_python_bounds(metadata: Message) -> set[str]:
    requires_python = metadata["Requires-Python"]
    assert requires_python is not None
    return {bound.strip() for bound in requires_python.split(",")}


def _declared_dependency_names() -> tuple[set[str], set[str]]:
    project_metadata = tomllib.loads(
        (PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )
    project = project_metadata["project"]
    runtime = {
        _distribution_name(requirement) for requirement in project["dependencies"]
    }
    development = {
        _distribution_name(requirement)
        for requirement in project_metadata["dependency-groups"]["dev"]
    }
    return runtime, development


@pytest.mark.parametrize(
    ("pattern", "metadata_reader"),
    [("*.whl", _wheel_metadata), ("*.tar.gz", _sdist_metadata)],
    ids=["wheel-metadata", "sdist-metadata"],
)
def test_built_artifact_exposes_python_312_metadata(
    pattern: str, metadata_reader: Callable[[Path], Message]
) -> None:
    artifacts = _artifact_paths(pattern)
    assert len(artifacts) == 1
    metadata = metadata_reader(artifacts[0])

    assert metadata["Name"] == "flood-engine"
    assert metadata["Version"] == "0.1.0"
    assert _requires_python_bounds(metadata) == {">=3.12", "<3.13"}
    assert "Programming Language :: Python :: 3.12" in metadata.get_all(
        "Classifier", []
    )
    assert metadata.get_all("Requires-Dist", [])


@pytest.mark.parametrize(
    ("pattern", "members_reader"),
    [("*.whl", _wheel_members), ("*.tar.gz", _sdist_members)],
    ids=["wheel-content", "sdist-content"],
)
def test_built_artifact_excludes_import_linter_cache(
    pattern: str, members_reader: Callable[[Path], list[str]]
) -> None:
    artifacts = _artifact_paths(pattern)
    assert len(artifacts) == 1

    members = members_reader(artifacts[0])
    cache_members = [
        member for member in members if _is_import_linter_cache_member(member)
    ]
    assert not cache_members, (
        f"{artifacts[0].name} includes .import_linter_cache members: {cache_members}"
    )


def test_built_artifacts_declare_only_permitted_runtime_dependencies() -> None:
    runtime_names, development_names = _declared_dependency_names()
    assert runtime_names <= ALLOWED_RUNTIME_DISTRIBUTIONS

    wheel_metadata = _wheel_metadata(_artifact_paths("*.whl")[0])
    sdist_metadata = _sdist_metadata(_artifact_paths("*.tar.gz")[0])
    for metadata in (wheel_metadata, sdist_metadata):
        requirements = metadata.get_all("Requires-Dist", [])
        dependency_names = {
            _distribution_name(requirement) for requirement in requirements
        }
        assert dependency_names == runtime_names
        assert dependency_names.isdisjoint(development_names)
        assert dependency_names <= ALLOWED_RUNTIME_DISTRIBUTIONS
