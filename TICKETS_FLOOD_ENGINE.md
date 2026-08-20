# Tickets de `flood-engine`

**Fuente:** `mamut-flood-docs/TICKETS.md` (MAMUT Flood, v0.1).
**Generado:** 2026-08-19.
**Criterio:** solo tickets con `Repository: flood-engine`. Los tickets
compartidos ("Ambos") y los gates Playwright de milestone se listan al
final solo como referencia; su detalle vive en `TICKETS.md`.

Reglas globales aplicables (de `TICKETS.md`): no inventar ciencia; todo
cambio de fórmula/método exige source + registry + validation; todo bug
científico añade regression test; todo cambio de schema actualiza
generators/migrations.

## Resumen de estado

| Milestone | Tickets flood-engine | Estado |
|---|---|---|
| M0 | T01 | DONE |
| M1 | T01–T06 | DONE |
| M2 | T01–T06 | T01–T03 DONE (próximo: M2-T04) |
| M3 | T01–T06 | TODO |
| M10 | T01, T02, T04, T05 | TODO |

Evidencia de lo completado:

- M0-T01: `docs/verification/M0-T01.md`, `.mampro/02-foundation-tasks.md`.
- M1-T01…T06: `docs/verification/M1-flood-engine.md` (278 tests green,
  zero schema drift, specs `.mampro/03…08`).

---

# M0 — Fundaciones

## M0-T01 — Bootstrap de `flood-engine` con boundaries y tooling — DONE

**Goal:** Bootstrap de `flood-engine` con boundaries y tooling.

**Dependencies:** Ninguna.

**Implementation:** Crear `pyproject.toml`, layout `src/`, módulos
placeholder según `FLOOD_ENGINE.md`, Ruff, type checking, pytest,
coverage, docs y CI. Fijar baseline Python 3.12 en lock/env inicial. No
implementar fórmulas.

**Acceptance:** Instalación editable funciona; imports respetan
boundaries; tests placeholder green; no dependencia de
UI/network/solvers.

**Tests:** `ruff`; typecheck; `pytest`; build wheel/sdist.

**Non-goals:** Fórmulas hidrológicas; FastAPI; GIS pesado.

**Deliverables:** Repositorio compilable/instalable, CI, dependency
diagram y README.

---

# M1 — FloodEngine: dominio, unidades, provenance y validación base

## M1-T01 — Sistema de unidades y quantities canónicas — DONE

**Goal:** Implementar sistema de unidades y quantities canónicas.

**Dependencies:** M0-T01.

**Implementation:** Integrar Pint/equivalente; definir cantidades
principales; conversion boundary; reject NaN/Inf; política SI interno;
serialization tests.

**Acceptance:** APIs públicas científicas no aceptan valores ambiguos
sin unidad/quantity cuando aplique; conversiones comunes son reversibles
dentro de tolerancia.

**Tests:** unit/property tests; invalid inputs; SI/display round-trip.

**Non-goals:** UI formatting.

**Deliverables:** units module + docs.

## M1-T02 — Provenance, origin types y EngineeringDecision — DONE

**Goal:** Implementar provenance, origin types y EngineeringDecision.

**Dependencies:** M1-T01.

**Implementation:** Modelos para
observed/imported/derived/inferred/assumed/calibrated/user_adopted;
source refs; decisions; immutable snapshots/hashes conceptuales.

**Acceptance:** Se puede trazar un parameter desde source → derivation →
adoption; origin nunca se infiere por valor.

**Tests:** serialization; missing refs; hash stability fixtures.

**Non-goals:** Project filesystem audit.

**Deliverables:** domain/provenance models.

## M1-T03 — Diagnostics estructurados — DONE

**Goal:** Implementar diagnostics estructurados.

**Dependencies:** M1-T01.

**Implementation:** Severity, stable codes, entity refs, remediation,
source; helpers para aggregate/fatal gate.

**Acceptance:** No se usan strings libres como único mecanismo de error
científico; diagnostics serializan por schema.

**Tests:** schema; severity ordering; aggregation; invalid code.

