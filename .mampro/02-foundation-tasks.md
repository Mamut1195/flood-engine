# Tareas de foundation M0-T01 — `flood-engine`

**Estado:** desglose ejecutable del diseño aprobado; no es implementación  
**Alcance exclusivo:** `mamut-flood-docs/TICKETS.md` M0-T01  
**Fuentes rectoras:** `.mampro/00-project.md` y
`.mampro/01-architecture-design.md`

## 1. Reglas de ejecución

1. Este plan implementa únicamente estructura, contratos técnicos y gates. No
   autoriza fórmulas, ecuaciones, coeficientes, métodos hidrológicos o
   hidráulicos, provisiones de diseño ni resultados científicos esperados.
2. El design code y su edición continúan **UNKNOWN**. Por tanto, para todas las
   tareas de este documento:
   - **provisión científica implementada:** ninguna;
   - **código/edición:** no adoptado, bloqueado por el contrato;
   - **worked example científico:** ninguno admisible en M0-T01.
3. Las tareas `I-*` implementan producción/configuración, pero **no escriben
   tests**. Las tareas `V-*` escriben o ejecutan pruebas arquitectónicas y de
   contrato, pero **no implementan producción** ni crean fixtures con expected
   científicos.
4. Todo `apply` que fije una firma, configuración o comportamiento de una API
   externa debe consultar Context7 inmediatamente antes de editar. Esto es
   obligatorio, como mínimo, para `uv`, Pint, Pydantic v2, import-linter,
   Ruff, mypy, pytest y el backend de build elegido. Debe registrarse el library
   ID, la consulta y la decisión aplicada en la evidencia del task/PR. No se
   copiarán firmas desde memoria ni se supondrán opciones no documentadas.
5. Una tarea de validación que detecte discrepancia abre un defecto o devuelve
   la tarea de implementación correspondiente. No ajusta el contrato, la
   prueba o el expected para hacerla pasar.
6. Los únicos expected permitidos son estructurales: tipos, códigos foundation,
   orden, inmutabilidad, JSON Schema, imports permitidos/prohibidos, ausencia de
   efectos I/O y códigos de salida de tooling. No se admiten valores científicos
   ni tolerancias científicas.
7. El core debe poder importarse y ejercitarse íntegramente con objetos en
   memoria. Solo adapters, tooling y tests pueden tocar filesystem, entorno,
   subprocess o red.

## 2. Orden y dependencias

```text
I-01 → V-01 → I-02 → V-02 ─┬→ I-03 ─┐
                             └→ I-04 ─┴→ V-03
                                  └────→ V-04
V-03 + V-04 → I-05 → V-05
V-03 + V-04 + V-05 → I-06 → V-06
V-03 + V-04 + V-05 + V-06 → I-07 → V-07 → I-08 → V-08
```

Las tareas que establecen packaging y dirección de dependencias van primero:
un error allí invalidaría todos los módulos posteriores.

---

## I-01 — Bootstrap reproducible de packaging y quality gates

**Tipo:** implementación/configuración, sin tests.  
**Objetivo:** crear el paquete Python 3.12 instalable con `uv`, lockfile y una
única configuración ejecutable para build, Ruff, mypy, pytest, coverage e
import-linter.

**Base arquitectónica:** diseño §§2.2, 2.6, 10; contrato Stack.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; no aplica a tooling.

**Archivos probables:**

- `pyproject.toml`
- `uv.lock`
- `.python-version`
- `.editorconfig`
- `.pre-commit-config.yaml`
- `README.md`
- `docs/architecture/dependency-boundaries.md`
- `.github/workflows/ci.yml`

**Invariantes:**

- `requires-python` y todos los targets declaran Python 3.12 de forma coherente.
- Runtime mínimo: Pint y Pydantic v2; no se incorporan NumPy, SciPy, xarray,
  FastAPI, GIS, clientes de red ni wrappers de solver.
- Dependencias de desarrollo no se convierten en runtime.
- `mypy --strict` cubre `src/flood_engine`; Ruff es el único formatter/linter.
- import-linter reside en `pyproject.toml` con `flood_engine` como root package.
- El build incluye paquetes bajo `src/` y artefactos versionados de schema que
  se definan posteriormente, sin depender del checkout para importar el wheel.

