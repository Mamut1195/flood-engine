# Diseño arquitectónico inicial — `flood-engine`

**Estado:** foundation design, sin implementación de producción  
**Proyecto:** `flood-engine` independiente  
**Python:** 3.12  
**Base documental:** `.mampro/00-project.md`, `mamut-flood-docs/ARCHITECTURE.md`,
`FLOOD_ENGINE.md`, `DATA_MODEL.md`, `DECISIONS.md`, `QA_VALIDATION.md` y
`TICKETS.md` / M0-T01.

Las etiquetas de este documento significan:

- **[CONFIRMED]**: declarado por el contrato o por la documentación hermana.
- **[DECIDED]**: decisión arquitectónica adoptada en este diseño.
- **[DEFERRED]**: deliberadamente fuera de esta foundation.
- **[BLOCKED]**: requiere una decisión científica o de proyecto antes de
  implementarse.

## 1. Objetivo y límites de esta foundation

### 1.1 Objetivos

Esta foundation debe dejar un límite ejecutable y comprobable para que una
invocación científica futura pueda:

1. recibir datos construidos en memoria y cantidades Pint;
2. trabajar en SI canónico después de una normalización única de entrada;
3. devolver un resultado inmutable acompañado por diagnostics y provenance;
4. distinguir definición de entrada, ejecución, resultado y trabajo externo;
5. ser importable y testeable sin filesystem, red, FastAPI, GIS ni ejecutables
   de solvers;
6. permitir que CLI, loaders de registry y benchmarks sean reemplazables;
7. evitar que la frontera de imports se degrade silenciosamente;
8. producir los schemas canónicos del engine sin duplicarlos manualmente en
   API, proyecto o TypeScript.

No se implementan fórmulas, ecuaciones, coeficientes, métodos hidrológicos ni
métodos hidráulicos en esta etapa.

### 1.2 No objetivos

Quedan fuera de `flood-engine`:

- FastAPI, HTTP, IPC, autenticación y lifecycle de sidecar;
- Vue, TypeScript de aplicación, Tauri y UI;
- filesystem, base de datos, cache, descargas y red;
- GIS, raster, CRS, GeoPandas, Rasterio y Earth Engine;
- ejecución, instalación o parsing de SFINCS, SWMM, Wflow o TELEMAC;
- almacenamiento de proyectos `.mflood` / `.mfloodx`;
- selección automática de métodos o parámetros;
- fórmulas y constantes sin fuente, edición, unidades y validación;
- hashes de assets, rutas o proyectos;
- decisiones de code edition: el contrato aún no tiene ninguna adoptada.

El `flood-engine` puede distribuir adapters Python, pero estos permanecen en
un namespace aislado y nunca son dependencias del dominio científico.

## 2. Decisiones arquitectónicas

### 2.1 Frontera principal

**[DECIDED]** El paquete se divide en dominio científico en memoria y adapters
externos. La regla operacional es:

```text
external adapter  →  domain boundary  →  pure scientific core
```

El core no conoce cómo se construyó un objeto, dónde se guardará, quién lo
invocó ni cómo se presentará. Una prueba de la frontera será ejecutar una
invocación con objetos creados directamente en memoria, sin crear ningún
archivo ni abrir ninguna conexión.

### 2.2 Dependencias de Python

**[DECIDED]** El baseline de tooling será:

- `uv` para entorno, resolución, `uv.lock`, instalación reproducible y
  ejecución (`uv sync`, `uv run`);
- Ruff para lint y formato;
- `mypy --strict` como gate del dominio;
- pytest para tests y fixtures de contrato.

**Tradeoff:** añade un lockfile y una herramienta de entorno que el equipo
debe conocer, pero evita que la reproducibilidad científica dependa de pip
global, reduce divergencias entre máquinas y hace explícito el entorno de
ejecución. Ruff concentra formato y lint; `mypy --strict` exige más anotaciones
en la frontera Pint/Pydantic, pero hace visibles APIs ambiguas antes de que
lleguen a un cálculo. pytest se mantiene simple y compatible con los gates de
worked examples futuros.

