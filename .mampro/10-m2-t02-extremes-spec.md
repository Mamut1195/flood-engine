# M2-T02 — Spec: extracción de series de extremos (annual maxima)

**Estado:** spec adoptada para M2-T02 (flood-engine)
**Base:** `TICKETS.md` M2-T02; `DATA_MODEL.md` §3, §24;
`.mampro/09-m2-t01-rainfall-qc-spec.md`; registry de M1-T04
(`.mampro/06-m1-t04-registry-spec.md`).

## 1. Alcance

Extracción determinista de máximos anuales (annual maxima) de una
`RainfallSeries` cruda, con reglas de water year y completeness
**declaradas por el boundary**, y recipe de extracción persistida en el
resultado. Diseño extensible para POT posterior: el kind de extracción
es un enum cerrado que futuros tickets sourced pueden extender; este
ticket **no** implementa POT (non-goal del ticket).

- `ExtractionRecipe`, `AnnualMaximaEntry`, `AnnualMaximaResult` —
  modelos frozen en `domain/extremes.py` (raíces de schema).
- `extract_annual_maxima` — función pura en
  `hydrology/rainfall/extremes.py`.
- Entrada estructural `candidate` en el registry distribuido
  (`hydrology.extremes.annual_maxima`, versión 1).

No hay distribución de frecuencia, test estadístico, ni corrección de
sesgo: pertenecen a M2-T03+.

## 2. Modelos (domain)

### ExtractionRecipe
- `kind: ExtractionKind` — enum cerrado, único miembro `annual_maxima`.
- `water_year_start_month: int` 1..12, requerido (sin default: la
  convención la declara el boundary).
- `minimum_observations_per_year: int >= 1`, requerido.
- `incomplete_policy: IncompleteYearPolicy` — enum cerrado
  `exclude | include`, requerido (la política nunca es implícita).

### Convención de water year (estructural, documentada)
El label de un water year es el año en que **empieza** el período:
para timestamp de mes `m` y año `y` con start month `S`,
`label = y si m >= S, y - 1 en otro caso`. Con `S = 1` coincide con el
año calendario. No se adopta ninguna convención hidrológica nacional;
es una regla de etiquetado determinista del engine.

### AnnualMaximaEntry
- `water_year_label: int`, `timestamp: datetime` tz-aware (instante del
  máximo), `value: CanonicalQuantity` kind `rainfall_intensity`,
  `observation_count: int >= 0` (observaciones no-None del water year),
  `is_complete: bool` (`observation_count >= minimum_observations_per_year`).

### AnnualMaximaResult (EntityModel)
- `result_id`, `name` opcional, `timezone` heredado, `source_series_id`,
  `recipe: ExtractionRecipe`, `entries: tuple[AnnualMaximaEntry, ...]`
  ordenado por `water_year_label` ascendente, `provenance`,
  `diagnostics`. Regla de nodo propio (patrón M1-T05).

## 3. Extracción (`extract_annual_maxima`)

Precondiciones (`ValueError`):

- serie fuente `is_valid` (sin fatal de provenance);
- `result_id` no vacío.

Reglas:

- agrupación por water year label; solo participan valores no-None
  (los None cuentan para `observation_count` de su año pero no compiten);
- máximo por `value_si`; empate ⇒ primer timestamp en orden suministrado
  (determinista);
- año incompleto (`observation_count < minimum_observations_per_year`):
  con `exclude` no produce entrada y se registra; con `include` produce
  entrada con `is_complete = False`;
- año con observaciones pero todos sus valores None: nunca produce
  entrada (no se inventa un máximo) y se registra como año vacío;
- entradas ordenadas por label ascendente.

Diagnostics del resultado (acotados, `FE-BOUNDARY-001`; el catálogo no
se extiende):

- WARNING único listando labels de años excluidos por incompletos
  (solo si `exclude` y hubo exclusiones);
- WARNING único listando labels de años con todos los valores ausentes;
- WARNING único si el resultado no produjo ninguna entrada.

Provenance: grafo fuente + nodo `DERIVED_DATASET`/`DERIVED` con
`result_id` + edge `serie fuente → resultado`.

## 4. Registry

Entrada estructural en `method_registry/v1/foundation-samples.json`:

- `method_id` `hydrology.extremes.annual_maxima`, versión `1`,
  categoría `hydrology`, estado **`candidate`** (sin referencia: la
  regla de estado de M1-T04 no exige referencia a `candidate`);
- `function` apunta a
  `flood_engine.hydrology.rainfall.extremes.extract_annual_maxima`;
- applicability/limitations declaran explícitamente que es una receta
  estructural de reducción de datos sin claim estadístico ni fuente
  adoptada.
- El golden `test_m1t04_distributed_sample_document_loads_cleanly`
  actualiza su tupla esperada de `method_ids` (precedente: enmiendas de
  M1-T06).

## 5. Schemas y tests

- Raíces nuevas: `ExtractionRecipe`, `AnnualMaximaEntry`,
  `AnnualMaximaResult` (+ enums como definiciones del schema de la
  receta/entradas). `FOUNDATION_SCHEMA_VERSION` 1.3.0 → **1.4.0**
  (adición compatible).
- Tests (`tests/domain/test_annual_maxima_m2t02.py`):
  - fixture analítico de 3 años calendario (S=1) con máximos esperados
    calculados a mano;
  - water year con S=10: fechas frontera (30-sep vs 01-oct) caen en el
    label correcto;
  - año incompleto con `exclude` (ausente + diagnostic) y con `include`
    (entrada `is_complete=False`);
  - año con todos los valores None ⇒ sin entrada + diagnostic;
  - empate ⇒ primer timestamp;
  - serie inválida (provenance fatal) ⇒ ValueError;
  - edge/nodo de provenance del resultado;
  - recipe round-trip JSON; inmutabilidad.
- Test de registry: golden actualizado con la nueva entrada.

## 6. Decisiones científicas

Ninguna. La extracción es una reducción de datos determinista
(max por grupo); los expected de los tests son máximos evidentes de
fixtures sintéticos. No se declara ninguna convención hidrológica de
water year como adoptada para Ecuador ni para ningún código de diseño.
