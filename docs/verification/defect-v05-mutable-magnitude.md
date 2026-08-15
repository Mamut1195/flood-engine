# Defect DEF-001 — V-05 mutable-magnitude contract conflict

**Date discovered:** 2026-08-15 (baseline gate before M0-T01 task I-06)
**Status:** resolved — test aligned with the adopted ingress policy

## Symptom

`pytest` failed on
`tests/domain/test_lifecycle_contract.py::test_v05_quantity_magnitude_is_deeply_immutable`:
constructing an `InputValue` with a mutable `array("d", [3.0])` magnitude
raised `TypeError` from `flood_engine.units.canonical.validate_quantity_magnitude`,
while the test expected construction to succeed and then observe copy-on-read
isolation of the stored magnitude.

## Root cause

Two delivered V-05-era artifacts encode contradictory contracts:

1. `src/flood_engine/units/canonical.py` adopts a scalar-only ingress policy
   (`_SUPPORTED_SCALAR_MAGNITUDE_TYPES = (complex, float, int, Decimal,
   Fraction)`), documented in-module and consistent with the no-NumPy stack
   decision in `.mampro/00-project.md` (Stack).
2. The failing test encoded accept-and-isolate semantics for mutable array
   magnitudes. That behavior would require defensive copy-on-read
   reconstruction and contradicts:
   - the scalar-only ingress policy in `canonical.py`;
   - `MethodResult` rejection of mutable values
     (`_contains_mutable_value` in `domain/lifecycle.py`);
   - the deferred array-representation decision
     (`.mampro/01-architecture-design.md` §7.2 and §12).

No other test asserted accept-and-isolate behavior; the V-03 boundary tests
cover scalar magnitudes only. The full suite had not been re-run green after
the scalar-only hardening.

## Resolution

The adopted foundation invariant is: **a mutable magnitude never enters a
frozen model because it is rejected at ingress** (fail loudly instead of
silently approximating). The test was rewritten to assert that rejection. The
invariant named by the test — "a mutable Pint magnitude must not remain
mutable inside a frozen model" — is preserved; rejection is the stronger
enforcement of it.

Per `.mampro/02-foundation-tasks.md` rule 5, this record exists because a
verification discrepancy was detected. Neither the contract nor an expected
value was adjusted to force a pass; the contradicting artifact was identified
and the documented policy was kept.

## Permanent regression

`tests/domain/test_lifecycle_contract.py::test_v05_quantity_magnitude_is_deeply_immutable`
now asserts that mutable magnitudes are rejected at lifecycle ingress.