Estas herramientas no autorizan todavía NumPy, SciPy, xarray ni otra librería
numérica: esas dependencias siguen **UNKNOWN** en el contrato.

### 2.3 Pint registry único y quantities

**[DECIDED]** `flood_engine.units` es el único owner del `UnitRegistry` del
proceso. La registry se crea una sola vez y se expone como la registry de
aplicación; ningún módulo científico crea una segunda registry.

Las APIs dimensionales públicas usan aliases semánticos sobre
`pint.Quantity[float]` —por ejemplo, `Length`, `Duration`, `Discharge` e
`RainfallIntensity`— y validación runtime de dimensionalidad. El alias mejora
la lectura y mypy, pero no se presenta como una prueba estática completa de
dimensiones: Pint debe verificar las dimensiones en runtime. Una quantity de
otra registry se rechaza en la boundary; no se intenta repararla
silenciosamente.

La estrategia se basa en la documentación actual consultada de Pint:
Quantity genérica para anotación, `.to()` para conversión y
`set_application_registry` para compartir la registry. No se fija aquí una
firma adicional de Pint que no sea necesaria para la foundation.

### 2.4 Boundary unit strategy

**[CONFIRMED]** SI es el sistema interno canónico. **[DECIDED]** la conversión
se hace una sola vez en la boundary de entrada:

```text
adapter/input quantity
        ↓  validar registry, finitud y dimensión
engine ingress boundary
        ↓  convertir a SI una vez
immutable canonical input
        ↓
scientific method (sin conversiones oportunistas)
        ↓
canonical SI result
        ↓
output adapter convierte para display/exportación
```

El contrato todavía no define qué sistemas de entrada o salida acepta el
producto. Por eso la foundation no inventa una lista de unidades externas:
cada adapter futuro deberá declarar explícitamente sus unidades de entrada y
salida. El core recibe `Quantity`, nunca un `float` dimensional ni un string
de unidad libre.

El acceso a `.magnitude` queda limitado a serialización o egress después de
haber comprobado la unidad. En el cálculo intermedio se conserva la quantity.

### 2.5 Modelos inmutables

**[DECIDED]** Los modelos de estado científico serán Pydantic v2 con
`ConfigDict(frozen=True)` y campos anidados inmutables por diseño (tuplas y
modelos congelados, no diccionarios mutables expuestos). La fuente runtime de
los schemas será Pydantic; `model_json_schema()` producirá JSON Schema
versionado.

Esto se adopta para validación explícita, serialización determinista futura y
para impedir que un resultado terminado sea mutado por una capa posterior.
El congelamiento no se considera suficiente si se dejan estructuras mutables
anidadas.

### 2.6 Tooling de arquitectura

**[DECIDED]** Se usará `import-linter` con contratos en `pyproject.toml`:

1. un contrato `layers` para que `adapters` esté arriba y las capas de dominio
   estén debajo;
2. contratos `forbidden` para prohibir que cualquier namespace científico
   importe `flood_engine.adapters`;
3. contratos `forbidden` específicos entre `hydrology` y `hydraulics` para
   impedir acoplamiento accidental entre familias científicas;
4. un test de CI que ejecute el linter después de instalar el paquete.

La sintaxis adoptada se limita a opciones verificadas en la documentación
consultada: `[tool.importlinter]`, `root_package`, contratos `layers` y
`forbidden`, `source_modules` y `forbidden_modules`. No se usará una opción no
verificada como supuesto de enforcement.

**Tradeoff:** el linter agrega una dependencia de desarrollo y requiere
mantener la lista de namespaces; el beneficio es que una revisión humana no
es la única defensa contra una importación de CLI o filesystem dentro del
core.

## 3. Estructura concreta de paquetes

La estructura target es la siguiente. Los paquetes científicos se reservan
como fronteras de dominio; sus métodos permanecen vacíos o bloqueados hasta
contar con fuente y caso de validación.

