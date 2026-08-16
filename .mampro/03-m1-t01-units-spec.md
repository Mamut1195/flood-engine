# M1-T01 — Spec de unidades: serialización canónica y frontera de display

**Estado:** spec adoptada para M1-T01 (flood-engine)
**Base:** `.mampro/00-project.md` (Units), `.mampro/01-architecture-design.md`
§2.3-§2.4 y §12, `mamut-flood-docs/DATA_MODEL.md` §5 y §24,
`mamut-flood-docs/FLOOD_ENGINE.md` §4-§5.

## 1. Alcance

M1-T01 completa el módulo de unidades con lo que la foundation dejó diferido:

1. una representación serializable y persistible de cantidades canónicas;
2. una frontera de egreso (SI → unidad de display) explícita y testeada;
3. vocabulario de unidades de display curado, con definiciones exactas;
4. tests de round-trip, entrada inválida y propiedad de reversibilidad.

No goals: formateo para UI, unidades fuera del vocabulario curado,
`dimensionless` como kind serializable (se decidirá cuando un método lo
requiera), NumPy/arrays.

## 2. Forma serializable

Se adopta la forma de `DATA_MODEL.md` §5:

```json
{
  "value_si": 0.023611111,
  "quantity": "rainfall_intensity",
  "display": {"value": 85.0, "unit": "millimeter / hour"}
}
```

- `value_si`: magnitud finita en la unidad SI canónica del kind.
- `quantity`: uno de los kinds cerrados (`length`, `area`, `duration`,
  `mass`, `pressure`, `discharge`, `speed`, `acceleration`,
  `rainfall_intensity`).
- `display`: opcional; valor finito y unidad formateada por Pint tras una
  única conversión de egreso.

`CanonicalQuantity` y `QuantityDisplay` son modelos Pydantic congelados y se
añaden a las raíces de `schemas/v1`.

## 3. Vocabulario de display

El registro de aplicación define, además del vocabulario SI canónico ya
existente, unidades con definiciones exactas (metrológicas, no
hidrológicas):

| Definición | Exactitud y fuente |
|---|---|
| `minute = 60 * second` | exacta; unidad aceptada con el SI (SI Brochure 9th ed., tabla 8) |
| `hour = 60 * minute` | exacta; tabla 8 del SI Brochure |
| `day = 24 * hour` | exacta; tabla 8 del SI Brochure |
| `millimeter = meter / 1000`, `centimeter = meter / 100`, `kilometer = 1000 * meter` | prefijos SI exactos (SI Brochure, tabla de prefijos) |
| `hectare = 10000 * meter ** 2` | exacta; 1 ha = 10^4 m² (tabla 8 del SI Brochure) |
| `liter = meter ** 3 / 1000` | exacta; 1 L = 10^-3 m³ (tabla 8 del SI Brochure) |

Cualquier otra unidad de display requiere una extensión posterior con su
definición citada. No se cargan archivos de definición por defecto de Pint.

## 4. Fronteras

- Ingreso: `canonicalize_quantity(kind, value)` normaliza a SI una sola vez
  (reutiliza la validación existente: registro de aplicación, magnitud
  escalar soportada, finitud).
- Egreso: `to_display(value, unit=...)` realiza una sola conversión SI →
  display y exige finitud; el error dimensional se propaga
  (`pint.DimensionalityError`), nunca se aproxima.
- Reconstrucción: `canonical_to_quantity(data)` regenera la cantidad SI sin
  conversión (el registro ya es SI) y revalida magnitud/finitud.
- Las APIs dimensionales públicas siguen sin aceptar bare floats.

## 5. Política de tolerancia para round-trip

Las conversiones del vocabulario son múltiplos exactos del SI; la única
fuente de discrepancia es la representación float. Los tests usan
`pytest.approx(rel=1e-12)` con esa justificación explícita. No se adopta
ninguna tolerancia global para ciencia futura.

## 6. Evidencia externa

- Pint 0.25.3 bloqueado: `Quantity.to()`, `Quantity.m`, `UnitRegistry.define`
  (consultas previas del diseño §14; sonda de runtime del 2026-08-15).
- Definiciones de unidades: BIPM, SI Brochure, 9th edition (2019), tabla 8
  y tabla de prefijos — definiciones exactas, sin contenido hidrológico.