**Dependencias:** ninguna.

**Context7 obligatorio en apply:** `uv`, backend de build, Ruff, mypy, pytest,
coverage e import-linter; verificar sintaxis vigente y compatibilidad con
Python 3.12 antes de fijar configuración.

**Verificación/comandos de implementación:**

```text
uv lock --check
uv sync --locked
uv run python -c "import sys; assert sys.version_info[:2] == (3, 12)"
```

**Evidencia del boundary:** diff de dependencias runtime/dev; lockfile
resuelto; configuración de import-linter presente; README y diagrama declaran
`adapters → domain`, nunca la inversa. La prueba independiente queda en V-01.

## V-01 — Verificar entorno bloqueado y artefactos instalables

**Tipo:** validación no científica; no modifica producción.  
**Objetivo:** demostrar desde un entorno limpio que el proyecto sincroniza,
construye wheel/sdist y que el wheel instalado no arrastra dependencias fuera
del alcance M0-T01.

**Base arquitectónica:** diseño §§10, 11; ticket M0-T01 Acceptance.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; se usa un smoke de distribución sin
datos dimensionales.

**Archivos probables:**

- `tests/contract/test_distribution_contract.py`
- `tests/contract/test_dependency_contract.py`
- evidencia CI de wheel/sdist

**Invariantes verificadas:** lock reproducible, metadata Python 3.12, wheel y
sdist construibles, import desde artefacto instalado, ausencia de UI/network/
GIS/solvers en runtime.

**Dependencias:** I-01.

**Context7 obligatorio en apply:** pytest y APIs de inspección de metadata o
build que se decida usar.

**Verificación/comandos:**

```text
uv sync --locked
uv build
uv run pytest tests/contract/test_distribution_contract.py tests/contract/test_dependency_contract.py
```

**Evidencia del boundary:** listado de contenido de wheel/sdist, metadata de
dependencias y smoke import ejecutado desde una instalación aislada, no desde
`src/` accidentalmente.

---

## I-02 — Crear el skeleton de namespaces y contratos de imports

**Tipo:** implementación estructural, sin tests.  
**Objetivo:** materializar el layout aprobado con módulos importables pero sin
métodos científicos, y fijar mecánicamente la dirección de dependencias.

**Base arquitectónica:** diseño §§3, 3.1, 4.1, 4.2.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; los namespaces científicos permanecen
vacíos y no se marcan como validados.

**Archivos probables:**

- `src/flood_engine/__init__.py`
- `src/flood_engine/{units,diagnostics,provenance,domain,methods,schemas}/__init__.py`
- `src/flood_engine/hydrology/{frequency,idf,design_storm,losses,runoff,hydrographs,routing,concentration_time}/__init__.py`
- `src/flood_engine/hydraulics/{open_channel,structures}/__init__.py`
- `src/flood_engine/{calibration,uncertainty}/__init__.py`
- `src/flood_engine/adapters/{cli,registry,benchmarks}/__init__.py`
- `method_registry/v1/.gitkeep`
- `schemas/v1/.gitkeep`
- `benchmarks/manifests/.gitkeep`
- contratos import-linter de `pyproject.toml`

**Invariantes:**

- No existen `utils`, `helpers`, `services` ni un `core` genérico.
- `hydrology` y `hydraulics` no se importan entre sí.
- Todos los namespaces científicos tienen prohibido importar `adapters`.
- Los `__init__.py` no registran plugins, leen entorno, cargan archivos ni
  realizan trabajo al importar.
- Los directorios reservados no contienen fórmulas, catálogos ficticios,
  parámetros ni métodos placeholder que aparenten soporte científico.

**Dependencias:** V-01.

**Context7 obligatorio en apply:** import-linter, porque se fijarán contratos
`layers` y `forbidden` con opciones externas.

**Verificación/comandos de implementación:**

```text
uv run python -c "import flood_engine"
uv run lint-imports
```