```text
flood-engine/
├── .mampro/
│   ├── 00-project.md
│   └── 01-architecture-design.md
├── pyproject.toml
├── uv.lock
├── src/
│   └── flood_engine/
│       ├── __init__.py
│       ├── units/
│       │   ├── registry.py          # única Pint registry
│       │   ├── quantities.py        # aliases y boundary dimensional
│       │   └── canonical.py         # representación SI, sin I/O
│       ├── diagnostics/
│       │   ├── model.py             # Diagnostic, Severity, códigos
│       │   └── collection.py        # agregado y fatal gate
│       ├── provenance/
│       │   ├── model.py             # referencias, enlaces y snapshots
│       │   └── graph.py              # DAG de trazabilidad en memoria
│       ├── domain/
│       │   ├── lifecycle.py         # input, invocation, result
│       │   ├── origins.py            # observed/imported/derived/...
│       │   ├── missingness.py        # missing/unknown/etc.
│       │   └── decisions.py          # EngineeringDecision
│       ├── methods/
│       │   ├── metadata.py          # metadata in-memory del registry
│       │   ├── registry.py          # registry sin filesystem
│       │   └── contracts.py         # ports/protocols científicos
│       ├── hydrology/
│       │   ├── frequency/
│       │   ├── idf/
│       │   ├── design_storm/
│       │   ├── losses/
│       │   ├── runoff/
│       │   ├── hydrographs/
│       │   ├── routing/
│       │   └── concentration_time/
│       ├── hydraulics/
│       │   ├── open_channel/
│       │   └── structures/
│       ├── calibration/
│       ├── uncertainty/
│       ├── schemas/
│       │   ├── models.py             # modelos canónicos Pydantic
│       │   └── export.py             # exportación de schema, sin archivos
│       └── adapters/
│           ├── cli/
│           ├── registry/
│           └── benchmarks/
├── method_registry/
│   └── v1/                           # datos declarativos, no código core
├── schemas/
│   └── v1/                           # artefactos JSON Schema generados
├── benchmarks/
│   └── manifests/                    # casos y expected, sin runner core
├── tests/
│   ├── architecture/
│   ├── boundary/
│   ├── domain/
│   └── fixtures/
└── docs/
```

### 3.1 Ownership de cada namespace

| Namespace | Owner | Puede hacer | No puede hacer |
|---|---|---|---|
| `units` | engine | registry única, aliases, normalización y validación dimensional | leer config, elegir unidades por heurística |
| `diagnostics` | engine | modelo estable, severidad, remediation y agregación | loggear, traducir para UI, ocultar fatales |
| `provenance` | engine | DAG y referencias recibidas en memoria | resolver paths, consultar fuentes, inventar citation |
| `domain` | engine | lifecycle científico, origin, missingness, decisiones | persistir, ejecutar jobs externos |
| `methods` | engine | contratos y metadata in-memory | cargar YAML/JSON del filesystem |
| `hydrology` / `hydraulics` | engine | futuras formulaciones con fuentes | importar adapters o mezclar familias sin ADR |
| `schemas` | engine | modelos científicos canónicos y JSON Schema generado | definir envelopes de transporte o migraciones de proyecto |
| `adapters.registry` | engine distribution | leer/parsear registry externo y construir metadata | ser importado por el core |
| `adapters.cli` | engine distribution | argumentos, salida humana/JSON y composición | contener ciencia autoritativa |
| `adapters.benchmarks` | engine distribution | cargar manifests, ejecutar y reportar casos | ser dependencia de una fórmula |
| `mamut-flood` API | proyecto hermano | HTTP/IPC, jobs, auth, envelopes y mapping | redefinir schemas científicos |
| `mamut-flood` project | proyecto hermano | persistencia, migrations, assets y stale graph | convertirse en dependencia del engine |
| TypeScript | proyecto hermano | UI, estado, transporte y tipos generados | implementar matemáticas autoritativas |

No se crea `utils`, `helpers`, `services` ni un `core` genérico. Cada pieza
debe vivir en el namespace del concepto que expresa.

