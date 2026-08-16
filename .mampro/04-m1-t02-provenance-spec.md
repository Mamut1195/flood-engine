# M1-T02 — Spec de provenance: hash canónico y trazabilidad de parámetros

**Estado:** spec adoptada para M1-T02 (flood-engine)
**Base:** `.mampro/00-project.md`, `mamut-flood-docs/DATA_MODEL.md` §8, §9,
§11, §22, `mamut-flood-docs/DECISIONS.md` ADR-0022/ADR-0029, y la
implementación existente de provenance/decisions (M0-T01).

## 1. Alcance

Lo ya implementado en M0-T01 permanece: `Origin` (vocabulario cerrado),
`SourceReference`, `ProvenanceNode/Edge`, `ProvenanceGraph` (DAG con
diagnostics), `EngineeringDecision`. M1-T02 agrega:

1. **Hash canónico conceptual** de modelos congelados (DATA_MODEL §22),
   con reglas de canonicalización documentadas y exclusión explícita.
2. **`EngineeringParameter`** con trazabilidad source → derivation →
   adoption mediante el grafo de provenance.
3. Primitiva de traza `upstream_of(node_id)` en `ProvenanceGraph`.
4. Tests de serialización round-trip, referencias faltantes y estabilidad
   de hash.

No goals: hashes de assets/rutas de proyecto (persistencia, fuera de
alcance del core), incertidumbre del parámetro (M10), rangos duros
(M1-T04), firma/auditoría de adopción a nivel aplicación.

## 2. Canonicalización y hash

`flood_engine.domain.hashing.canonical_hash(model, *, exclude_fields)`:

- entrada: cualquier `BaseModel` congelado del dominio;
- `model_dump(mode="json")` → tipos JSON (fechas ISO, tuples → arrays);
- `json.dumps(..., sort_keys=True, separators=(",", ":"))`: orden de claves
  canónico y forma compacta; floats por `repr` shortest-roundtrip de CPython
  (determinista);
- `exclude_fields`: conjunto explícito de campos de nivel superior a excluir
  (DATA_MODEL §22 permite excluir timestamps/no semánticos, pero la
  exclusión siempre es declarada por el llamador; el default no excluye
  nada);
- hash: SHA-256 del texto canónico, digest hexadecimal.

El hash es de estructura/valores, no un claim de reproducibilidad de
assets; ese alcance llega con la persistencia (diferido, diseño §12).

## 3. EngineeringParameter

Campos (congelado, `extra="forbid"`):

```text
parameter_id, name, kind (QuantityKind), value (CanonicalQuantity),
origin (Origin), method_id?, decision_id?, adopted_by?, adopted_at?,
notes?, provenance (ProvenanceGraph), diagnostics
```

Reglas estructurales:

- `value.quantity` debe coincidir con `kind`; el mismatch es **error de
  construcción** (entrada inválida), no diagnostic.
- El grafo debe contener un nodo con `parameter_id` y kind
  `engineering_parameter` (fatal `FE-PROVENANCE-001`).
- `origin ∈ {derived, inferred, calibrated}` ⇒ el nodo requiere al menos
  una arista entrante (algo lo produjo).
- `origin = user_adopted` ⇒ `decision_id` y `adopted_by` obligatorios
  (ADR-0029: nada se adopta en silencio).
- Integridad de referencias del grafo: ya validada por `ProvenanceGraph`.

Los orígenes raíz (`observed`, `imported`, `assumed`) no requieren arista
entrante. Ninguna regla infiere el origen desde el valor (ADR-0022).

## 4. Traza

`ProvenanceGraph.upstream_of(node_id)` devuelve la clausura transitiva
upstream en orden determinista (orden topológico filtrado). Es la primitiva
con la que el acceptance "trazar source → derivation → adoption" se prueba.

## 5. Tests

- Estabilidad de hash: mismos valores → mismo hash; cambio de valor →
  hash distinto; exclusión explícita cambia el hash; repetición estable.
- Parámetro: casos válidos por origen, fatals por regla estructural,
  mismatch value/kind, inmutabilidad profunda.
- Serialización: round-trip JSON de SourceReference, ProvenanceGraph,
  EngineeringDecision y EngineeringParameter.