**Evidencia del boundary:** árbol de paquetes, contratos configurados y
salida de `lint-imports`; V-02 debe demostrar también el caso negativo.

## V-02 — Probar topología, imports puros y prohibiciones arquitectónicas

**Tipo:** validación arquitectónica, no científica.  
**Objetivo:** probar que el skeleton coincide con el diseño, que importarlo no
genera I/O y que import-linter detecta una violación deliberada aislada.

**Base arquitectónica:** diseño §§1.1, 2.1, 2.6, 4.2, 11.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; escenario de prueba = paquete temporal
con import core → adapter intencional.

**Archivos probables:**

- `tests/architecture/test_package_topology.py`
- `tests/architecture/test_import_side_effects.py`
- `tests/architecture/test_import_linter_enforcement.py`

**Invariantes verificadas:** imports sin filesystem/red/subprocess/env;
adapter → core permitido; core → adapter rechazado; hydrology ↔ hydraulics
rechazado; producción no importa `tests`.

**Dependencias:** I-02.

**Context7 obligatorio en apply:** pytest e import-linter para construir el
harness negativo con APIs/comandos vigentes.

**Verificación/comandos:**

```text
uv run lint-imports
uv run pytest tests/architecture
```

**Evidencia del boundary:** prueba positiva sobre el árbol real y prueba
negativa en copia/fixture temporal donde `lint-imports` retorna fallo ante una
importación prohibida. El fixture temporal puede usar filesystem; el paquete
productivo no.

---

## I-03 — Implementar registry única y boundary dimensional SI

**Tipo:** implementación de contrato dimensional, sin tests.  
**Objetivo:** crear el único owner de Pint y una boundary en memoria que
valide registry, dimensionalidad y finitud, y normalice una vez a SI.

**Base arquitectónica:** diseño §§2.3, 2.4, 3.1 `units`, 11; contrato Units.  
**Provisión / código / edición:** ninguna; no se codifica fórmula ni valor de
norma y el code edition sigue **UNKNOWN**.  
**Worked example científico:** ninguno; solo cantidades sintéticas de contrato
sin expected científico.

**Archivos probables:**

- `src/flood_engine/units/registry.py`
- `src/flood_engine/units/quantities.py`
- `src/flood_engine/units/canonical.py`
- exports mínimos de `src/flood_engine/units/__init__.py`

**Invariantes:**

- Exactamente una application `UnitRegistry` por proceso y ningún constructor
  alternativo en namespaces científicos.
- Firmas dimensionales públicas usan `pint.Quantity[float]`/aliases semánticos,
  nunca `float` desnudo.
- La boundary rechaza quantity de otra registry, dimensión incompatible,
  `NaN` e infinito; no repara ni adivina unidades.
- La conversión a SI ocurre una vez al ingreso. No hay `.magnitude` en cálculo
  intermedio ni lista inventada de unidades externas aceptadas.
- Los fallos esperables se representan mediante diagnostics foundation según
  el contrato que complete I-04; mientras tanto no se introduce una excepción
  textual pública incompatible. Si esa dependencia impide cerrar la API,
  implementar I-04 antes de finalizar I-03, sin inventar un contrato temporal.

**Dependencias:** V-02; coordinación de tipos con I-04.

**Context7 obligatorio en apply:** Pint (`Quantity` genérica,
`set_application_registry`, comparación/identidad de registries, conversión y
validación de finitud) y mypy para cualquier typing externo usado.

**Verificación/comandos de implementación:**

```text
uv run mypy --strict src/flood_engine
uv run ruff check src/flood_engine/units
```

**Evidencia del boundary:** API pública tipada, búsqueda que demuestra un solo
`UnitRegistry(` y ausencia de conversiones/I/O fuera de `units`; V-03 aporta
los casos ejecutables.

## V-03 — Validar registry, dimensiones, finitud y conversión única

**Tipo:** validación de contrato dimensional, no científica.  
**Objetivo:** demostrar con cantidades sintéticas que la boundary preserva las
unidades en el tipo y falla explícitamente ante inputs inválidos.

