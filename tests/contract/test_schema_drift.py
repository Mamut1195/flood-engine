"""V-07 schema drift gate over the committed ``schemas/v1`` artifacts.

No scientific expected values appear here. The gate proves that the adapter
writer reproduces the committed artifacts byte-for-byte and that a mutated
artifact is detected by regeneration.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from flood_engine.adapters.cli.main import main

PROJECT_ROOT = Path(__file__).resolve().parents[2]
COMMITTED_SCHEMA_DIRECTORY = PROJECT_ROOT / "schemas" / "v1"


def _file_names(directory: Path) -> tuple[str, ...]:
    return tuple(sorted(path.name for path in directory.iterdir() if path.is_file()))


def _byte_differences(generated: Path, reference: Path) -> tuple[str, ...]:
    """Return artifact names whose bytes differ between two directories."""
    differences: list[str] = []
    for name in _file_names(reference):
        candidate = generated / name
        if not candidate.is_file():
            differences.append(name)
            continue
        if candidate.read_bytes() != (reference / name).read_bytes():
            differences.append(name)
    for name in _file_names(generated):
        if not (reference / name).is_file():
            differences.append(name)
    return tuple(sorted(set(differences)))


def test_clean_generation_produces_no_drift(tmp_path: Path) -> None:
    """Regenerating the artifacts reproduces ``schemas/v1`` exactly."""
    exit_code = main(["schemas", "--output", str(tmp_path)])

    assert exit_code == 0
    assert _file_names(tmp_path) == _file_names(COMMITTED_SCHEMA_DIRECTORY)
    assert _byte_differences(tmp_path, COMMITTED_SCHEMA_DIRECTORY) == ()


def test_regeneration_is_byte_stable(tmp_path: Path) -> None:
    """Two consecutive generations into the same directory are identical."""
    first_directory = tmp_path / "first"
    second_directory = tmp_path / "second"

    assert main(["schemas", "--output", str(first_directory)]) == 0
    assert main(["schemas", "--output", str(second_directory)]) == 0

    assert _byte_differences(first_directory, second_directory) == ()


def test_mutated_artifact_is_detected_as_drift(tmp_path: Path) -> None:
    """A corrupted committed artifact cannot pass the drift comparison."""
    mutated_reference = tmp_path / "reference"
    shutil.copytree(COMMITTED_SCHEMA_DIRECTORY, mutated_reference)
    generated = tmp_path / "generated"
    assert main(["schemas", "--output", str(generated)]) == 0

    target = mutated_reference / "Diagnostic.schema.json"
    target.write_text(
        target.read_text(encoding="utf-8") + "/* mutated */\n",
        encoding="utf-8",
        newline="\n",
    )

    differences = _byte_differences(generated, mutated_reference)
    assert differences == ("Diagnostic.schema.json",)
