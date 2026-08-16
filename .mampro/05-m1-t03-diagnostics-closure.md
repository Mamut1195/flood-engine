# M1-T03 — Cierre de diagnostics estructurados (nota de clausura)

**Estado:** cierre verificado; sin modelos nuevos
**Base:** implementación de M0-T01 (`diagnostics/model.py`, `collection.py`,
`catalog.py`) y el ticket M1-T03.

## 1. Evaluación de gap

El ticket pide: severidades, códigos estables, entity refs, remediación,
fuente, helpers de agregación/fatal gate, y tests de schema, orden de
severidad, agregación y códigos inválidos. Todo el modelo existe desde
M0-T01; M1-T02 añadió `merge_collections`. El único delta real era la
verificación explícita de **serialización por schema**.

## 2. Cierre

Se agrega `tests/domain/test_diagnostics_schema_contract.py`:

- round-trip JSON de `Diagnostic`, `DiagnosticCollection`, `FatalGate` y
  `DiagnosticCodeDefinition`;
- estructura del JSON Schema exportado de `Diagnostic`: campos requeridos
  (`code`, `severity`, `message`, `remediation`), vocabulario cerrado de
  códigos y severidades, `additionalProperties: false`;
- la construcción sin código de catálogo falla (el string libre no es el
  mecanismo).

No se introduce ninguna API nueva: el acceptance se satisface con la
superficie existente, evitando inventar helpers no requeridos.
