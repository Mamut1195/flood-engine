# M2-T01 — Spec: series de precipitación y QC determinista

**Estado:** spec adoptada para M2-T01 (flood-engine)
**Base:** `TICKETS.md` M2-T01; `DATA_MODEL.md` §3, §24, §25;
`FLOOD_ENGINE.md` §4; modelos de M1-T01/T02/T03/T05
(`.mampro/03…07`), `docs/verification/M1-flood-engine.md` §5.

## 1. Alcance

- `RainfallSeries` — entidad cruda (raw) de observación: timestamps
  tz-aware, valores `rainfall_intensity` con missingness posicional,
  `nominal_step` declarado opcional. Tolera duplicados, desorden,
  negativos y faltantes: es material de QC, no un evento canónico.
- `RainfallQCReport` — informe inmutable y determinista del QC:
  conteos + diagnostics; nunca muta la serie.
- `check_rainfall_series` — función pura de QC
  (`hydrology/rainfall/qc.py`).
- `aggregate_rainfall_series` — agregación temporal determinista con
  provenance (`hydrology/rainfall/aggregation.py`).

No hay interpolación, relleno de gaps, corrección de negativos,
homogeneización avanzada (non-goal del ticket), ni conversión
serie→`RainfallEvent` (workflow de tickets posteriores). El
`RainfallEvent` de M1-T05 permanece como única forma canónica uniforme.

## 2. Reglas de `RainfallSeries` (domain)

- Identidad: `series_id` y `timezone` no vacíos; `name`,
  `spatial_support` opcionales, nunca vacíos si presentes (patrón
  M1-T05).
- `timestamps`: no vacíos, tz-aware (naive ⇒ error de construcción).
  Duplicados y desorden se **toleran** y se diagnostican en QC; la serie
  cruda conserva el orden suministrado.
- `values`: igual longitud que `timestamps`; entradas `None` =
  observación ausente (missingness posicional, no borrado); las no-None
  exigen kind `rainfall_intensity` (kind distinto ⇒ error). Negativos se
  toleran en la entidad y se diagnostican en QC (a diferencia de
  `RainfallEvent`, que los rechaza: la serie es raw, el evento canónico).
- `nominal_step`: `CanonicalQuantity` kind `duration`, `value_si > 0`,
  opcional. Es el paso de registro **declarado por el boundary**; sin él
  el QC no evalúa gaps (nada se infiere por heurística, diseño §3.1).
- `provenance`: regla de nodo propio (fatal `FE-PROVENANCE-001` si la
  serie no está en su grafo; patrón `EngineeringParameter`).
- La construcción de la entidad no emite diagnostics de QC: el único
  diagnostic de construcción es el gap de provenance. El QC es una sola
  función explícita, no validación dispersa.

## 3. QC determinista (`check_rainfall_series`)

Retorna `RainfallQCReport` con conteos y diagnostics acotados (uno por
categoría, con el primer índice ofensor en el mensaje). Código único
`FE-BOUNDARY-001` (calidad de input en el boundary; precedente:
negativos de `Hydrograph`, spec M1-T05 §3). El catálogo cerrado no se
modifica.

| Condición | Severidad | Conteo en el report |
|---|---|---|
| Timestamp duplicado | ERROR | `duplicate_timestamp_count` (ocurrencias extra) |
| Par fuera de orden (`t[i+1] < t[i]`) | ERROR | `out_of_order_count` |
| Valor ausente (`None`) | WARNING | `missing_count` |
| Intensidad negativa | WARNING | `negative_count` |
| Gap: intervalo `> nominal_step` | WARNING | `gap_count` |
| Intervalo `0 < intervalo < nominal_step` | WARNING | `sub_step_count` |
| Sin `nominal_step` | INFO | `gaps_evaluated = False`, `gap_count = 0` |

- Gaps solo se evalúan si hay `nominal_step` **y** la serie es monótona
  sin duplicados; en otro caso se omiten (el orden ambiguo no permite
  medir intervalos).