**Non-goals:** UI diagnostics center.

**Deliverables:** diagnostics module.

## M1-T04 — Method Registry loader/validator — DONE

**Goal:** Implementar Method Registry loader/validator.

**Dependencies:** M1-T02, M1-T03.

**Implementation:** Schema YAML/JSON para method
id/version/category/references/inputs/applicability/limitations/status/function/validation
cases. Loader rechaza duplicate IDs, missing reference, malformed ranges.

**Acceptance:** Registry vacío/fixture válido carga determinísticamente;
invalid registry produce diagnostics precisos.

**Tests:** goldens; duplicate; missing reference; invalid units/ranges.

**Non-goals:** Llenar catálogo completo.

**Deliverables:** registry schema + loader + sample methods.

## M1-T05 — Entidades base watershed/rainfall/hydrograph/scenario — DONE

**Goal:** Definir entidades base de
watershed/rainfall/hydrograph/scenario.

**Dependencies:** M1-T01–T03.

**Implementation:** Pydantic models versionados, timestamps/timezone
policy, missingness enums, immutable run input snapshots. No GIS
implementación.

**Acceptance:** JSON Schema generado; TS consumer compila; invalid
shapes fallan con mensajes útiles. (El acceptance "TS consumer compila"
se emite en `mamut-flood`, M0-T03.)

**Tests:** round-trip; schema; missingness; time ordering.

**Non-goals:** Raster geometry internals.

**Deliverables:** domain models + schemas.

## M1-T06 — Benchmark/validation harness — DONE

**Goal:** Crear benchmark/validation harness.

**Dependencies:** M1-T03, M1-T04.

**Implementation:** Manifest de case, expected, tolerance/rationale,
source, runner; categories analytical/textbook/independent/regression;
CLI `benchmark run`.

**Acceptance:** Dos fixtures sintéticos no científicos demuestran
pass/fail/tolerance reporting; tolerance must be case-specific.

**Tests:** runner tests; expected fail; malformed manifest.

**Non-goals:** Métodos reales aún.

**Deliverables:** benchmark harness + CLI.

---

# M2 — Precipitación, extremos, frecuencia e IDF

## M2-T01 — Modelo de series de precipitación y QC determinista — DONE

**Goal:** Modelo de series de precipitación y QC determinista.

**Dependencies:** M1.

**Implementation:** RainfallSeries/Event; units/timezone;
duplicate/missing/negative/gap diagnostics; no auto-delete; aggregation
helper con provenance.

**Acceptance:** QA report identifica fixtures con gaps/duplicates; raw
values remain unchanged.

**Tests:** property/unit; timezone; missing; duplicate; negative.

**Non-goals:** Homogeneización avanzada.

**Deliverables:** rainfall models/QC.

## M2-T02 — Extracción de series de extremos — DONE

**Goal:** Extracción de series de extremos.

**Dependencies:** M2-T01.

**Implementation:** Annual maxima con reglas de completeness/water
year; design extensible para POT posterior. Persistir extraction recipe.

**Acceptance:** Fixture sintético produce máximos esperados; incomplete
year policy visible.

**Tests:** analytical fixtures; boundary dates; missing periods.

**Non-goals:** POT production.

**Deliverables:** extremes module + registry entries.

## M2-T03 — Distribuciones Gumbel, GEV y Lognormal — DONE

**Goal:** Distribuciones Gumbel, GEV y Lognormal.

**Dependencies:** M2-T02.

**Implementation:** Interfaces Distribution/Estimator; parameterization
documentada; fit/cdf/ppf/return level; numerical guards; registry/source
entries antes de validated status.

**Acceptance:** Analytical/reference fixtures pasan con tolerancia
explícita; cdf/ppf properties green.

**Tests:** independent reference values; properties; pathological
samples.

**Non-goals:** Declarar una distribución universalmente mejor.

**Deliverables:** frequency implementations + validation cases.

## M2-T04 — Log-Pearson III tras source specification — TODO

**Goal:** Implementar Log-Pearson III tras source specification.

**Dependencies:** M2-T02.

