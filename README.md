# flood-engine

`flood-engine` is the independent Python package for the future flood
calculation engine.  This checkout implements the complete M0-T01
foundation (tasks I-01 through I-08 with validation tasks V-01 through
V-07) plus the M1 domain tickets and the M2 rainfall pipeline tickets
closed so far.  Every formula present is sourced: adopted references are
recorded per method in the `.mampro` specs and the method registry; no
design-code provision, unsourced coefficient, or invented expected value
is included, and the design code remains UNKNOWN.

## Current contract

The authoritative project facts are in:

- [`.mampro/00-project.md`](.mampro/00-project.md)
- [`.mampro/01-architecture-design.md`](.mampro/01-architecture-design.md)
- [`docs/architecture/dependency-boundaries.md`](docs/architecture/dependency-boundaries.md)
- [`docs/development/quality-gates.md`](docs/development/quality-gates.md)
- [`CHANGELOG.md`](CHANGELOG.md)

The current contract declares:

- Python **3.12** only (`>=3.12,<3.13`), managed with `uv` and `uv.lock`.
- Pint and Pydantic **v2** are the only direct runtime dependencies.
- SI is the declared canonical internal system; accepted input and output
  boundary units remain unknown and are not invented here.
- Design code and edition remain unknown. Frequency-analysis sources are
  adopted per `.mampro/11-m2-t03-frequency-spec.md` §1; every other
  method, range, reference result, and tolerance remains unknown or
  blocked until its ticket adopts a source.

## Foundation scope delivered by M0-T01

| Task pair | Delivered |
|---|---|
| I-01 / V-01 | Packaging, quality gates, distribution contract tests |
| I-02 / V-02 | Namespace skeleton, import-linter contracts, topology tests |
| I-03 / V-03 | Single Pint application registry and canonical SI ingress boundary |
| I-04 / V-04 | Structured diagnostics with a closed foundation code catalog |
| I-05 / V-05 | Provenance DAG, origins, missingness, lifecycle models (DEF-001 resolved) |
| I-06 / V-06 | Method contracts/metadata/registry and deterministic schema export |
| I-07 / V-07 | Adapter shells (CLI, registry loader, benchmark shell) and `schemas/v1` artifacts with drift gate |
| I-08 | CI wiring and boundary/gate documentation |
| M1-T01 | Canonical quantity serialization, curated display vocabulary, and SI egress boundary (`.mampro/03-m1-t01-units-spec.md`, `docs/units.md`) |
| M1-T02 | Canonical hashing, `EngineeringParameter` traceability, and provenance serialization (`.mampro/04-m1-t02-provenance-spec.md`) |
| M1-T03 | Diagnostics schema closure suite; no new API (`.mampro/05-m1-t03-diagnostics-closure.md`) |
| M1-T04 | Complete registry contract (ranges, applicability, function), state rules, and golden loads (`.mampro/06-m1-t04-registry-spec.md`) |
| M1-T05 | Base entities watershed/rainfall/hydrograph/scenario with schema roots (`.mampro/07-m1-t05-entities-spec.md`) |
| M1-T06 | Benchmark harness: runner, foundation cases, `benchmark run` CLI (`.mampro/08-m1-t06-benchmark-spec.md`) |
| M2-T01 | Raw rainfall series, deterministic QC report, and provenance-carrying aggregation (`.mampro/09-m2-t01-rainfall-qc-spec.md`, `docs/verification/M2-T01.md`) |
| M2-T02 | Annual maxima extraction with caller-declared water year/completeness recipe and registry entry (`.mampro/10-m2-t02-extremes-spec.md`, `docs/verification/M2-T02.md`) |
| M2-T03 | Gumbel/GEV/Lognormal distributions with adopted sources (Hosking 1990; Landwehr 1979; Chow 1988), cdf/ppf/return level, and sourced registry entries (`.mampro/11-m2-t03-frequency-spec.md`, `docs/verification/M2-T03.md`) |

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
uv run pytest
uv run python -m flood_engine.adapters.cli.main schemas --output schemas/v1
git diff --exit-code -- schemas/v1
uv build
```

The console entry point is equivalent to the module invocation:

```text
uv run flood-engine schemas --output schemas/v1
```

## Explicit non-scope

This foundation does **not** provide FastAPI, HTTP/network clients, GIS,
raster/CRS tooling, databases, MAMUT project storage, executable solver
wrappers, or external solver execution.  The registry loader supports
canonical JSON only; YAML registry documents produce an explicit
unsupported-format diagnostic.  The benchmark shell validates manifest
structure only and executes no case.  The adopted frequency methods carry
their sources in `.mampro/11-m2-t03-frequency-spec.md`; no other component
claims scientific accuracy, and reproducibility by hash is not claimed.

## Runtime and development dependencies

Runtime metadata contains only:

| Dependency | Role | Status |
|---|---|---|
| Pint | Dimensional quantity representation at the boundary | Adopted foundation library |
| Pydantic `>=2,<3` | Immutable scientific schemas and validation | Adopted foundation library |

The `dev` dependency group contains Ruff, mypy, pytest, pytest-cov,
coverage, import-linter, and pre-commit.  Development tools never become
runtime dependencies of the scientific package.

## External API/configuration evidence

Before writing configuration or fixing an external signature, the sources
below were consulted.  Only documented forms were adopted.

| Library ID | Consulted question | Decision applied |
|---|---|---|
| `/astral-sh/uv` | Project metadata, dependency groups, lockfile, locked sync | `[dependency-groups].dev`, committed `uv.lock`, `uv lock --check` / `uv sync --locked`. |
| `/pypa/hatch` | Hatchling backend and `src` package discovery | `hatchling==1.27.0` with `packages = ["src/flood_engine"]`. |
| `/astral-sh/ruff` | Lint/format configuration and commands | `[tool.ruff]` policy and `ruff format --check`. |
| `/python/mypy` | Strict configuration | Python 3.12 strict checking of `src/flood_engine`. |
| `/pytest-dev/pytest` | Test paths and strict configuration | `testpaths`, strict markers/config. |
| `/coveragepy/coveragepy` | Coverage configuration | Branch coverage without an adopted scientific threshold. |
| `/seddonym/import-linter` | TOML contracts | Root package plus `layers` and `forbidden` contracts. |
| `/pydantic/pydantic` | Frozen models, `model_json_schema()` | Design §14 consultation; re-verified by runtime probe on locked Pydantic 2.13.4 during I-06 (Context7 quota exhausted; probe recorded in `docs/verification/M0-T01.md`). |

I-07 adopted no additional external API: the CLI uses stdlib `argparse`,
the loaders use stdlib `json`, and the console script uses the PEP 621
`[project.scripts]` form supported by the hatchling backend.

