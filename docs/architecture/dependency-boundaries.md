# Dependency boundaries

This document records the boundary that I-01 makes executable and the target
boundary that later foundation tasks must preserve.  It does not introduce a
scientific method or a numerical dependency.

## Direction

The intended dependency direction is:

```text
external adapters
        ↓
validated domain boundary
        ↓
pure scientific core
```

The pure core will receive objects already constructed in memory and will
return domain values in the canonical internal unit system.  It must not read
files, open network connections, access databases, inspect environment
variables, invoke UI/API code, or execute an external solver.

Unit conversion and input validation belong at an explicit boundary.  They
must not be hidden inside a future scientific calculation.  The accepted
external unit systems are still undecided by the project contract, so I-01
does not define a conversion table.

## I-01 state

I-01 creates only the `flood_engine` packaging marker.  It does not create the
domain or adapter namespaces; those are I-02 deliverables.  Consequently,
`pyproject.toml` establishes `flood_engine` as the import-linter root, while
the layers and core-to-adapter forbidden contracts are deliberately added
when the corresponding modules exist.

This avoids a false green or a false red caused by configuring contracts for
packages that have not yet been created.  The absence of those future
contracts is documented scope, not permission for a later module to violate
the boundary.

## Runtime versus development dependency direction

The `[project].dependencies` table contains only Pint and Pydantic v2.  Ruff,
mypy, pytest, coverage, pytest-cov, import-linter, and pre-commit are in the
uv `dev` dependency group.  A development tool may inspect the package, but
the package cannot import a development tool as part of its runtime API.

Hatchling is a build-system requirement, not a runtime dependency.  The lock
file records the resolved environment; it is not a source of scientific
constants or method parameters.

## Enforcement plan

The enforcement sequence is:

1. I-01: lockfile, package build metadata, static-quality configuration, and
   import-linter root.
2. I-02: actual namespaces plus layers and forbidden import contracts.
3. Later tasks: dimensional boundary, diagnostics, provenance, schemas, and
   adapters, each preserving the same inward dependency direction.

The CI workflow runs the I-01 gates that can execute without tests or future
namespaces.  Pytest/coverage and schema-drift gates are intentionally not run
until their respective validation tasks create the required artifacts.

## Configuration ownership

| File | Boundary responsibility |
|---|---|
| `pyproject.toml` | Single source for package metadata, build backend, dependencies, and tool gates. |
| `uv.lock` | Reproducible resolution for the declared Python 3.12 project. |
| `.python-version` | Local/CI Python minor-version selection. |
| `.editorconfig` | Consistent text and indentation policy across TOML, YAML, Markdown, and Python. |
| `.pre-commit-config.yaml` | Local ordering of hygiene, Ruff, mypy, and import-linter checks. |
| `.github/workflows/ci.yml` | Repeats locked installation and I-01 quality/build gates in CI. |
