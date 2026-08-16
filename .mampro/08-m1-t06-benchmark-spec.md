# M1-T06 — Spec del benchmark/validation harness

**Estado:** spec adoptada para M1-T06 (flood-engine)
**Base:** `FLOOD_ENGINE.md` §24-§25, `QA_VALIDATION.md` §8, `TICKETS.md`
M1-T06, y el shell I-07 (`adapters/benchmarks/*`).

## 1. Alcance

Completar el harness estructural de benchmarks:

1. Manifest completo: `case_id`, `inputs`, `expected`, tolerancia por caso
   con razón, fuente y categoría de referencia (ya existente).
2. Runner determinista que compara `actual` contra `expected` con la
   tolerancia declarada en el manifest (nunca una tolerancia global).
3. Registro de casos estructurales de fundación (no científicos) y CLI
   `flood-engine benchmark run <documento>`.
4. Dos fixtures sintéticos distribuidos en `benchmarks/manifests/` que
   demuestran pass y fail/tolerance reporting.

Los modelos viven en la capa de adapters (topología §3); no se agregan
directorios core nuevos y el harness no entra en las raíces de
`schemas/v1` (la capa schemas está por debajo de adapters).

## 2. Reglas de comparación (estructurales)

- Numéricos (escalares o `CanonicalQuantity.value_si`):
  - cota absoluta: `|actual - expected| <= absolute`;
  - cota relativa: `|actual - expected| / |expected| <= relative`
    (expected == 0 con cota relativa ⇒ status `error`);
  - ambas cotas declaradas ⇒ ambas deben cumplirse;
  - sin cotas ⇒ igualdad exacta.
- `CanonicalQuantity`: los kinds deben coincidir (mismatch ⇒ `error`).
- No numéricos: igualdad exacta.
- Status: `pass` | `fail` | `error` (StrEnum cerrado).

## 3. Casos de fundación (no científicos)

- `foundation.identity.v1` — devuelve el expected del manifest (demuestra
  `pass`).
- `foundation.offset.v1` — devuelve expected + 0.5 (demuestra `fail` si la
  tolerancia no cubre 0.5 y `pass` si lo cubre).

Ningún caso invoca hidrología/hidráulica; son utilidades estructurales del
harness.

## 4. CLI

```text
flood-engine benchmark run <documento.json>
```

Carga el documento, valida los manifests, ejecuta cada caso registrado e
imprime un reporte JSON. Exit codes: 0 todos pass; 1 algún fail/error;
2 diagnóstico fatal de carga.

## 5. Tests

- Runner: pass con tolerancia absoluta/relativa, fail fuera de tolerancia,
  igualdad exacta sin cotas, mismatch de kind ⇒ error, expected cero con
  cota relativa ⇒ error.
- Caso no registrado ⇒ error con remediation.
- Manifestos malformados (fixtures existentes) siguen produciendo
  diagnostics de carga.
- CLI: fixture pass ⇒ exit 0 y reporte parseable; fixture fail ⇒ exit 1.