**Implementation:** Especificar log base, estimator, skew treatment y
conventions desde referencia técnica. Implementar solo luego de spec
review.

**Acceptance:** Benchmarks independientes documentan expected values y
conventions.

**Tests:** reference cases; unit/probability properties.

**Non-goals:** Regional skew si no está fuente/especificado.

**Deliverables:** LP3 module + source note.

## M2-T05 — Goodness-of-fit, information criteria y confidence — TODO

**Goal:** Goodness-of-fit, information criteria y confidence strategy.

**Dependencies:** M2-T03/T04.

**Implementation:** Implementar solo criterios especificados: AIC/BIC;
KS/AD cuando assumptions/test formulation definidas; QQ data; CI method
inicial. UI contract no crea magic score.

**Acceptance:** MethodComparison presenta métricas por nombre/sentido y
warnings; no auto-select sin policy.

**Tests:** known datasets; metric direction; CI coverage smoke.

**Non-goals:** Ranking universal.

**Deliverables:** comparison/result models.

## M2-T06 — Modelo IDF y ajuste/import — TODO

**Goal:** Modelo IDF y ajuste/import.

**Dependencies:** M2-T02–T05.

**Implementation:** Separar raw duration maxima, frequency models,
return levels, IDF representation. Soportar imported IDF y
station-derived initial formulation especificada. Validar monotonic
expectations solo donde sea metodológicamente correcto.

**Acceptance:** Consulta intensity(duration,T) reproduce fixtures;
source/period/convention preserved.

**Tests:** reference tables; interpolation; extrapolation warning;
units.

**Non-goals:** Regionalización automática.

**Deliverables:** IDF module + schemas.

---

# M3 — Tormentas de diseño, Tc, pérdidas, hidrogramas y routing

## M3-T01 — Alternating-block design storm y RainfallEvent builder — TODO

**Goal:** Alternating-block design storm y RainfallEvent builder.

**Dependencies:** M2.

**Implementation:** Implementar algoritmo desde spec/referencia,
timestep/duration, hyetograph volume checks, provenance.

**Acceptance:** Fixture IDF produce blocks esperados;
total/peak/time metadata correctos.

**Tests:** reference/hand case; units; edge durations.

**Non-goals:** Chicago aún si no especificado.

**Deliverables:** design_storm module.

## M3-T02 — Time of concentration framework y primeros métodos — TODO

**Goal:** Time of concentration framework y primeros métodos validados.

**Dependencies:** M1 registry.

**Implementation:** Method comparison framework; implementar 2–3 métodos
solo con fuentes/rangos claros; composite travel time model si
especificado. No auto-adopt.

**Acceptance:** Cada method returns applicability; outside range warns;
comparison is stable.

**Tests:** reference cases; unit conversions; invalid slopes/lengths.

**Non-goals:** Decenas de fórmulas.

**Deliverables:** Tc methods + comparison.

## M3-T03 — Loss model API + Initial&Constant y CN — TODO

**Goal:** Loss model API + Initial&Constant y CN.

**Dependencies:** M3-T01.

**Implementation:** LossModel interface; implement Initial&Constant;
Curve Number con lookup rule separated from land cover; initial
abstraction convention explicit.

**Acceptance:** Mass balance rainfall = loss + excess; CN hard range;
candidate CN cannot become adopted silently.

**Tests:** reference examples; limiting values; volume balance.

**Non-goals:** Automatic landcover→CN.

**Deliverables:** loss modules.

## M3-T04 — Horton y Green-Ampt — TODO

**Goal:** Horton y Green-Ampt.

**Dependencies:** M3-T03.

**Implementation:** Implement state/time integration from sourced
formulations; parameters/units and ponding/transition treatment
explicit.

**Acceptance:** Reference/independent cases pass; mass conservation
within per-case tolerance.

**Tests:** reference; timestep convergence check; limits.

**Non-goals:** Unsourced variants.

**Deliverables:** loss methods + registry.

## M3-T05 — Unit hydrograph transforms — TODO

**Goal:** Unit hydrograph transforms.

**Dependencies:** M3-T03.

