# Unidades — política del módulo `flood_engine.units`

Este documento es la referencia del módulo de unidades completado por
M1-T01. La especificación adoptada está en
`.mampro/03-m1-t01-units-spec.md`.

## Sistema canónico

El sistema interno es SI (`.mampro/00-project.md`, Units): `meter`,
`second`, `kilogram`, `pascal`, `meter ** 3 / second`, `meter / second`,
`meter / second ** 2`. La conversión ocurre una sola vez en el ingreso
(`canonicalize_*`, `canonicalize_quantity`) y una sola vez en el egreso
(`to_display`). El núcleo nunca convierte de forma oportunista.

El registro de aplicación es único y se construye solamente en
`flood_engine/units/registry.py` (verificado por contrato de arquitectura).

## Vocabulario de display

Además del vocabulario SI canónico, el registro define unidades con
definiciones exactas (metrológicas, no empíricas ni hidrológicas):

| Unidad | Definición | Fuente |
|---|---|---|
| `minute` | `60 * second` | SI Brochure 9th ed. (2019), tabla 8 — exacta |
| `hour` | `60 * minute` | tabla 8 — exacta |
| `day` | `24 * hour` | tabla 8 — exacta |
| `millimeter`, `centimeter`, `kilometer` | prefijos SI exactos | tabla de prefijos del SI |
| `hectare` | `10000 * meter ** 2` | tabla 8 — 1 ha = 10^4 m², exacta |
| `liter` | `meter ** 3 / 1000` | tabla 8 — 1 L = 10^-3 m³, exacta |

Agregar otra unidad de display exige su definición exacta citada; no se
carga el archivo de definiciones por defecto de Pint.

## Serialización canónica

La forma persistible sigue `DATA_MODEL.md` §5:

```json
{
  "value_si": 2.3611111111111113e-05,
  "quantity": "rainfall_intensity",
  "display": {"value": 85.0, "unit": "millimeter / hour"}
}
```

- `CanonicalQuantity.value_si` es finito y está en la unidad SI canónica del
  kind; `display` es metadata de egreso opcional.
- Los kinds forman un vocabulario cerrado (`QuantityKind`); el destino SI de
  cada kind vive en `units/kinds.py` y es compartido por ingreso y
  serialización para evitar drift.
- `quantity_to_canonical` (egreso) y `canonical_to_quantity` (reconstrucción
  SI sin conversión) son las únicas puertas entre cantidades Pint y registros
  persistibles.

## Política de floats

- NaN/Inf se rechazan en ingreso, egreso y en los modelos serializables.
- Solo magnitudes escalares inmutables soportadas (sin NumPy en M0/M1).
- Los bare floats no cruzan APIs dimensionales (contrato de arquitectura).
- Round-trips de unidades curadas se prueban con `rel=1e-12`; la justificación
  es que las conversiones son múltiplos exactos del SI y la única fuente de
  discrepancia es la representación float.

## Estado

`dimensionless` y otros kinds se decidirán cuando un método los necesite; no
se inventan unidades por adelantado.