**Base arquitectónica:** diseño §§2.3, 2.4, 11.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; casos sintéticos de unidad compatible,
registry extranjera, dimensión incompatible, NaN e Inf.

**Archivos probables:**

- `tests/boundary/test_unit_registry_contract.py`
- `tests/boundary/test_canonical_unit_boundary.py`
- `tests/architecture/test_no_dimensional_bare_float_api.py`

**Invariantes verificadas:** singleton efectivo; tipo dimensional en APIs;
normalización SI idempotente sin doble conversión; diagnóstico explícito y sin
valor válido para input inválido; cero I/O.

**Dependencias:** I-03 e I-04 si el resultado usa diagnostics compartidos.

**Context7 obligatorio en apply:** Pint y pytest antes de comprometer
constructores, assertions o excepciones concretas.

**Verificación/comandos:**

```text
uv run pytest tests/boundary/test_unit_registry_contract.py tests/boundary/test_canonical_unit_boundary.py tests/architecture/test_no_dimensional_bare_float_api.py
uv run mypy --strict src/flood_engine
```

**Evidencia del boundary:** objetos creados enteramente en memoria; spies/
guards prueban que no se abre filesystem/red; resultados canónicos conservan
Quantity y los rechazos llevan código foundation estable.

---

## I-04 — Implementar diagnostics foundation y fatal gate

**Tipo:** implementación de dominio, sin tests.  
**Objetivo:** aportar valores estructurados e inmutables para comunicar fallos
de units, registry, schema, provenance y boundary sin logs ni defaults.

**Base arquitectónica:** diseño §§6.1, 11.  
**Provisión / código / edición:** ninguna; solo códigos `FE-*` de foundation,
sin clauses científicas. Code edition **UNKNOWN**.  
**Worked example científico:** ninguno; colección sintética de diagnostics.

**Archivos probables:**

- `src/flood_engine/diagnostics/model.py`
- `src/flood_engine/diagnostics/collection.py`
- `src/flood_engine/diagnostics/catalog.py`

**Invariantes:** modelos Pydantic v2 congelados y anidados inmutables; severidad
cerrada `fatal/error/warning/info`; código estable, mensaje técnico,
remediation y referencia opcional; orden determinista; fatal gate no oculta un
fatal ni produce un valor presentado como válido; no logging, traducción UI o
excepciones textuales como flujo normal.

**Dependencias:** V-02.

**Context7 obligatorio en apply:** Pydantic v2 para `ConfigDict(frozen=True)`,
validators y comportamiento de modelos anidados; no asumir firmas.

**Verificación/comandos de implementación:**

```text
uv run mypy --strict src/flood_engine/diagnostics
uv run ruff check src/flood_engine/diagnostics
```

**Evidencia del boundary:** catálogo limitado a errores foundation y modelos
sin logger, paths, jobs o estado de UI; V-04 prueba orden, freeze y fatal gate.

## V-04 — Validar diagnostics inmutables y fallo explícito

**Tipo:** validación de contrato, no científica.  
**Objetivo:** verificar exhaustividad de severidades, catálogo foundation,
orden determinista, inmutabilidad y bloqueo de valor ante fatal.

**Base arquitectónica:** diseño §§6.1, 11.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; secuencias sintéticas de diagnostics.

**Archivos probables:**

- `tests/domain/test_diagnostic_model_contract.py`
- `tests/domain/test_diagnostic_collection_contract.py`
- `tests/contract/test_foundation_diagnostic_catalog.py`

**Invariantes verificadas:** no mutación superficial ni anidada; todos los
códigos son únicos y de foundation; orden repetible; fatal detectable; ningún
código reclama una provisión o método no adoptado.

**Dependencias:** I-04.

**Context7 obligatorio en apply:** Pydantic v2 y pytest.

**Verificación/comandos:**

```text
uv run pytest tests/domain/test_diagnostic_model_contract.py tests/domain/test_diagnostic_collection_contract.py tests/contract/test_foundation_diagnostic_catalog.py
```

**Evidencia del boundary:** intentos de mutación fallan; catálogo inspeccionado;
fatal gate probado sin logs, filesystem ni expected numérico científico.

