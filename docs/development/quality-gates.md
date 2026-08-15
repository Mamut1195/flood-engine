# Quality gates — `flood-engine` foundation

This document describes the gate policy implemented by M0-T01. Exact tool
versions live in `pyproject.toml` and `uv.lock`; this document never
duplicates them. No gate here validates science: there is no adopted design
code, method, reference result, or tolerance in this foundation.

## Gate order

```text
1. uv lock --check                      lockfile reproduces the declaration
2. uv sync --locked                     environment resolves exactly
3. Python 3.12 assertion                minor version pinned by contract
4. uv run ruff check .                  lint rules over the whole tree
5. uv run ruff format --check .         canonical formatting
6. uv run mypy --strict src/flood_engine strict typing over the package
7. uv run lint-imports                  boundary contracts (pyproject.toml)
8. uv run pytest                        structural contract suite
9. schemas regeneration + drift check   artifacts match the pure export
10. uv build                            wheel/sdist distribution boundary
```

CI (`.github/workflows/ci.yml`) repeats this exact sequence. The schema
drift step regenerates with:

```text
uv run python -m flood_engine.adapters.cli.main schemas --output schemas/v1
git diff --exit-code -- schemas/v1
```

## Schema regeneration procedure

1. Change a root model in `flood_engine.methods`, `flood_engine.diagnostics`,
   `flood_engine.provenance`, or `flood_engine.domain` (only models listed in
   `flood_engine.schemas.models.FOUNDATION_SCHEMA_MODELS` are exported).
2. Run the CLI command above.
3. Review the artifact diff; every changed artifact is a public contract
   change and follows the project's major/minor/patch schema policy.
4. Dimensional lifecycle models remain declared as deferred in
   `flood_engine.schemas.models` until the Pint/Pydantic serialization spike
   (design §7.2, §12) is closed.

## What the gates prove

- packaging and dependency direction are executable and repeatable;
- the scientific core imports without filesystem, network, or process I/O;
- exactly one Pint application registry exists;
- diagnostics, provenance, lifecycle, and registry values are deeply frozen;
- JSON Schema export is deterministic and byte-stable;
- adapters may consume the core; the core never imports adapters.

## What the gates do not prove

- no hydrologic/hydraulic formula, coefficient, or method correctness;
- no solver behavior (SFINCS/SWMM/Wflow/TELEMAC are out of scope here);
- no UI/workflow correctness (Playwright gates belong to `mamut-flood`
  milestones);
- no performance budgets or hash-based reproducibility (both deferred).

## Known adapter decisions recorded by I-07/I-08

- The registry loader supports canonical JSON only; YAML documents produce
  an explicit unsupported-format diagnostic because adding a YAML parser
  dependency was not authorized for the foundation runtime.
- The benchmark shell validates manifest structure only; executing a case
  remains blocked until a sourced method and an independent expected value
  exist.
- The schema no-I/O contract test blocks filesystem, network, and process
  primitives but not `os.getenv`/`os.putenv`: the locked Pydantic 2.13
  plugin loader reads `PYDANTIC_DISABLE_PLUGINS` on every validator
  construction, and the pytest harness updates `PYTEST_CURRENT_TEST`
  through `os.putenv`. Both are dependency/harness internals, not engine
  I/O.