- `is_monotonic`: sin duplicados ni desorden.
- `is_uniform`: monótona, `gaps_evaluated`, `gap_count == 0` y
  `sub_step_count == 0`.
- Comparación de intervalos: segundos exactos
  (`timedelta.total_seconds()` contra `nominal_step.value_si`); los
  fixtures usan pasos exactamente representables.
- El informe es determinista: misma serie ⇒ mismo report (mismo
  `model_dump`). La serie de entrada permanece byte-a-byte intacta
  (frozen): "no auto-delete" se garantiza por inmutabilidad + ausencia
  de operación de borrado.

## 4. Agregación con provenance (`aggregate_rainfall_series`)

Agregación temporal determinista a un paso objetivo múltiplo entero:
media aritmética de las intensidades de cada ventana (operación
aritmética invariante de kind; no es una fórmula hidrológica adoptada).

Precondiciones (violación ⇒ `ValueError`, nunca corrección silenciosa):

- serie fuente `is_valid` (sin fatal de provenance);
- QC de la fuente sin diagnostics ERROR ni WARNING (sin duplicados,
  desorden, faltantes, negativos, gaps ni sub-steps); INFO se ignora;
- `nominal_step` presente en la fuente;
- `target_step` kind `duration`, `value_si > 0`;
- ratio `target_step / nominal_step` entero ≥ 2;
- longitud de la serie divisible por el ratio (sin ventana parcial: no
  se trunca ni se inventa datos).

Resultado:

- timestamps = inicios de ventana; valores = medias de ventana kind
  `rainfall_intensity`; `nominal_step = target_step`; `timezone` y
  `spatial_support` heredados;
- provenance: grafo fuente + nodo `DERIVED_DATASET`/`DERIVED` con la
  nueva identidad + edge `serie fuente → serie derivada`; el resultado
  es `is_valid` y sin diagnostics;
- identidad nueva suministrada por el boundary (`new_series_id`,
  `name`, `label` opcionales): el engine no inventa identificadores.

## 5. Topología y schemas

- Nuevo subpackage `flood_engine.hydrology.rainfall` (concepto rainfall;
  diseño §3.1: cada pieza vive en el namespace del concepto que
  expresa). `tests/architecture/test_package_topology.py` actualiza su
  frozenset esperado (precedente: enmienda de capas en M1-T06).
- `RainfallSeries` y `RainfallQCReport` viven en `domain` (raíces de
  schema deben estar por debajo de `schemas` en el contrato de capas).
- `FOUNDATION_SCHEMA_VERSION` 1.2.0 → **1.3.0** (adición compatible:
  dos raíces nuevas).
- Export `flood_engine.domain`: `RainfallSeries`, `RainfallQCReport`.
- Export `flood_engine.hydrology.rainfall`: `check_rainfall_series`,
  `aggregate_rainfall_series`.

## 6. Tests

- `tests/domain/test_rainfall_series_contract.py` — reglas de
  construcción, tolerancia raw (duplicados/negativos/None), gap de
  provenance, round-trip JSON, inmutabilidad.
- `tests/domain/test_rainfall_qc_m2t01.py` — fixtures de gaps,
  duplicados, faltantes, negativos, desorden, timezone (naive rechazado
  en la entidad), serie limpia sin diagnostics, determinismo del report.
- `tests/domain/test_rainfall_aggregation_m2t01.py` — media de ventana
  con valores calculados a mano, edge/nodo de provenance, y rechazos:
  fuente sucia, ratio no entero, ratio 1, longitud no divisible, kind
  incorrecto.
- Regeneración de `schemas/v1` + drift gate; gates completos de
  `docs/development/quality-gates.md`.

## 7. Decisiones científicas

Ninguna. Los únicos números son aritmética de fixtures sintéticos
(medias exactas) y comparaciones de intervalos declarados. No se adopta
ningún método de homogeneización, relleno, ni convención de intensidad
duración/profundidad (las series depth-based quedan fuera hasta que un
ticket las especifique).