---

## I-05 — Implementar provenance DAG y lifecycle científico mínimo

**Tipo:** implementación de dominio, sin tests.  
**Objetivo:** separar definición, snapshot resuelto, invocación y resultado, y
adjuntar provenance explícita en memoria sin mezclar jobs o persistencia.

**Base arquitectónica:** diseño §§5.1–5.3, 6.2, 7.1.  
**Provisión / código / edición:** ninguna; referencias son datos aportados, no
provisiones adoptadas. Code edition **UNKNOWN**.  
**Worked example científico:** ninguno; grafo sintético sin cálculo.

**Archivos probables:**

- `src/flood_engine/provenance/model.py`
- `src/flood_engine/provenance/graph.py`
- `src/flood_engine/domain/lifecycle.py`
- `src/flood_engine/domain/origins.py`
- `src/flood_engine/domain/missingness.py`
- `src/flood_engine/domain/decisions.py`

**Invariantes:**

- Modelos Pydantic v2 congelados y colecciones anidadas inmutables.
- `InputDefinition`, `ResolvedInputSnapshot`, `MethodInvocation` y
  `MethodResult[T]` son tipos distintos; no hay god object.
- Origins son explícitos; no se infieren desde magnitud, contenido o filename.
- `EngineeringDecision` no se fusiona con un parámetro ni se adopta
  automáticamente.
- Provenance es un DAG en memoria: IDs duplicados, aristas colgantes y ciclos
  generan diagnostics; no se resuelven paths o fuentes.
- Un resultado fatal no expone valor válido. No hay jobs, progreso,
  cancelación, stdout/stderr, timestamps de identidad, hash prometido ni I/O.

**Dependencias:** V-04 e interfaces dimensionales de I-03.

**Context7 obligatorio en apply:** Pydantic v2 y typing genérico vigente antes
de fijar `MethodResult[T]` o validators de DAG.

**Verificación/comandos de implementación:**

```text
uv run mypy --strict src/flood_engine/domain src/flood_engine/provenance
uv run ruff check src/flood_engine/domain src/flood_engine/provenance
```

**Evidencia del boundary:** grafo y lifecycle no importan adapters/pathlib/os;
API exige provenance/origin explícitos; V-05 ejecuta casos válidos e inválidos.

## V-05 — Validar lifecycle, inmutabilidad y provenance en memoria

**Tipo:** validación de contrato, no científica.  
**Objetivo:** demostrar separación de estados, DAG válido, rechazo de ciclos y
referencias faltantes, origins explícitos y resultado sin valor ante fatal.

**Base arquitectónica:** diseño §§5, 6.2, 7.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; cadena sintética
`input → snapshot → invocation → result` sin método científico.

**Archivos probables:**

- `tests/domain/test_lifecycle_contract.py`
- `tests/domain/test_provenance_graph_contract.py`
- `tests/boundary/test_in_memory_invocation.py`

**Invariantes verificadas:** freeze profundo; origins no inferidos; DAG
determinista; ciclo/arista inválida diagnosticados; no path/job/hash; ejecución
completa sin filesystem, red ni variables de entorno.

**Dependencias:** I-05 y V-03.

**Context7 obligatorio en apply:** Pydantic v2 y pytest.

**Verificación/comandos:**

```text
uv run pytest tests/domain/test_lifecycle_contract.py tests/domain/test_provenance_graph_contract.py tests/boundary/test_in_memory_invocation.py
```

**Evidencia del boundary:** prueba in-memory instrumentada para fallar ante
apertura de archivo, socket o subprocess; el resultado contiene diagnostics y
provenance, pero ningún expected científico.

---

## I-06 — Implementar metadata/registry en memoria y export de schemas puro

**Tipo:** implementación de contratos, sin tests.  
**Objetivo:** definir metadata y registry vacío/in-memory, modelos canónicos de
foundation y una API pura que devuelva JSON Schema sin escribir archivos.

