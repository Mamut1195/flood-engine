# Changelog

Notable structural changes to this foundation package are recorded here.
Scientific methods are not versioned through this file; they follow the
method-registry states (`candidate` through `validated`) once sourced.

## [Unreleased]

### Added (M1-T01)

- Canonical quantity serialization (`CanonicalQuantity`, `QuantityDisplay`)
  following `DATA_MODEL.md` §5, exported as new `schemas/v1` roots.
- Curated display vocabulary with exact definitions (minute, hour, day,
  millimeter, centimeter, kilometer, hectare, liter; BIPM SI Brochure 9th
  ed., table 8 and prefix table).
- Kind-dispatched ingress (`canonicalize_quantity`) and egress (`to_display`)
  boundaries sharing the SI destinations owned by `units/kinds.py`.
- M1-T01 contract suite: 34 tests for serialization, round-trip, finiteness,
  registry ownership, and dimensional mismatch propagation.

### Notes

- No formula, coefficient, or scientific expected value was introduced; the
  display vocabulary contains exact metrological definitions only.

### Added (M1-T02)

- Canonical hashing for frozen domain models (`canonical_json`,
  `canonical_hash`) with documented canonicalization rules and explicit
  field exclusion (DATA_MODEL §22).
- `EngineeringParameter` with origin-dependent provenance rules, explicit
  adoption requirements, and deterministic upstream tracing
  (`ProvenanceGraph.upstream_of`).
- Shared `merge_collections` diagnostic helper.
- M1-T02 contract suites: hash stability/sensitivity, parameter
  traceability, and JSON round-trips for references, graphs, decisions,
  and parameters.

### Added (M1-T03)

- Diagnostics schema closure suite: JSON round-trips for Diagnostic,
  DiagnosticCollection, FatalGate, and DiagnosticCodeDefinition, plus
  exported-schema structure checks (required fields, closed code/severity
  vocabularies, `additionalProperties: false`). No new API introduced
  (`.mampro/05-m1-t03-diagnostics-closure.md`).

### Added (M1-T04)

- Complete registry entry contract: `MethodRange` with malformed-bound
  rejection, per-input `hard_range`/`recommended_range`, metadata
  `applicability` and `function` pointer (FLOOD_ENGINE §6).
- Registry state rule: any non-candidate state requires an explicit
  reference; canonical JSON remains the loader format (YAML diagnosed as
  unsupported) (`.mampro/06-m1-t04-registry-spec.md`).
- Distributed structural sample `method_registry/v1/foundation-samples.json`
  and golden fixtures for full/empty/missing-reference/invalid-range loads.
- `FOUNDATION_SCHEMA_VERSION` bumped to 1.1.0 (compatible additions).

### Added (M1-T05)

- Base entities without GIS: `Watershed`, `Subbasin` (missingness rules),
  `RainfallEvent` (tz-aware strictly-increasing uniform-step series,
  non-negative intensities), `Hydrograph` (negative discharge flagged as a
  warning), `Scenario`/`ScenarioOverride`/`ResolvedScenario` (declarative
  inheritance, unique override paths) (`.mampro/07-m1-t05-entities-spec.md`).
- Shared `EntityModel` base and entity-node provenance diagnostic helper.
- Seven new `schemas/v1` roots; `FOUNDATION_SCHEMA_VERSION` 1.2.0.
- M1-T05 contract suite: round-trips, missingness, time ordering, uniform
  timestep, negativity handling, and immutability.

### Added (M1-T06)

- Complete benchmark harness: `case_id`/`inputs`/`expected` manifest
  contract, deterministic runner (per-case absolute/relative tolerance,
  kind check, exact equality fallback), and pass/fail/error outcomes.
- Foundation cases `foundation.identity.v1` and `foundation.offset.v1`
  (structural, non-scientific) and the CLI command
  `flood-engine benchmark run <document>` with JSON reporting and exit
  codes 0/1/2.
- Distributed synthetic fixtures under `benchmarks/manifests/`
  (`.mampro/08-m1-t06-benchmark-spec.md`).
- Import-linter layers amended: `adapters.cli` composes the
  `adapters.benchmarks` adapter (downward dependency; all contracts KEPT).

### Added (M2-T01)

- Raw rainfall observation entity `RainfallSeries`: tz-aware timestamps in
  supplied order, positional missingness (`None` values), tolerated
  duplicates/disorder/negatives, and an optional declared `nominal_step`
  (`.mampro/09-m2-t01-rainfall-qc-spec.md`).
- Deterministic QC `check_rainfall_series` returning the immutable
  `RainfallQCReport`: duplicate/out-of-order errors, missing/negative/
  gap/sub-step warnings, informational note when no nominal step is
  declared; raw values are never deleted or corrected.
- Deterministic `aggregate_rainfall_series` helper: integer-multiple
  window means with a derived provenance node and source-to-derived edge;
  dirty or indivisible sources are rejected, never cleaned.
- New `hydrology.rainfall` subpackage; the V-02 topology expectation was
  extended accordingly (precedent: M1-T06 layer amendment).