**Implementation:** Implement NRCS/SCS UH first; Clark when source/spec
ready. Ensure unit-volume normalization and convolution.

**Acceptance:** Synthetic excess rainfall yields expected volume and
peak/timing cases.

**Tests:** unit hydrograph volume; textbook; timestep.

**Non-goals:** Snyder unless sourced.

**Deliverables:** transform modules.

## M3-T06 — Routing: Muskingum y candidate Muskingum-Cunge — TODO

**Goal:** Routing: Muskingum y candidate Muskingum-Cunge.

**Dependencies:** M3-T05.

**Implementation:** Implement Muskingum with parameter/stability
diagnostics; Muskingum-Cunge only if geometry/formulation spec approved.

**Acceptance:** Mass balance and reference hydrograph cases pass;
unstable timestep diagnostic.

**Tests:** textbook/reference; constant inflow; impulse; balance.

**Non-goals:** Reservoir network editor.

**Deliverables:** routing module.

---

# M10 — Calibración, sensibilidad e incertidumbre

## M10-T01 — Observation/Objective domain — TODO

**Goal:** Observation/Objective domain.

**Dependencies:** M1/M3.

**Implementation:** Models observations, masks, time alignment,
objective functions NSE/KGE/RMSE/MAE/peak/volume as sourced/spec; no
universal metric.

**Acceptance:** Synthetic perfect match gives expected objective;
missing/masked policy explicit.

**Tests:** analytical cases; time alignment.

**Non-goals:** Flood extent objectives yet.

**Deliverables:** objective module.

## M10-T02 — Generic calibration problem/optimizer baseline — TODO

**Goal:** Generic calibration problem/optimizer baseline.

**Dependencies:** M10-T01.

**Implementation:** CalibrationProblem, bounds, callbacks, seed;
implement one deterministic/bounded strategy and one global candidate
only if justified; failed simulation policy.

**Acceptance:** Synthetic simulator recovers known parameter within
tolerance; boundary/failure cases handled.

**Tests:** synthetic recovery; seed; bound; failure.

**Non-goals:** Solver-specific calibration UI.

**Deliverables:** calibration core.

## M10-T04 — Sensitivity OAT/local — TODO

**Goal:** Sensitivity OAT/local.

**Dependencies:** M10-T01.

**Implementation:** Define perturbation rules, output
sensitivities/elasticity when meaningful, warnings near bounds.

**Acceptance:** Analytical function sensitivity matches derivative
expectation within tolerance.

**Tests:** analytical tests.

**Non-goals:** Sobol/Morris production.

**Deliverables:** sensitivity module.

## M10-T05 — Monte Carlo core — TODO

**Goal:** Monte Carlo core.

**Dependencies:** M1, M10.

**Implementation:** UncertainParameter distributions, seed, sample
table, failure accounting, scalar summaries. No default distribution by
parameter name.

**Acceptance:** Known distributions sampled reproducibly; bounds and
quantile statistical tests pass.

**Tests:** statistical/property tests.

**Non-goals:** Correlated distributions unless explicitly implemented.

**Deliverables:** uncertainty module.

---

# Excluidos de este archivo (referencia)

Tickets que tocan `flood-engine` pero cuyo Repository es `mamut-flood`
o "Ambos"; el detalle completo vive en `mamut-flood-docs/TICKETS.md`:

- Gates Playwright de milestone: M0-T08, M1-T07, M2-T08, M3-T08,
  M10-T08 (y restantes).
- M2-T07 (UI Rainfall workspace), M3-T07 (scenario integrado + UI).
- M6-T03 (terrain→basin adapter), M6-T04 (rainfall workflow),
  M6-T05 (hydrology scenario execution).
- M10-T03 (orquestación sidecar), M10-T06 (ensemble pipeline),
  M10-T07 (calibration UX).
- M11-T07 (flood extent metrics, `flood-engine` + app).
- M12-T04 (HazardClassificationPack, Ambos).
- M4, M5, M7, M8, M9, M13, M14, M15 son íntegramente `mamut-flood`/docs.
