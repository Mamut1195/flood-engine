# Project contract

> This contract applies to the independent `flood-engine` repository. Facts are
> marked explicitly as `[CONFIRMED]`, `[OBSERVED]`, or `UNKNOWN`; an observed
> candidate is not an adopted engineering basis.

## Design basis

- Design code and edition: **UNKNOWN** — no code or edition has been selected.
  Any code-dependent method is blocked until both are explicitly adopted.
- Secondary references: **UNKNOWN as adopted references**. The documentation
  lists candidate sources — Chow, Maidment & Mays; Ven Te Chow; USDA NRCS;
  FHWA HEC; USGS Bulletin 17C; EPA SWMM manuals; and applicable Ecuadorian
  documents — as `[OBSERVED]` research candidates only. They are not adopted
  references for calculations.
- Engineering method references: **UNKNOWN** per method. Each method must
  later identify an exact source, edition/year, clause/section or equation,
  original units, applicability range, and validation case before implementation.
- Covers: **[OBSERVED] intended scientific scope** — typed quantities and
  diagnostics, provenance, method registry, frequency, IDF, design storms,
  losses, rainfall–runoff transformation, hydrographs, routing, time of
  concentration, analytical open-channel hydraulics, generic calibration,
  uncertainty, and validation helpers. Individual methods remain blocked until
  their scientific basis is resolved.
- Explicitly NOT covered: **[CONFIRMED]** UI, filesystem access, network access,
  FastAPI/local API, MAMUT project storage, data providers/downloads, Earth
  Engine, GIS application services, LLM/AI, accounts, and executable external
  solver dependencies or solver execution (including SFINCS, SWMM, Wflow, and
  TELEMAC). 2D shallow-water solver implementation is also **[OBSERVED]**
  outside the MVP engine scope.
- Validity assumptions and method ranges: **UNKNOWN** until specified per
  method. The core must fail with structured diagnostics rather than silently
  extrapolate or apply defaults.

## Units

- Input boundary: **UNKNOWN** — accepted input systems and units per adapter or
  source have not been decided. Boundary adapters must convert exactly once.
- Canonical internal: **[CONFIRMED] SI**. The intended canonical quantities
  documented for the core are metres, seconds, kilograms, pascals where
  applicable, cubic metres per second, metres per second, and metres per second
  squared. This declaration does not authorize a method-specific formula until
  its source units are verified.
- Output boundary: **UNKNOWN** — emitted unit systems, display units, and
  reporting precision have not been decided. Output conversion must occur only
  at the boundary.
- Quantity representation: **[CONFIRMED] Pint** for dimensional quantities.
  Public dimensional APIs must not use bare floats as quantities.

## Stack

- Repository boundary: **[CONFIRMED] independent repository** at
  `flood-engine/`, sibling to `mamut-flood-docs/`.
- Language and version: **[CONFIRMED] Python 3.12**.
- Units library: **[CONFIRMED] Pint**.
- Scientific/numerical libraries beyond Pint: **UNKNOWN**. The documentation
  names NumPy, SciPy, xarray, and other libraries as an `[OBSERVED]` expected
  ecosystem, not as adopted dependencies for this repository.
- Package manager and lockfile: **[CONFIRMED] `uv` with `uv.lock`**.
- Quality gates: **[CONFIRMED]** Ruff, `mypy --strict` for the domain layer,
  and pytest. These are tooling decisions, not scientific-method approval.
- Core execution model: **[CONFIRMED] pure scientific core**, deterministic for
  deterministic inputs, with no filesystem, network, UI, FastAPI, or executable
  solver dependency.
- Adapters: **[CONFIRMED]** CLI, registry loaders, and benchmarks are adapters
  outside the scientific core. Their implementation and I/O contracts remain
  **UNKNOWN** until their tickets define them.
- Import enforcement: **[CONFIRMED]** `import-linter` contracts in
  `pyproject.toml`; core namespaces may not import adapters.

## Model scale

- Typical members / nodes / load cases: **UNKNOWN / not applicable to the
  currently defined flood-engine scope**. Hydrologic and hydraulic dataset
  sizes have not been quantified.
- Maximum expected scale: **UNKNOWN** — no limits for catchments, time steps,
  raster cells, series length, scenarios, or load cases have been adopted.
- Storage and vectorization decision: **BLOCKED** until scale is quantified;
  do not assume dense or sparse structures from unverified estimates.

## Reference results

- Worked examples and golden results: **UNKNOWN** — none have been adopted.
- Expected values: **UNKNOWN**.
- Absolute and relative tolerances: **UNKNOWN**.
- Tolerance justification: **UNKNOWN**. Every future reference result must
  state its source and justify tolerance from published rounding, convergence,
  or another documented numerical reason; tolerances must not be widened to
  force agreement.
- Validation status: **[OBSERVED] documentation matrix status is planned,
  research, or blocked for listed components; no component is adopted here as
  validated.** Methods dependent on missing references, expected values, or
  tolerances are blocked.

## Project MCP servers

- Project-specific MCP servers: **UNKNOWN** — none have been declared or
  adopted for `flood-engine`.
- The documentation's future MCP/tool consumer is **[OBSERVED]** only and is
  not a server declaration or implementation permission. The pure core must
  remain callable without MCP, network, or service infrastructure.

## Bootstrap blockers

The following load-bearing facts must be resolved before implementing
dimensional or scientific methods:

1. Design code(s) and exact edition(s), if any, by limit state.
2. Accepted input boundary units and emitted output units/precision.
3. Exact source and edition/year for every method, including original units and
   applicability limits.
4. Quantified model scale and representative datasets.
5. Worked reference results, expected values, and justified tolerances.
6. Package manager/lockfile and any numerical dependencies beyond Pint.
7. Project-specific MCP server declarations, if any.

Until these are decided, methods that require them remain explicitly blocked;
no candidate reference, coefficient, default, formula, or tolerance may be
treated as adopted.

## Evidence consulted

- `mamut-flood-docs/ARCHITECTURE.md` — repository boundaries, SI intent, and
  core/adapters separation `[OBSERVED]`.
- `mamut-flood-docs/FLOOD_ENGINE.md` — intended engine scope and unit policy
  `[OBSERVED]`.
- `mamut-flood-docs/DECISIONS.md` — independent repository and Python decisions
  `[OBSERVED]`.
- `mamut-flood-docs/VALIDATION_MATRIX.md` — current planned/research/blocked
  validation states `[OBSERVED]`.
- `mamut-flood-docs/SOURCES.md` and `HYDROLOGY_METHODS.md` — candidate sources
  and unresolved scientific spikes `[OBSERVED]`.