## 4. Grafo de dependencias

### 4.1 Grafo permitido

```text
adapters.cli ───────────────┐
adapters.registry ──────────┼──→ schemas → domain → provenance → diagnostics → units
adapters.benchmarks ────────┘          ↘ methods → domain/provenance/diagnostics/units

hydrology ────────────────────────────→ methods/domain/provenance/diagnostics/units
hydraulics ───────────────────────────→ methods/domain/provenance/diagnostics/units
calibration ─────────────────────────→ methods/domain/provenance/diagnostics/units
uncertainty ──────────────────────────→ methods/domain/provenance/diagnostics/units
```

Reglas adicionales:

- `hydrology` y `hydraulics` son hermanos: no se importan mutuamente;
- `calibration` y `uncertainty` consumen contratos del dominio, no loaders ni
  storage;
- `methods.registry` acepta objetos ya construidos; el loader es adapter;
- `schemas` puede describir tipos del dominio, pero el dominio no importa el
  exportador de schemas si este introduce efectos de I/O;
- los tests pueden importar cualquier módulo para comprobarlo, pero ningún
  módulo productivo importa `tests`.

### 4.2 Prohibiciones

Está prohibido que cualquier módulo bajo `units`, `diagnostics`,
`provenance`, `domain`, `methods`, `hydrology`, `hydraulics`, `calibration`,
`uncertainty` o `schemas` importe:

- `flood_engine.adapters.*`;
- `pathlib`, `os`, `socket`, `urllib`, `httpx`, clientes cloud o bases de
  datos para realizar I/O;
- FastAPI, Tauri, Vue, GIS o wrappers de solvers;
- `mamut-flood`, `flood_sidecar` o cualquier package del proyecto consumidor.

La presencia de una dependencia de desarrollo no autoriza su import en
producción. `pytest`, `import-linter`, Ruff y mypy no son dependencias del
runtime científico.

## 5. Lifecycle: modelos que no se deben fusionar

La foundation separa el lifecycle en modelos inmutables distintos. No se
creará un objeto que contenga simultáneamente paths, inputs, estado de job,
resultados y logs.

### 5.1 Lifecycle científico en memoria

```text
InputDefinition
    ↓ resolve/validate
ResolvedInputSnapshot
    ↓ pure method call
MethodInvocation
    ↓
MethodResult / CalculationResult
```

- **`InputDefinition`**: intención y datos antes de resolver herencia o
  defaults. Los faltantes permanecen explícitos.
- **`ResolvedInputSnapshot`**: entrada canónica, SI, completa según el método,
  inmutable y lista para cálculo.
- **`MethodInvocation`**: método/version, snapshot de inputs, references,
  software identity aportada por el caller y diagnostics de validación.
- **`MethodResult[T]`**: valor dimensional o dato canónico, applicability,
  diagnostics, provenance y metadatos de incertidumbre. Un fatal no produce un
  valor presentado como válido.

### 5.2 Lifecycle externo

`queued → preparing → running → parsing → validating → completed/failed/cancelled`
pertenece al sidecar/application de `mamut-flood`, no al engine. El engine no
conoce jobs, progreso, cancelación, stdout, stderr, workspace ni procesos.

Un futuro `SimulationRun` de solver y un `LocalJob` pueden referenciar un
`MethodResult`, pero no son sus superclases ni se implementan en esta
foundation.

### 5.3 Persistence lifecycle del proyecto

`SourceAsset`, `DerivedDataset`, `Scenario`, `SimulationRun`, reportes, stale
graph y migrations pertenecen al project repository. El engine recibe
snapshots y referencias/provenance ya seleccionados; no abre el proyecto ni
decide cómo persistirlo.

## 6. Diagnostics y provenance como dominio

### 6.1 Diagnostics

**[DECIDED]** `Diagnostic` es un valor de dominio, no una línea de log ni una
excepción textual. Debe contener, como mínimo:

- código estable versionado por dominio (`FE-...`);
- severidad `fatal`, `error`, `warning` o `info`;
- mensaje técnico estable;
- remediation accionable;
- referencia opcional a entidad/campo;
- source o clause cuando el diagnóstico dependa de una fuente científica.

`DiagnosticCollection` conserva orden determinista y expone un fatal gate.
Las excepciones quedan para errores de programación/infraestructura de un
adapter; un input insuficiente, una unidad incompatible o un rango no
soportado se expresa en diagnostics estructurados.

No se crean códigos científicos hasta que exista el método que los necesita.
Los códigos de foundation solo describirán errores de registry, units,
schema/provenance y boundary, con catálogo y tests.

### 6.2 Provenance

**[DECIDED]** provenance forma parte de cada resultado importante y se modela
como DAG en memoria:

```text
result
  ← method invocation
  ← resolved input snapshot
  ← engineering parameter / decision
  ← derived dataset / observation / source reference
```

El core no descubre provenance. La recibe explícitamente de la boundary y
rechaza un resultado que requiera una referencia obligatoria ausente. `origin`
(`observed`, `imported`, `derived`, `inferred`, `assumed`, `calibrated`,
`user_adopted`) es un campo explícito y nunca se deduce del valor numérico.

`EngineeringDecision` permanece separado de `EngineeringParameter`: una
decisión humana puede adoptar un parámetro, pero un cálculo no puede simular
esa adopción automáticamente.

## 7. Canonicalización y hashes: mínimo adoptado

### 7.1 Lo que sí se fija ahora

**[DECIDED]** La foundation fija solamente estas invariantes:

- snapshots de entrada y resultados terminados son inmutables;
- el snapshot conserva quantities en representación SI y provenance explícita;
- cualquier identidad futura se calculará sobre representación semántica, no
  sobre `repr()` de objetos, orden incidental o memoria;
- los timestamps operativos no forman parte de la identidad semántica de un
  snapshot;
- un hash de invocación, si lo necesita el caller, será metadata de
  `MethodInvocation`, no una razón para que el core toque filesystem o red.

### 7.2 Lo que se difiere expresamente

**[DEFERRED]** No se activa todavía un algoritmo de hash ni un serializer de
persistencia. Quedan por decidir y probar antes de M1-T02/M1-T05:

- serialización exacta de floats y `Decimal`;
- normalización de timestamps y timezone en snapshots persistibles;
- representación de arrays grandes;
- algoritmo de digest y formato de `hash`;
- exclusiones completas para campos no semánticos;
- normalización de paths y hashes de assets, que pertenecen al proyecto;
- compatibilidad entre versiones de schema.

No se acepta un hash de raw JSON como sustituto. Hasta cerrar ese spike,
`input_snapshot` y provenance son la garantía de foundation; no se promete
reproducibilidad por digest.

## 8. Ownership de schemas y frontera TS/Python

### 8.1 Tres owners, sin duplicación

1. **Engine:** es owner de los contratos científicos canónicos: quantities
   serializables, diagnostics, provenance, method metadata, inputs y results
   que el engine realmente soporta. Pydantic es la fuente de verdad y genera
   `schemas/v1`.
2. **API/sidecar (`mamut-flood`):** es owner de contratos de transporte:
   request envelope, response envelope, versión de protocolo, auth/session,
   job lifecycle y errores de API. Puede incluir el `Diagnostic` canónico del
   engine, pero no lo redefine.
3. **Proyecto (`mamut-flood`):** es owner de persistencia y migrations:
   manifest, Project, SourceAsset, storage references, stale graph y bundle.
   Referencia tipos del engine por mapping/version, pero no hace que el engine
   dependa del proyecto.

El API y el proyecto pueden envolver o referenciar datos del engine; no pueden
mantener copias manuales de sus modelos. Los schemas JSON canónicos del engine
se publican como artefacto versionado del paquete y el consumidor genera sus
tipos TypeScript desde ellos. El API mantiene su schema de transporte aparte.

### 8.2 Orquestación Python/TypeScript