**Base arquitectónica:** diseño §§8.1, 9.1, 9.2, 10.7.  
**Provisión / código / edición:** ninguna; un método sin source exacta no puede
registrarse como ejecutable o validado. Code edition **UNKNOWN**.  
**Worked example científico:** ninguno; catálogo vacío y metadata sintética no
ejecutable.

**Archivos probables:**

- `src/flood_engine/methods/contracts.py`
- `src/flood_engine/methods/metadata.py`
- `src/flood_engine/methods/registry.py`
- `src/flood_engine/schemas/models.py`
- `src/flood_engine/schemas/export.py`

**Invariantes:**

- Registry core acepta objetos ya construidos; no abre YAML/JSON ni descubre
  plugins/files.
- IDs duplicados, referencias ausentes y estado `validated` sin evidencia se
  rechazan con diagnostics; no se inventan defaults.
- Callables científicos permanecen ausentes hasta ticket con fuente y worked
  example adoptados.
- Pydantic es la fuente runtime; export retorna estructura/bytes/texto en
  memoria y es determinista.
- El core no importa `pathlib`, `os` ni writer. No se inventa serializer Pint ↔
  JSON ni round-trip dimensional cuya estrategia está **DEFERRED** por §12.
- Los roots de schema M0 se limitan a contratos foundation realmente
  soportados y declaran explícitamente cualquier tipo dimensional diferido.

**Dependencias:** V-03, V-04 y V-05.

**Context7 obligatorio en apply:** Pydantic v2 (`model_json_schema()` y
serialización determinista disponible), Pint si un schema referencia Quantity,
y typing Protocol si se fija una firma externa.

**Verificación/comandos de implementación:**

```text
uv run mypy --strict src/flood_engine/methods src/flood_engine/schemas
uv run ruff check src/flood_engine/methods src/flood_engine/schemas
```

**Evidencia del boundary:** export invocable con objetos en memoria y sin path;
registry sin loaders; inventario explícito de schemas M0 y diferidos. V-06
comprueba determinismo y ausencia de filesystem.

## V-06 — Validar registry core y schema generation sin filesystem

**Tipo:** validación de contrato, no científica.  
**Objetivo:** probar reglas mínimas del registry y que el exportador puro genera
schemas foundation deterministas sin acceder a disco.

**Base arquitectónica:** diseño §§8.1, 9.1, 10.7, 11.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; metadata sintética no ejecutable y
schemas de foundation.

**Archivos probables:**

- `tests/domain/test_method_registry_contract.py`
- `tests/contract/test_schema_export_contract.py`
- `tests/architecture/test_schema_core_has_no_filesystem.py`

**Invariantes verificadas:** duplicados/referencias/validated inválido fallan;
catálogo vacío válido; mismas entradas producen mismo schema; freeze; cero
filesystem dentro de `flood_engine.schemas` y `flood_engine.methods`.

**Dependencias:** I-06.

**Context7 obligatorio en apply:** Pydantic v2 y pytest.

**Verificación/comandos:**

```text
uv run pytest tests/domain/test_method_registry_contract.py tests/contract/test_schema_export_contract.py tests/architecture/test_schema_core_has_no_filesystem.py
```

**Evidencia del boundary:** monkeypatch/guard de filesystem permanece intacto
durante export; dos exports son equivalentes; ninguna fixture contiene expected
de hidrología/hidráulica.

---

## I-07 — Implementar shells de adapters y materialización de schemas

**Tipo:** implementación de adapters, sin tests.  
**Objetivo:** crear shells reemplazables para CLI, registry y benchmarks, y
ubicar la única escritura de artefactos JSON Schema fuera del core.

**Base arquitectónica:** diseño §§3.1, 4, 8, 9, 10.7.  
**Provisión / código / edición:** ninguna; adapters no contienen ciencia y el
code edition sigue **UNKNOWN**.  
**Worked example científico:** ninguno; benchmark catalog permanece vacío.

**Archivos probables:**

- `src/flood_engine/adapters/cli/main.py`
- `src/flood_engine/adapters/cli/schemas.py`
- `src/flood_engine/adapters/registry/loader.py`
- `src/flood_engine/adapters/benchmarks/loader.py`
- `src/flood_engine/adapters/benchmarks/runner.py`
- entry point en `pyproject.toml`
- artefactos generados bajo `schemas/v1/`

