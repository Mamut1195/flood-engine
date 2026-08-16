# M1 — FloodEngine: dominio, unidades, provenance y validación (flood-engine)

**Fecha:** 2026-08-15
**Repositorio:** `flood-engine` (rama `main`)
**Alcance:** tickets M1-T01…T06. Cero fórmulas, coeficientes, expected
científicos o tolerancias de ingeniería; el design code permanece UNKNOWN.

## 1. Tickets cerrados

| Ticket | Entregado | Spec/evidencia |
|---|---|---|
| M1-T01 | Serialización canónica de cantidades, vocabulario de display curado, egreso SI, kinds cerrados | `.mampro/03-m1-t01-units-spec.md`, `docs/units.md` |
| M1-T02 | Hash canónico (`canonical_json/canonical_hash`), `EngineeringParameter` con trazabilidad source→derivation→adoption, `upstream_of`, `merge_collections` | `.mampro/04-m1-t02-provenance-spec.md` |
| M1-T03 | Cierre de diagnostics por schema (round-trip + estructura del JSON Schema) | `.mampro/05-m1-t03-diagnostics-closure.md` |
| M1-T04 | Registry completo: `MethodRange`, rangos por input, `applicability`, `function`, regla de estado no-candidate con referencia, goldens | `.mampro/06-m1-t04-registry-spec.md` |
| M1-T05 | Entidades base sin GIS: Watershed/Subbasin, RainfallEvent, Hydrograph, Scenario/ResolvedScenario; 7 raíces de schema nuevas | `.mampro/07-m1-t05-entities-spec.md` |
| M1-T06 | Benchmark harness: manifest completo, runner determinista, casos foundation, CLI `benchmark run` | `.mampro/08-m1-t06-benchmark-spec.md` |

## 2. Gates (rerun final)

| Gate | Resultado |
|---|---|
| `uv run ruff check .` | 0 |
| `uv run ruff format --check .` | 0 |
| `uv run mypy --strict src/flood_engine` | 0 (58 archivos) |
| `uv run lint-imports` | 0 (4 contratos KEPT; capas amendadas en T06) |
| `uv run pytest` | **278 passed** |
| Regeneración `schemas/v1` + `git diff` | 0 drift |
| `uv build` | 0 |

`FOUNDATION_SCHEMA_VERSION` 1.2.0 (raíces: 21 modelos + manifest).

## 3. Cambios de contrato registrados

- Versionado de schema: 1.0.0 → 1.1.0 (T04) → 1.2.0 (T05).
- Import-linter: `adapters.cli` como capa superior que compone
  `adapters.benchmarks` (T06); contratos KEPT.
- YAML en el loader del registry: se mantiene no-soportado (decisión M0,
  re-confirmada en el spec T04).
- Mismatch value/kind en parámetros y entidades: error de construcción;
  gaps de provenance: diagnostics fatales.

## 4. Decisiones científicas

Ninguna: los números introducidos son definiciones metrológicas exactas del
SI Brochure (tabla 8 y prefijos) y offsets estructurales de fixtures. El
registry está poblado solo con ejemplos estructurales `candidate` y
`sourced` sintéticos.

## 5. Pendiente fuera de este alcance

- **M1-T07 (gate Playwright)** requiere el Engine Lab de `mamut-flood`;
  queda pendiente hasta retomar ese repositorio.
- El acceptance "TS consumer compila" de M1-T05 se emitirá en `mamut-flood`
  (M0-T03), que consumirá `schemas/v1`.
- Serializadores Pint/Pydantic completos para lifecycle: los modelos
  dimensionales del lifecycle siguen declarados deferred en
  `flood_engine.schemas.models` (M2/M3 introducirán sus formas).

## 6. Limitaciones conocidas

- `RainfallEvent` exige paso uniforme: series irregulares pasan por QC
  (M2-T01) antes de construir el evento.
- `ResolvedScenario` valida estructura; la resolución de cadenas es
  workflow (M3-T07).
- Los casos de benchmark son estructurales; casos científicos llegan con
  métodos sourced (M2/M3).
