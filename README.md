# flood-engine

`flood-engine` is the independent Python package for the future flood
calculation engine.  This checkout currently contains the reproducible
packaging foundation from **I-01** and the structural distribution checks from
**V-01**.  It intentionally contains no hydrologic or hydraulic formula,
method, coefficient, design-code provision, scientific expected value, or
worked example.

## Current contract

The authoritative project facts are in:

- [`.mampro/00-project.md`](.mampro/00-project.md)
- [`.mampro/01-architecture-design.md`](.mampro/01-architecture-design.md)
- [`docs/architecture/dependency-boundaries.md`](docs/architecture/dependency-boundaries.md)

The current contract declares:

- Python **3.12** only (`>=3.12,<3.13`), managed with `uv` and `uv.lock`.
- Pint and Pydantic **v2** are the only direct runtime dependencies.
- SI is the declared future canonical internal system; accepted input and
  output boundary units remain unknown and are not invented here.
- Design code, edition, scientific sources, methods, ranges, reference
  results, and tolerances remain unknown or blocked.

## Scope of I-01

I-01 establishes:

- a `src`-layout package buildable as a wheel and source distribution;
- a locked uv environment with development dependencies separated from
  runtime metadata;
- one `pyproject.toml` for Hatchling, Ruff, mypy, pytest, coverage, and the
  initial import-linter root;
- pre-commit hooks and a CI workflow for the I-01 gates that are executable at
  this foundation stage; the V-01 contract tests are documented below and
  their pytest CI gate is explicitly deferred to I-08.

The package marker in `src/flood_engine/__init__.py` is packaging-only.  The
scientific namespaces and their concrete import contracts belong to I-02.

## Explicit non-scope

This foundation does **not** provide FastAPI, HTTP/network clients, GIS,
raster/CRS tooling, databases, filesystem adapters, UI integration, MAMUT
project storage, executable solver wrappers, or external solver execution.
It does not claim scientific accuracy, method support, or reproducibility by
hash.

## Reproducible commands

Run these commands from this directory:

```text
uv lock --check
uv sync --locked
uv run python -c "import sys; assert sys.version_info[:2] == (3, 12), sys.version"
uv run ruff check .
uv run ruff format --check .
uv run mypy --strict src/flood_engine
uv run lint-imports
uv build
```

V-01 adds the following structural contract tests; they contain no scientific
expected values:

- `tests/contract/test_distribution_contract.py` — wheel/sdist metadata and
  runtime dependency boundary;
- `tests/contract/test_dependency_contract.py` — isolated wheel installation
  and import smoke check.

Run them locally after `uv build` with:

```text
uv run pytest tests/contract/test_distribution_contract.py tests/contract/test_dependency_contract.py
```

The pytest gate remains explicitly deferred in CI to I-08, as required by the
foundation task plan.  This does not claim scientific validation or method
support.

## Runtime and development dependencies

Runtime metadata contains only:

| Dependency | Role | Status |
|---|---|---|
| Pint | Future dimensional quantity representation | Adopted foundation library |
| Pydantic `>=2,<3` | Future immutable scientific schemas | Adopted foundation library |

The `dev` dependency group contains Ruff, mypy, pytest, pytest-cov,
coverage, import-linter, and pre-commit.  These tools do not become runtime
dependencies of the scientific package.

## External API/configuration evidence

Before writing the configuration, the following Context7 sources were
consulted.  Only the documented forms below were adopted:

| Library ID | Consulted question | Decision applied |
|---|---|---|
| `/astral-sh/uv` | Project metadata, dependency groups, lockfile, and locked sync | Use `[dependency-groups].dev`, commit `uv.lock`, and verify with `uv lock --check` / `uv sync --locked`. |
| `/pypa/hatch` | Hatchling backend and `src` package discovery | Use `hatchling==1.27.0`, `hatchling.build`, and `packages = ["src/flood_engine"]`. |
| `/astral-sh/ruff` | `pyproject.toml` lint/format configuration and check commands | Use `[tool.ruff]`, `[tool.ruff.lint]`, and `ruff format --check`. |
| `/python/mypy` | `pyproject.toml` configuration and strict mode | Use `[tool.mypy]`, Python 3.12, and strict checking of `src/flood_engine`. |
| `/pytest-dev/pytest` | `pyproject.toml` test paths and strict configuration | Configure `testpaths`, strict markers, and strict config for the later validation tasks. |
| `/coveragepy/coveragepy` | TOML coverage run/report configuration | Configure branch coverage and source/report behavior without adopting a scientific threshold. |
| `/seddonym/import-linter` | TOML root-package configuration and contract syntax | Set `root_package = "flood_engine"`; namespace contracts are deferred to I-02. |

The CI action references use the pinned action revisions shown in the uv
GitHub integration documentation.  No API for FastAPI, GIS, a solver, or a
network client was consulted or fixed.