**Invariantes:**

- Adapters importan contratos core; el core nunca importa adapters.
- CLI solo compone y presenta; no aloja ciencia, defaults o contratos de API.
- El writer de schema recibe el schema puro de I-06 y recién allí usa
  filesystem; salida ordenada/repetible.
- Registry loader transforma datos externos en metadata y diagnostics, sin
  callable científico ficticio ni defaults.
- Benchmark shell acepta manifests sintéticos de contrato, pero no incorpora
  expected científicos ni se vuelve dependencia de fórmulas.
- No hay red, FastAPI, GIS, solver executable ni proyecto MAMUT.

**Dependencias:** V-03, V-04, V-05 y V-06.

**Context7 obligatorio en apply:** Pydantic/Pint si el adapter serializa sus
tipos, y cualquier parser/CLI externo elegido. Si se usa solo stdlib, documentar
que no se fijó una API externa adicional. Consultar también la especificación
vigente de entry points del backend de packaging antes de editarla.

**Verificación/comandos de implementación:**

```text
uv run python -m flood_engine.adapters.cli.main --help
uv run python -m flood_engine.adapters.cli.main schemas --output schemas/v1
uv run lint-imports
```

**Evidencia del boundary:** diff muestra filesystem exclusivamente en adapter;
artefactos `schemas/v1` reproducibles; registry/benchmark shells no importados
por namespaces científicos. V-07 prueba drift y direcciones.

## V-07 — Validar adapter shells, schema drift y aislamiento del core

**Tipo:** validación arquitectónica/de contrato, no científica.  
**Objetivo:** demostrar que los adapters pueden usar el core, no al revés, y
que regenerar schemas detecta artefactos desactualizados sin introducir I/O en
el exportador puro.

**Base arquitectónica:** diseño §§2.1, 2.6, 8.1, 9, 10.7, 11.  
**Provisión / código / edición:** ninguna; code edition **UNKNOWN**.  
**Worked example científico:** ninguno; manifests sintéticos solo prueban
parsing/diagnostics estructurados.

**Archivos probables:**

- `tests/contract/test_schema_drift.py`
- `tests/contract/test_registry_adapter_shell.py`
- `tests/contract/test_benchmark_adapter_shell.py`
- `tests/architecture/test_adapter_dependency_direction.py`
- fixtures estructurales bajo `tests/fixtures/contract/`

**Invariantes verificadas:** generación limpia no produce diff; mutación
temporal de artefacto produce fallo; adapter → core pasa; core → adapter falla;
loader inválido produce diagnostics; no expected científico.

**Dependencias:** I-07.

**Context7 obligatorio en apply:** pytest, import-linter y parser externo si se
adoptó alguno.

**Verificación/comandos:**

```text
uv run pytest tests/contract/test_schema_drift.py tests/contract/test_registry_adapter_shell.py tests/contract/test_benchmark_adapter_shell.py tests/architecture/test_adapter_dependency_direction.py
uv run lint-imports
```

**Evidencia del boundary:** drift check compara generación temporal con
`schemas/v1`; prueba negativa aislada confirma enforcement; fixtures contienen
solo IDs/errores/schema, sin parámetros o resultados científicos.

---

## I-08 — Integrar CI, documentación de boundary y comandos de aceptación

**Tipo:** implementación de integración, sin tests nuevos.  
**Objetivo:** conectar todos los gates en CI y documentar el límite realmente
implementado, sus no-objetivos y el procedimiento de regeneración de schemas.

**Base arquitectónica:** diseño §§10–12; ticket M0-T01 Deliverables.  
**Provisión / código / edición:** ninguna; documentar explícitamente que code,
edición, métodos y validación científica siguen bloqueados.  
**Worked example científico:** ninguno.

**Archivos probables:**

- `.github/workflows/ci.yml`
- `README.md`
- `docs/architecture/dependency-boundaries.md`
- `docs/development/quality-gates.md`
- `CHANGELOG.md` si el repositorio adopta changelog desde el bootstrap

