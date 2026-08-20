# M2-T03 — Spec: distribuciones Gumbel, GEV y Lognormal

**Estado:** spec adoptada para M2-T03 (flood-engine)
**Base:** `TICKETS.md` M2-T03; `.mampro/00-project.md` (fuentes adoptadas
por decisión explícita del boundary, 2026-08-19);
`.mampro/10-m2-t02-extremes-spec.md`; `HYDROLOGY_METHODS.md` §5.

## 1. Fuentes adoptadas (decisión registrada)

| ID | Referencia | Uso adoptado |
|---|---|---|
| `hosking-1990` | Hosking, J.R.M. (1990). "L-moments: analysis and estimation of distributions using linear combinations of order statistics". *J. Royal Statistical Society, Series B*, 52(1), 105–124. DOI 10.1111/j.2517-6161.1990.tb01775.x | L-moments muestrales vía PWM sin sesgo; estimación de Gumbel y GEV por L-moments, incluidas las constantes de aproximación racional y el esquema de Newton |
| `landwehr-1979` | Landwehr, J.M.; Matalas, N.C.; Wallis, J.R. (1979). "Probability weighted moments compared with some traditional techniques in estimating Gumbel parameters and quantiles". *Water Resources Research*, 15(5), 1055–1064. DOI 10.1029/WR015i005p01055 | Estimadores PWM sin sesgo `b_r` |
| `chow-1988` | Chow, V.T.; Maidment, D.R.; Mays, L.W. (1988). *Applied Hydrology*. McGraw-Hill | Lognormal por momentos de la variada log-transformada; nivel de retorno `x_T = F⁻¹(1 − 1/T)` para máximos anuales |
| `python-normaldist` | Python 3.12 stdlib `statistics.NormalDist` (docs.python.org/3/library/statistics.html#statistics.NormalDist) | Φ y Φ⁻¹ deterministas para cdf/ppf de Lognormal |

Las constantes racionales de Hosking (1990) se verificaron contra el port
GPL-3.0 `OpenHydrology/lmoments3` (port directo de las rutinas Fortran de
Hosking), consultado 2026-08-19. No se copia código: se reimplementan las
fórmulas citadas.

## 2. Parameterización (convención canónica)

- **Gumbel (máximos)**: `F(x) = exp(−exp(−(x−μ)/β))`, β > 0.
  `ppf(p) = μ − β·ln(−ln p)`.
- **GEV** (convención de Hosking; misma forma que `scipy.genextreme`):
  `F(x) = exp(−(1 − κ(x−ξ)/α)^{1/κ})` con `1 − κ(x−ξ)/α > 0`, α > 0;
  límite κ→0 = Gumbel. `ppf(p) = ξ + α(1 − (−ln p)^κ)/κ` (κ≠0).
  Frontera de soporte: con κ>0, `x ≥ ξ + α/κ` ⇒ F = 1; con κ<0,
  `x ≤ ξ + α/κ` ⇒ F = 0.
- **Lognormal**: `F(x) = Φ((ln x − μ)/σ)`, x > 0, σ > 0; μ y σ son los
  parámetros de ln X sobre la magnitud SI canónica (adimensionales por
  construcción; convención documentada).
  `ppf(p) = exp(μ + σ·Φ⁻¹(p))`.

## 3. Estimadores adoptados

- `fit_gumbel_lmoments` (Hosking 1990): `β = λ2/ln 2`, `μ = λ1 − γβ`
  (γ = constante de Euler–Mascheroni).
- `fit_gev_lmoments` (Hosking 1990): κ según τ3:
  - τ3 ≤ 0: racional `A0…A4/B1…B3`; directa si τ3 ≥ −0.8; Newton sobre
    `(1−3^{−κ})/(1−2^{−κ}) = (τ3+3)/2` si τ3 < −0.8 (inicio: racional, o
    `1 − ln(1+τ3)/ln2` si τ3 ≤ −0.97); máx 20 iteraciones, convergencia
    `|Δκ| ≤ 1e-6·κ`;
  - τ3 > 0: racional `C1…C3/D1…D2` en `z = 1−τ3`; si |κ| < 1e-5, límite
    Gumbel;
  - luego `α = λ2·κ/(Γ(1+κ)·(1−2^{−κ}))`, `ξ = λ1 − α(1−Γ(1+κ))/κ`.
- `fit_lognormal_moments` (Chow et al. 1988): media y desviación estándar
  muestral (n−1) de ln x.
- L-moments muestrales: PWM sin sesgo `b_r = (1/n)·Σ C(i−1,r)/C(n−1,r)·x_(i)`
  (Landwehr et al. 1979); `λ1 = b0`, `λ2 = 2b1 − b0`, `λ3 = 6b2 − 6b1 + b0`,
  `τ3 = λ3/λ2` (Hosking 1990).

## 4. Interfaces y guards

- `Distribution` (Protocol): `cdf(x) -> float`, `ppf(p) -> CanonicalQuantity`.
- `Estimator` (Protocol): `__call__(values: Sequence[CanonicalQuantity]) -> Distribution`.
- Entradas dimensionales como `CanonicalQuantity` kind
  `rainfall_intensity` (nunca bare floats dimensionales; V-03). Los
  parámetros location/scale de Gumbel/GEV son `CanonicalQuantity`; shape y
  los parámetros log son floats adimensionales documentados.
- Guards (ValueError preciso, sin extrapolación silenciosa): valores
  finitos; n mínimo (Gumbel 2, GEV 3, Lognormal 2); kind correcto;
  lognormal exige x > 0; λ2 > 0; |τ3| < 1; p ∈ (0,1); T > 1 para
  `return_level`; dominio de soporte GEV en cdf/ppf.

## 5. Fixtures de validación y tolerancias

Expected derivados por camino de código independiente (aritmética exacta
con `fractions` para PWM + fórmulas citadas; script registrado en
`docs/verification/M2-T03.md`). Tolerancia absoluta 1e-9 en todos los
casos: domina el redondeo IEEE-754 (~1e-15) y es irrelevante
hidrológicamente; las constantes de Hosking son la definición del
estimador adoptado.

| Caso | Entrada | Expected |
|---|---|---|
| L-moments A | (1,2,3,4) | λ1=2.5, λ2=0.8333333333333334, τ3=0.0 |
| Gumbel A | (1,2,3,4) | μ=1.8060448522692774, β=1.2022458674074696 |
| Gumbel RV T=100 | fit A | 7.336555249619086 |
| GEV A (τ3=0) | (1,2,3,4) | ξ=1.9818719092270116, α=1.4713912862194412, κ=0.2837753 |
| GEV B (τ3>0) | (1,2,4,8,16) | ξ=2.512503168704237, α=3.099425489356207, κ=−0.3873232080438902 |
| GEV D (Newton) | (1,90,95,100) | ξ=96.37250476064065, α=10.310612088037525, κ=3.311044275934394 |
| Lognormal C | (1,2,4,8) | μ=1.0397207708399179, σ=0.8948491622597644 |
| Analítico | Gumbel(0,1).cdf(0) | e^{−1} = 0.36787944117144233 |
| Analítico | Gumbel(0,1).cdf(1) | exp(−e^{−1}) = 0.6922006275553464 |
| Analítico | GEV(0,1,0.2).cdf(0) | e^{−1} |
| Analítico | Lognormal(0,1).cdf(e) | Φ(1) = 0.8413447460685428 |

Propiedades: round-trip `ppf(cdf(x)) = x` y `cdf(ppf(p)) = p` (tol 1e-9),
monotonía estricta de cdf/ppf, comportamiento en frontera de soporte GEV.

## 6. Registry

Documento nuevo `method_registry/v1/frequency-distributions.json` con tres
entradas estado **`implemented`** (referencia explícita obligatoria para
todo estado no-candidate, regla M1-T04):

- `hydrology.frequency.gumbel_lmoments` v1 → `fit_gumbel_lmoments`
- `hydrology.frequency.gev_lmoments` v1 → `fit_gev_lmoments`
- `hydrology.frequency.lognormal_moments` v1 → `fit_lognormal_moments`

Cada entrada: references (`hosking-1990`/`landwehr-1979`/`chow-1988` según
corresponda), applicability/limitations explícitos, `function` pointer y
`validation_case_ids` apuntando a los casos de §5. Los labels de quantity
son texto libre (contrato M1-T04); `shape`/parámetros log usan label
`dimensionless`.

## 7. Schemas y topología

- Las distribuciones son valores de método (no entidades de dominio): no
  entran en `FOUNDATION_SCHEMA_MODELS`; `FOUNDATION_SCHEMA_VERSION` no
  cambia (1.4.0).
- `hydrology/frequency` ya existe en la topología V-02 (placeholder); sin
  cambio de tests de arquitectura.

## 8. Non-goals / pendiente

- Goodness-of-fit, AIC/BIC, KS/AD, confidence: M2-T05.
- LP3: M2-T04 (spec propia).
- POT, regionalización, selección automática de distribución: fuera.
- El estado `validated` de las entradas requiere el gate de validación
  independiente del milestone; no se declara aquí.