- New schema roots `RainfallSeries` and `RainfallQCReport`;
  `FOUNDATION_SCHEMA_VERSION` bumped to 1.3.0 (compatible additions).
- M2-T01 contract suites: entity raw-tolerance rules, QC finding
  categories, timezone policy, report determinism, aggregation means and
  rejection paths.

### Notes (M2-T01)

- No interpolation, gap filling, homogenization, or series-to-event
  conversion was introduced; all findings reuse the closed boundary code
  `FE-BOUNDARY-001` without extending the diagnostic catalog.

### Added (M2-T02)

- Annual maxima extraction models in `domain/extremes.py`:
  `ExtractionRecipe` (caller-declared water year start month, completeness
  threshold, and incomplete-year policy; no defaults), `AnnualMaximaEntry`,
  and `AnnualMaximaResult` with the entity provenance-node rule
  (`.mampro/10-m2-t02-extremes-spec.md`).
- Deterministic `extract_annual_maxima` in `hydrology/rainfall/extremes.py`
  with the documented start-year water year labeling convention, first-tie
  determinism, all-missing years that never invent a maximum, bounded
  exclusion/empty/empty-result diagnostics, and a derived provenance edge.
- Structural `candidate` registry entry
  `hydrology.extremes.annual_maxima` (version 1) in the distributed sample
  registry; the M1-T04 golden now expects both entries.
- New schema roots `ExtractionRecipe`, `AnnualMaximaEntry`, and
  `AnnualMaximaResult`; `FOUNDATION_SCHEMA_VERSION` bumped to 1.4.0
  (compatible additions).
- M2-T02 contract suite: hand-computed annual maxima, water year boundary
  dates, completeness policies, all-missing years, tie determinism,
  provenance, and recipe round-trip.

### Notes (M2-T02)

- POT extraction remains unimplemented by design; `ExtractionKind` is a
  closed enum that a future sourced ticket may extend. No statistical
  frequency claim is attached to the extraction.

### Added (M2-T03)

- First adopted scientific formulas of the project, each with an explicit
  source recorded in `.mampro/11-m2-t03-frequency-spec.md` §1: Gumbel and
  GEV fitted by L-moments (Hosking 1990; unbiased PWM of Landwehr et al.
  1979), lognormal fitted by moments of the log variate (Chow, Maidment &
  Mays 1988), with the stdlib `statistics.NormalDist` for the normal
  cdf/ppf.
- `hydrology.frequency` package: `Distribution`/`Estimator` protocols,
  `sample_lmoments`/`sample_first_lmoments`, frozen `GumbelDistribution`,
  `GevDistribution` (Hosking convention with the exact Gumbel limit at
  zero shape), and `LognormalDistribution`, all with cdf/ppf/return_level
  and numerical guards; dimensional values cross these APIs only as
  `CanonicalQuantity`.
- Sourced registry document `method_registry/v1/frequency-distributions.json`
  with three `implemented` entries carrying references, function pointers,
  and validation case identifiers.
- M2-T03 contract suites: independent expected values (exact-fraction PWM
  derivation recorded in `docs/verification/M2-T03.md`), analytical cdf
  anchors, cdf/ppf round-trips, monotonicity, GEV support boundaries, and
  pathological-sample guards.

### Notes (M2-T03)

- Sources were adopted by an explicit boundary decision (2026-08-19); no
  coefficient, tolerance, or expected value is treated as adopted beyond
  the fixtures documented in the verification report.
- No schema roots were added: fitted distributions are method values, not
  domain entities; `FOUNDATION_SCHEMA_VERSION` remains 1.4.0.

## [0.1.0] — 2026-08-15

### Added

- M0-T01 foundation tasks I-01 through I-08 with validation tasks V-01
  through V-07.
- Single Pint application registry and canonical SI ingress boundary.
- Structured diagnostics with a closed foundation code catalog.
- In-memory provenance DAG, origins, missingness, engineering decisions,
  and lifecycle contracts (`InputValue`, `InputDefinition`,
  `ResolvedInputSnapshot`, `MethodInvocation`, `MethodResult`).
- Method contracts, metadata, and in-memory registry with structural
  diagnostics; no method is registered as executable or validated.
- Canonical schema roots with deterministic in-memory JSON Schema export
  and explicit declaration of deferred dimensional models.
- Adapter shells: CLI (`flood-engine schemas`), registry JSON loader, and
  benchmark manifest shell; generated `schemas/v1` artifacts.
- Structural contract suites under `tests/architecture`, `tests/boundary`,
  `tests/contract`, and `tests/domain`, with fixtures under
  `tests/fixtures/contract`.

### Fixed

- DEF-001: the V-05 mutable-magnitude test was rewritten to assert the
  adopted scalar-only ingress rejection; see
  `docs/verification/defect-v05-mutable-magnitude.md`.

### Notes

- No formula, coefficient, design-code provision, scientific expected
  value, or tolerance is included. Design code and edition remain UNKNOWN.
