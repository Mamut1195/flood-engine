# M1-T05 — Spec de entidades base: watershed/rainfall/hydrograph/scenario

**Estado:** spec adoptada para M1-T05 (flood-engine)
**Base:** `DATA_MODEL.md` §3, §11, §24, §25; `FLOOD_ENGINE.md` §12;
`TICKETS.md` M1-T05; modelos de M1-T01/T02.

## 1. Alcance

Entidades Pydantic congeladas y versionadas, sin GIS:

- `Watershed`, `Subbasin` — identidad, área canónica, característica
  opcional con regla de missingness.
- `RainfallEvent` — serie intensidad/tiempo con validación canónica.
- `Hydrograph` — serie caudal/tiempo con diagnóstico de calidad mínimo.
- `Scenario`, `ScenarioOverride`, `ResolvedScenario` — herencia declarativa
  sin deep-copy.

Todas llevan `provenance: ProvenanceGraph` y la regla de nodo propio
(diagnostic fatal, patrón de `EngineeringParameter`). No hay funciones de
resolución de escenarios ni integración de hidrogramas: pertenecen a M3-T07
y M3-T05.

## 2. Política de tiempo

- `datetime` siempre tz-aware; timestamps naive se rechazan (DATA_MODEL §24).
- Series estrictamente crecientes en el tiempo.
- `RainfallEvent` exige paso temporal uniforme (los gaps/irregularidades se
  resuelven en QC antes de construir el evento; el evento canónico es
  uniforme).

## 3. Reglas por entidad

### Watershed / Subbasin
- `area` kind `area` (error de construcción si difiere).
- `main_channel_length` opcional; si está ausente exige `missingness`
  explícito (patrón `InputValue`); presente + missingness ⇒ error.
- Subbasin referencia `watershed_id`.

### RainfallEvent
- `timestamps` e `intensities` de igual longitud, no vacías.
- intensidades kind `rainfall_intensity`, `value_si >= 0` (negativo ⇒ error).
- paso uniforme entre timestamps.
- `timezone` (convención fuente) y `spatial_support`/`temporal_pattern`
  opcionales, nunca vacíos si presentes.

### Hydrograph
- `discharges` kind `discharge`; valores negativos ⇒ **warning**
  `FE-BOUNDARY-001` (se señala, no se oculta ni se corrige).
- tiempo estrictamente creciente y tz-aware.

### Scenario / ResolvedScenario
- `Scenario`: `parent_id` opcional; overrides con `path` único (duplicado ⇒
  error de construcción).
- `ScenarioOverride.value`: `CanonicalQuantity | float | int | str | bool`
  (valores persistibles; sin bare floats dimensionales).
- `ResolvedScenario`: conjunto plano e inmutable de valores resueltos con
  `path` únicos; la resolución en sí es workflow (M3-T07).

## 4. Schemas y tests

- Raíces nuevas: las siete entidades; `FOUNDATION_SCHEMA_VERSION` → `1.2.0`
  (adición compatible).
- Tests: round-trip JSON, missingness, orden temporal, paso uniforme,
  negativos, nodo de provenance, inmutabilidad. El acceptance "TS consumer
  compila" queda del lado `mamut-flood` (M0-T03); aquí se emiten los
  artifacts `schemas/v1`.