**Invariantes:**

- CI usa `uv sync --locked` y ejecuta exactamente los gates versionados.
- Orden mínimo: lock/sync, Ruff check, Ruff format check, mypy strict,
  import-linter, pytest, schema drift y build.
- No descarga datasets ni requiere secrets, red de runtime, UI, solver o
  servicio para probar el core.
- README no reclama métodos soportados, exactitud, validación ni
  reproducibilidad por hash.
- Diagrama y ownership coinciden con imports reales, no con intención futura.

**Dependencias:** V-07.

**Context7 obligatorio en apply:** `uv` y cualquier action/tool externo cuya
firma o versión se fije en CI.

**Verificación/comandos de implementación:** ejecutar localmente la misma
secuencia que quedará en CI, sin alterar tests ni producción para hacerla pasar.

**Evidencia del boundary:** workflow revisable, documentación enlazada al
contrato y diseño, y logs individuales por gate. La aceptación independiente
final corresponde a V-08.

## V-08 — Gate integral e informe de aceptación M0-T01

**Tipo:** verificación final independiente; no implementa producción.  
**Objetivo:** ejecutar desde estado limpio todos los criterios M0-T01, revisar
el artefacto distribuido y emitir evidencia trazable de pass/fail.

**Base arquitectónica:** diseño §11; `TICKETS.md` M0-T01 Acceptance/Tests.  
**Provisión / código / edición:** ninguna; confirmar que permanecen **UNKNOWN**
y que no se introdujo ninguna provisión científica.  
**Worked example científico:** ninguno; la ausencia es parte del gate M0.

**Archivos probables:**

- reporte de CI o `docs/verification/M0-T01.md`
- no se cambian archivos productivos durante esta tarea

**Invariantes verificadas:** todos los criterios de §11 del diseño salvo trabajo
expresamente diferido; cero fórmulas/coefficientes/expected científicos;
instalación y build reproducibles; core in-memory; registry única; models
inmutables; diagnostics/provenance presentes; schema drift efectivo;
enforcement de imports con caso negativo.

**Dependencias:** I-08 y todas las validaciones V-01…V-07.

**Context7 obligatorio en apply:** no aplica si solo ejecuta comandos ya
fijados. Si el verificador cambia o interpreta una API externa para resolver un
fallo, debe detenerse, consultar Context7 y devolver el defecto al task owner;
no puede editar producción aquí.

**Verificación/comandos:**

```text
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy --strict src/flood_engine
uv run lint-imports
uv run pytest
uv run python -m flood_engine.adapters.cli.main schemas --output schemas/v1
git diff --exit-code -- schemas/v1
uv build
```

Si el repositorio aún no se inicializó como Git al ejecutar este plan, el drift
check debe comparar el directorio generado temporalmente contra
`schemas/v1` mediante el test de V-07; no se puede declarar verificado un
`git diff` que nunca corrió.

**Evidencia que probará el boundary:**

- logs completos y códigos de salida de cada comando;
- wheel/sdist inspeccionados e importados desde entorno aislado;
- test in-memory con filesystem/red/subprocess bloqueados;
- prueba negativa de import-linter;
- conteo verificable de una sola Pint registry;
- drift deliberado detectado y luego revertido;
- inventario de dependencias runtime;
- búsqueda/revisión que confirme ausencia de fórmulas, constantes, métodos y
  expected científicos nuevos.

## 3. Condición de cierre

M0-T01 se acepta únicamente si V-08 entrega evidencia positiva para todos los
gates y no existe discrepancia abierta. Un fallo científico no puede aparecer
porque M0-T01 no implementa ciencia; si aparece una fórmula, un valor esperado
de ingeniería, una tolerancia, una provisión o una code edition, se considera
expansión de alcance y debe retirarse, no validarse.

Permanecen diferidos: design code/edition, fuentes y rangos por método, unidades
externas aceptadas, escala, dependencias numéricas adicionales, serializers
Pint/Pydantic persistibles completos, hashes semánticos, API/sidecar, GIS,
solvers y worked examples científicos.