**[DECIDED]** Python es owner de la orquestación científica y de adapters de
datos/solvers cuando se implementen. TypeScript es owner de presentación,
estado de UI, formularios, navegación y cliente del contrato API.

Flujo único:

```text
Vue/TS: intención + parámetros visibles
    → API envelope del sidecar
Python application: resolver + orchestration
    → FloodEngine: pure in-memory call
Python application: diagnostics/result envelope
    → TS: render + state update
```

TypeScript no replica pipelines `IDF → storm → losses → runoff`, no calcula
cantidades autoritativas y no adopta defaults científicos. Python no renderiza
UI ni inventa un segundo contrato de presentación. En M0-T01 solo se fija la
frontera; el sidecar real y el handshake son M0-T03/M0-T04.

## 9. Registry y benchmarks

### 9.1 Registry

El registry **en memoria** vive en `methods`. Un registro contiene metadata,
version, referencias, inputs, aplicabilidad, limitaciones, estado de
validación y una referencia al callable únicamente cuando ese callable exista
y tenga fuente.

El loader de YAML/JSON vive en `adapters.registry` porque leer y parsear una
fuente externa es I/O/adaptación. Su salida es un objeto del registry en
memoria más diagnostics. Debe rechazar IDs duplicados, referencias faltantes,
rangos mal formados y métodos sin source; no debe inventar defaults.

`method_registry/v1` es un dataset declarativo de distribución, no un módulo
importable por el core. El catálogo puede permanecer vacío en la foundation.

### 9.2 Benchmarks

El benchmark manifest y sus expected values viven fuera del runtime core.
`adapters.benchmarks` carga manifests y ejecuta casos. En foundation solo se
permiten casos sintéticos de boundary/contrato, no resultados científicos.

No hay tolerancia global. Cada futuro caso debe identificar fuente, valor
esperado, tolerancia y razón. El contrato aún no tiene referencias ni
tolerancias adoptadas, por lo que ningún método puede marcarse `validated`.

## 10. Enforcement automatizado

La implementación de M0-T01 deberá añadir, sin fórmulas:

1. `pyproject.toml` con Python 3.12, dependencias mínimas Pint/Pydantic y
   grupos de desarrollo para Ruff, mypy, pytest e import-linter;
2. `uv.lock` generado por uv y verificado con `uv sync --locked`;
3. configuración Ruff de lint/formato;
4. mypy estricto al menos para `src/flood_engine/`;
5. contracts de import-linter en el mismo `pyproject.toml`;
6. tests que importen y construyan objetos de boundary en memoria;
7. schema drift check: regenerar `schemas/v1` y fallar si hay diff;
8. build de wheel/sdist como prueba de frontera de distribución.

Comandos de acceptance previstos, una vez creado el proyecto:

```text
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy --strict src/flood_engine
uv run lint-imports
uv run pytest
uv build
```

Los comandos son una política de ejecución; las versiones concretas y las
opciones adicionales deben quedar en `pyproject.toml`, no en documentación
duplicada. La consulta de Context7 confirmó el flujo `uv sync --locked`,
`uv run`, grupos de desarrollo y `uv.lock` como lockfile del proyecto.

## 11. Criterios de aceptación de la foundation

M0-T01 podrá considerarse satisfecho solo si:

- la instalación editable/build funciona con Python 3.12 y `uv.lock`;
- la importación del dominio no ejecuta I/O ni requiere variables de entorno,
  FastAPI, GIS o solver;
- existe exactamente una Pint registry de aplicación en el paquete;
- las APIs dimensionales no declaran `float` desnudo como cantidad pública;
- una quantity extranjera, unidad incompatible, NaN o Inf produce fallo
  explícito/diagnostic, nunca conversión silenciosa;
- una prueba construye una entrada y un resultado en memoria sin filesystem ni
  red;
- los modelos de input, invocation, result, diagnostic y provenance no se
  mutan después de validarse;
- `import-linter` falla ante una importación core → adapter y pasa ante una
  dependencia adapter → core válida;
