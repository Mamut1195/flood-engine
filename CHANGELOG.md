# Changelog

Notable structural changes to this foundation package are recorded here.
Scientific methods are not versioned through this file; they follow the
method-registry states (`candidate` through `validated`) once sourced.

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
