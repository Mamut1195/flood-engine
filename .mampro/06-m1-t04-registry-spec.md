# M1-T04 — Spec del Method Registry completo (loader/validator)

**Estado:** spec adoptada para M1-T04 (flood-engine)
**Base:** `mamut-flood-docs/FLOOD_ENGINE.md` §6 y §28,
`HYDROLOGY_METHODS.md` §1 y §24, `TICKETS.md` M1-T04, y la implementación
I-06/I-07 existente (`methods/*`, `adapters/registry/loader.py`).

## 1. Alcance

Completar el contrato de entrada del registry y su validación estructural:

1. Campos del registry según FLOOD_ENGINE §6: `applicability`,
   `limitations`, `function`, `validation_case_ids` (existentes), y rangos
   por input (`hard_range`, `recommended_range`).
2. Reglas de estado: `sourced` en adelante exige referencia explícita;
   `validated` exige además validation cases (ya implementado).
3. Rechazo de rangos mal formados (límites no finitos, cota inferior mayor
   que la superior, rango sin cotas).
4. Documento de ejemplo estructural distribuido en `method_registry/v1/`
   (sin ciencia: estado `candidate`).
5. Formato de documento: **JSON canónico**. YAML se mantiene con diagnostic
   de no-soportado (decisión registrada en M0-I07; añadir PyYAML requeriría
   una decisión de dependencia explícita).

## 2. Modelo

```text
MethodRange (frozen): lower: float | None, upper: float | None
  - al menos una cota; cotas finitas; lower <= upper si ambas existen.
MethodInputSpec += hard_range?: MethodRange, recommended_range?: MethodRange
MethodMetadata  += applicability: tuple[str, ...] = (),
                   function: str | None = None
```

`hard` vs `recommended` sigue HYDROLOGY_METHODS §24: el rango duro es
límite estructural; el recomendado produce diagnostics en métodos futuros,
no en esta fundación.

## 3. Reglas del registry (diagnostics fatales FE-SCHEMA-001)

- identidad duplicada (existente);
- mismatch metadata/contrato (existente);
- `validated` sin referencia o sin validation cases (existente);
- **nuevo:** estado distinto de `candidate` sin referencias.

Las reglas viven en `MethodRegistry`, de modo que el loader y el uso en
memoria comparten la misma validación.

## 4. Versionado de schema

Los campos nuevos son compatibles hacia adelante: `FOUNDATION_SCHEMA_VERSION`
pasa a `1.1.0` (política major/minor/patch de ARCHITECTURE §14).

## 5. Tests

- Golden: documento completo carga de forma determinista (dos cargas iguales).
- Documento vacío carga como registry válido vacío.
- Duplicados, referencia faltante por estado, rangos inválidos → diagnostics
  precisos con posición de entrada.
- El documento distribuido `method_registry/v1/foundation-samples.json`
  carga limpio.
- YAML sigue siendo no-soportado (regresión existente).