- registry loader y benchmark runner no pueden ser importados por los módulos
  científicos;
- se generan schemas canónicos y el drift check detecta cambios no regenerados;
- Ruff, mypy strict, pytest y build pasan;
- no existe fórmula, coeficiente, code provision o expected value científico
  nuevo en este ticket.

Estos son gates estructurales. No sustituyen los gates científicos, de
worked examples ni el Playwright de milestones posteriores.

## 12. Riesgos y trabajo diferido

| Riesgo / gap | Estado | Tratamiento |
|---|---|---|
| Design code y edition | **BLOCKED** | No implementar provisiones ni factores hasta adoptar código/año. |
| Fuentes y rangos de métodos | **BLOCKED** | Cada método requiere source, unidades, aplicabilidad y validation case. |
| Unidades externas de entrada/salida | **DEFERRED** | Cada adapter las declara; el contrato global debe decidirlas después. |
| Dependencias NumPy/SciPy/etc. | **DEFERRED** | Añadir solo con ticket, necesidad y lockfile. |
| Escala de datasets | **UNKNOWN** | No decidir dense/sparse/vectorización en M0. |
| Hash/canonical serialization | **DEFERRED** | Spike antes de persistencia/provenance hash estable. |
| Pydantic + Pint schema exacto | **DEFERRED** | Diseñar serializers y round-trip en M1-T01/M1-T05, con APIs actuales verificadas. |
| API envelope/versioning | **DEFERRED** | Pertenece a M0-T03, no a `flood-engine` core. |
| Packaging Windows | **DEFERRED** | M0-T05 del repositorio consumidor. |
| Playwright/Engine Lab | **DEFERRED** | Gate de integración del milestone, no dependencia del core. |

### Familias de código mezcladas

No se mezclan familias de diseño: no hay ningún código, factor de carga,
factor de resistencia o provisión adoptada en este diseño. Si una futura
formulación combina referencias, deberá declarar explícitamente su código y
edición; una combinación silenciosa queda prohibida.

### Provisiones faltantes

No se recuperó ni se adopta ninguna provisión científica para esta foundation.
El contrato declara diseño code, referencias, expected values y tolerancias
como **UNKNOWN**. No se rellenan esos gaps con memoria ni con números
plausibles.

## 13. Decisiones que actualizan el contrato

Se actualizan ahora únicamente hechos que ya están suficientemente decididos:

1. package manager/lockfile: `uv` + `uv.lock`;
2. quality gates: Ruff, `mypy --strict` y pytest;
3. adapters de foundation: CLI, registry loaders y benchmarks, fuera del
   core científico;
4. enforcement de imports: `import-linter` en `pyproject.toml`;
5. ownership de cantidades: una Pint application registry y APIs dimensionales
   con `pint.Quantity[float]` más validación runtime;
6. ownership de schemas: engine científico, API transporte y proyecto
   persistencia, con mapping explícito y sin duplicación manual.

Se mantienen sin cambio los blockers del contrato: design code/edition,
unidades externas, referencias científicas, escala, expected values,
tolerancias, dependencias numéricas adicionales y MCP servers.

## 14. Evidencia consultada para APIs externas

Antes de fijar esta fundación se consultó Context7 para las cuatro APIs que
podían producir una firma falsa:

- **Pint** — `/websites/pint_readthedocs_io_en_stable`: Quantity genérica,
  application registry y conversión `.to()`;
- **Pydantic** — `/pydantic/pydantic`: `ConfigDict(frozen=True)` y
  `model_json_schema()`;
- **Import Linter** — `/seddonym/import-linter`: configuración TOML de
  `root_package`, contratos `layers` y `forbidden`;
- **uv** — `/astral-sh/uv`: `uv.lock`, `uv sync --locked`, `uv run` y grupos
  de dependencias de desarrollo.

No se comprometió aquí una firma de FastAPI, CLI, serializer Pint/Pydantic o
API de un solver. Esas firmas se consultarán en el ticket que las implemente.
