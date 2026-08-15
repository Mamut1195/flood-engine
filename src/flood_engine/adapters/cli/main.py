"""Command-line composition entry point for the foundation adapters.

The CLI only composes adapter operations and presents their results. It owns
no scientific contract, default, or rule: schemas come from the pure export
in ``flood_engine.schemas``, and the only filesystem writing lives in
``flood_engine.adapters.cli.schemas``.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from .schemas import write_foundation_schemas


def _build_parser() -> argparse.ArgumentParser:
    """Build the deterministic argument parser for the foundation CLI."""
    parser = argparse.ArgumentParser(
        prog="flood-engine",
        description="Foundation adapter CLI for the flood-engine package.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    schemas_parser = subcommands.add_parser(
        "schemas",
        help="write the canonical foundation JSON Schema artifacts",
    )
    schemas_parser.add_argument(
        "--output",
        required=True,
        help="directory that receives the deterministic schema artifacts",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process-style exit code."""
    parser = _build_parser()
    arguments = parser.parse_args(argv)

    if arguments.command == "schemas":
        written = write_foundation_schemas(arguments.output)
        for written_path in written:
            print(written_path.as_posix())
        return 0

    parser.error(f"unknown command: {arguments.command}")


if __name__ == "__main__":
    raise SystemExit(main())
