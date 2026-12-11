# Critical review of the validation method: Eliana's equation for herbaceous vegetation
08/12/2026. Independent review, done in a separate session.

> **Everything here is EXPLORATORY.** The pre-registered test and the results already reported were not changed. The protocol changes I propose are in `PRE_REGISTRO_v3_PROPOSTA.md`.
>
> **Scripts** (no old script was edited):
> - `02_codigo/14a_base_auditoria.py` rebuilds the database and checks the reported numbers: N0 1.83, E0 6.28, E3 1.17×N0. **It matches.**
> - `02_codigo/14b_revisao_metricas.py` computes the metrics, the validation schemes and the t/ha scale.
> - `02_codigo/14c_escada_poder_piso.py` runs the model ladder, the assurance sensitivities, the permutation, power, floor and variogram.
>
> **Outputs:** `03_saidas/14_*.csv`, `03_saidas/14c_*.csv` and the logs `14b_log.txt` and `14c_log.txt`.
>
> **Sign convention:** in this document, bias = predicted − observed in ln. Positive means the model overestimates. Note: in the older CSVs (`10_validacao_v2.py`) `vies_ln` has the opposite sign (observed − predicted).

---

## 0. Summary in 8 lines
1. **The design (LOGO by 150 km groups) is correct and conservative.**
   - The residual variogram shows dependence only up to about 10 km, maybe up to 50 km.
   - There is no leakage in the refitted models. There is leakage in E0 in the Pampa, because Bagé is the calibration data itself.
2. **The effective sample size is 12 groups (18 sites), not 52.** The pre-registered criterion detects a true gain of 15–20% (ratio ≤ 0.85) with 65–90% power. Gains of 5–10% are undetectable.
3. **There is a sign error in the report.** In the Pampa, the faithful equation **underestimates** (about ×1.4), it does not overestimate. In Bagé it overestimates (×1.25); outside Bagé it underestimates (×1.8).
4. **E0 is evaluated outside its domain.** All units outside the Pampa and 17 of the 31 in the Pampa are outside the spectral range of Bagé.
   - E0's error is also inflated by weak-assurance data: without the Fidelis source, the factor drops from 6.3 to 4.9; with green units only, it drops to 2.7.
5. **The spectra carry real but insufficient information.**
   - By permutation, an E3 with shuffled spectra gives 1.35×N0. The real E3 gives 1.17×N0 (p < 0.003).
   - Even so, no spectral model, global or by UFRGS grassyn, beats the biome median.
6. **The "global prediction" (step 2) reverses the sign of the equation.** Over all of Brazil, the estimated slope on E0 is β ≈ −0.37. Within the same UFRGS grassyn type, it is β ≈ +0.13. The gain of step 2 over E0 comes from reproducing the difference between biomes, not from the physics of the equation.
7. **The UFRGS grassyn step is not testable beyond the biome with these data.** Only 2 types have 2 or more groups, and the type almost always coincides with the biome.
8. **Metrics:**
   - Keep the typical factor exp(RMSE ln), which has no back-transformation bias.
   - Add the group-weighted version and the skill score.
   - Replace Pontius "allocation" with the Kobayashi–Salam decomposition.
   - In the carbon product, use the **arithmetic mean** (or ln + Baskerville/Duan). The median underestimates the total by about 25%; the arithmetic mean by about 13%.

**Conclusion: the method is basically right and the conclusion "nothing beats the biome median" holds in every variant.** The proposed changes are about reporting (sign, group weighting, domain, assurance) and the protocol for the next round (v3). No change makes the equation pass.

---

## 1. Is the validation design right?

### 1.1 Power with 12–17 groups
**Diagnosis.**
- The main test has 52 units, but only 18 sites and 12 groups of 150 km (`14_composicao_principal.csv`).
- Two Pampa groups add up to 56% of the units: group 27 has 35% and group 29 has 21%.
- In the per-unit metric, the "Brazil" result is largely a Pampa result.

**Test: power simulation** (`14c_poder.csv`).
- I used the 12 real groups and a synthetic predictor with a known true gain.
- The error was simulated in two ways: 100% independent, or 50% shared within the group.
- For each scenario, I checked whether the pre-registered criterion declares "demonstrates gain": whole CI below 1, most groups better and gain Spearman > 0.

| true ratio vs N0 | power of the pre-registered criterion | power of the per-group Wilcoxon (p < 0.05) |
|---|---|---|
| 0.95 | 5–8% | ~0% |
| 0.90 | 24–33% | ~1% |
| 0.85 | 63–70% | ~9% |
| 0.80 | 89–93% | ~21% |
| 0.70 | 100% | ~90% |

**Reading.**
- With 12 groups, only a gain of at least 15–20% in the typical factor has a good chance of showing up.
- The per-group Wilcoxon is much less powerful: it needs about a 30% gain. It should serve as confirmation, not as a criterion.
- "Did not pass" means "there is no gain ≥ 15–20%", not "there is no gain". This must be stated in the text.

### 1.2 Single linkage at 150 km: is it reasonable?
**Test: residual variogram with a permutation envelope** (`14c_variograma_residuos.csv`).
- I used 71 Brazilian sites, with residual = site ln median minus biome median, and only pairs within the same biome.
- The envelope comes from 500 permutations of the residuals within each biome.

| distance | pairs | γ | 95% envelope | reading |
|---|---|---|---|---|
| 0–10 km | 22 | 0.095 | 0.16–0.50 | **clear dependence** (p < 0.001) |
| 10–25 km | 22 | 0.21 | 0.16–0.54 | lower part of the envelope |
| 25–50 km | 21 | 0.18 | 0.12–0.51 | lower part of the envelope |
| 50–100 km | 22 | 0.42 | 0.20–0.51 | no dependence |
| >100 km | 545 | 0.11–0.34 | inside | no dependence |

**Reading.**
- Detectable dependence goes up to about 10 km, maybe up to 50 km.
- Pairs closer than 10 km almost always come from the same source. Part of what looks like autocorrelation is a **source effect** (same method and same author).
- **150 km is conservative.** The "leave-one-source-out" test is a necessary complement, because the source is a second source of dependence that distance does not capture.

The other schemes compared (`14_metricas_revisao.csv`, N0 in the main set):

| scheme | groups | N0 (factor) | E3 (ratio) | reading |
|---|---|---|---|---|
| LOGO 150 km (pre-registration) | 12 | 1.83 | 1.17 | reference |
| LOGO 50 km | 14 | 1.87 | 1.14 | same |
| LOGO 300 km | 6 | — | — | few groups; the Pampa becomes a single group |
| leave-one-source-out | 14 | 1.66 | 1.33 | E3 still worse |
| leave-one-site-out | 18 | — | — | see CSV, same order |
| random k-fold | — | — | — | **optimistic**: do not use |

- **Regular spatial blocks** (1–2° grid) would give practically the same groups, because the 18 sites lie in about 12 distant clusters. They add nothing.
- **Theoretical counterpoint.** Wadoux et al. (2021) show that no cross-validation, spatial or not, estimates the accuracy of a **map** when the sample is clustered and opportunistic. Only a probability sample estimates that.
- LOGO answers another question: "does the model work in a new place, without calibration data there?". That is the right question **for choosing the model**. But the LOGO error **is not** the error of the Brazil map, and this should be written down.

### 1.3 Is there leakage?
- **N0, N1, E1, E2, E3, F1, F2 and H1:** no leakage. The parameters are estimated only in the training set of each fold (checked in the code).
- **E0 in the Pampa: there is leakage.** The 8 Bagé units (FONSECA_2004_TESE) are the data that generated the equation's coefficients.
  - In Bagé, E0 errs by ×1.63 and overestimates (+0.22 ln).
  - In the rest of the Pampa, it errs by ×2.07 and underestimates (−0.57 ln).
  - Recommendation: report the Pampa E0 **without Bagé**, or with Bagé flagged as "fit".
- **Decision leakage** (the "garden of forking paths"): filters and sensitivities were added after seeing the numbers. Examples are Calabozo without purity and the exclusion of wet grasslands. This does not favour the equation, because nothing passed, but every sensitivity decided after seeing data must remain labelled as such, as it already is.
- **Nested validation:** only needed when something is **chosen** with the same data. Examples: ridge λ, number of coefficients, or the "best model" among several. Today, choosing the winner among 9 candidates with the same LOGO would be optimistic. Since none won, it had no effect. In the ridge I tested, λ was chosen by an inner (nested) LOGO.

### 1.4 Is the pixel-month unit with the median the best?
- **Pixel-month: yes.** It is the scale at which the equation is used (monthly composite). The alternatives, annual or per site, lose seasonality, which is the equation's promise.
- **Median: not ideal.**
  - The pixel integrates biomass **linearly** over its area (sum of t/ha over 900 m²). The field value that corresponds to the pixel is the **arithmetic mean** of the quadrats, and only then the ln.
  - The ln median estimates the geometric mean, which is below the arithmetic mean by about exp(σ²/2). With σ ≈ 0.24 between replicates of the same unit, this gives about +3%.
  - The effect is small, but systematic and larger at heterogeneous sites.
  - **v3 proposal:** unit = ln(arithmetic mean of the replicates). The median stays as a sensitivity. It would not change the conclusion: 3% is far below the difference between models.
- **The real weight is the group.** Units of the same group are not independent. The main metric should be **group-weighted**, with the unit-weighted one alongside (see 2.3).

---

## 2. Is the error metric right?

### 2.1 Does exp(RMSE ln) have back-transformation bias?
- **No, for what it measures.** exp(RMSE ln) is a typical multiplicative factor, computed entirely in ln. Back-transformation bias (Duan 1983; Baskerville 1972; Sprugel 1983) appears when going back to **t/ha** to estimate a **mean** or a **total**. That affects the product, not the metric.
- **Pre-registration v2 is right** to validate in ln without Duan and to apply the correction only to the stock.

### 2.2 MAE, bias, R² and NSE in ln and in t/ha
Main, LOGO 150 km (`14_metricas_revisao.csv` and `14_metricas_tha.csv`):

| model | typical factor | MSE skill vs N0 | NSE (ln) | MAE (ln) | bias pred−obs (ln) |
|---|---|---|---|---|---|
| N0 ln median by biome | 1.83 | 0 | 0.40 | 0.44 | +0.08 |
| N0m ln mean by biome | 1.86 | −0.04 | 0.37 | 0.46 | +0.08 |
| NH mean by biome with partial pooling | 1.80 | +0.06 | 0.43 | 0.46 | +0.07 |
| E0 faithful Eliana | 6.28 | −8.2 | −4.5 | 1.33 | −1.22 |
| E1 Eliana + intercept by biome | 2.59 | −1.46 | −0.48 | 0.70 | +0.04 |
| E3 4 coefficients | 2.15 | −0.58 | 0.05 | 0.56 | −0.05 |
| E1β intercept by biome + estimated slope | 1.87 | −0.06 | 0.36 | 0.47 | +0.05 |

- The NSE of N0 (0.40) shows that the biome median already explains about 40% of the ln variance. Almost all the available signal is **between biomes**.
- The **skill score** (1 − MSE_model/MSE_N0; Murphy 1988) is the standard form of "ratio vs null" and is additive. I recommend reporting it alongside the factor ratio.

In t/ha (LOGO 150 km; the mean observed value is 2.75 t/ha):

| prediction | RMSE (t/ha) | bias in the total |
|---|---|---|
| exp(ln median) | 2.55 | **−25%** |
| exp(ln median) × Duan | 2.55 | −20% |
| exp(ln mean) × Baskerville | 2.58 | −14% |
| exp(ln mean) × Duan | 2.58 | −15% |
| **arithmetic mean in t/ha** | **2.54** | **−13%** |
| E1 × Duan | 3.79 | +29% |
| E0 faithful Eliana | 3.60 | −72% |

The negative bias left in the arithmetic mean (−13%) comes from LOGO. When a high group is left out (Campos Gerais, Itirapina), its biome is left with no data or with low data. It is the cost of predicting a new place, not a defect of the estimator.

### 2.3 Group-weighted or unit-weighted
- **Per unit**, N0 has a factor of 1.83 and is dominated by the 2 large Pampa groups.
- **Per group** (each group weighs the same), N0 has a factor of 1.98.
- **Model ratios barely change:** E3 1.17 → 1.23; E1β 1.02 → 1.02.
- **Recommendation:** the main metric should be the per-group one, because each group is an independent replicate. The per-unit one goes alongside. The group bootstrap CI is already consistent with group weighting.

### 2.4 Error floor of the field data
The v2 floor (1.44) is the deviation **between quadrats**. The unit, however, is the median of n quadrats, so its floor is lower.

**Test** (`14c_piso_unidade.csv`, 109 measurements from the unit assurance):

| component | sd (ln) | factor |
|---|---|---|
| replicates within the unit (per measurement) | 0.24 | 1.27 |
| **replicates → unit** ((π/2)·σ²/n) | **0.21** | **1.24** |
| compartment: litter not reported in 45 of 52 units | not estimable with the data | scenario below |
| **N0 (LOGO 150 km)** | 0.61 | **1.83** |

- **Compartment uncertainty.** No source gives litter as a number (only yes, no or uncertain), so I could not estimate it from data.
  - Scenario: if loose litter is worth 20 to 50% of standing biomass, and there is a 50% chance it was included, the deviation is 0.08 to 0.19 in ln.
  - With that, the unit floor rises to about 1.25–1.33.
- **Components that cannot be measured here:** georeferencing error and the support difference between quadrat and pixel. These probably dominate.
- **Reading.** N0 (1.83) is well above the data floor (about 1.24–1.33). **There is room for a good predictor to gain.** The rule that "N0 is within ≤ 15% of the floor" is not triggered.
- What prevents the gain is not replicate noise. It is probably the **coordinate**: of the 9 new sites, only 1 has "high" confidence, and the FF sites are a separate case.
  - **Correction of 09/12** (see `03_saidas/18_RESUMO.md`): the FF sites **do have** per-plot coordinates in the 599 database. The problem is that the v2 unit pools, within the same site × month, plots up to about 80 km apart and uses a median coordinate.
  - Regrouping by measurement coordinate ("database C", 67 units), the conclusion does not change.

### 2.5 Assurance sensitivities (requested by the main session)
LOGO 150 km. Values are the typical factor; in parentheses, the ratio vs N0 (`14c_escada.csv`).

| database | n / groups | N0 | faithful E0 | global E3 | β·E0 within UFRGS grassyn |
|---|---|---|---|---|---|
| main | 52 / 12 | 1.83 | 6.28 | 2.15 (1.17) | 1.92 (1.05) |
| without Fidelis | 46 / 11 | 1.83 | **4.89** | 2.05 (1.12) | 1.86 (1.02) |
| green only | 37 / 7 | 1.79 | **2.71** | 1.95 (1.09) | 1.81 (1.01) |
| without Bagé | 44 / 12 | 1.84 | 7.29 | 2.15 (1.17) | 1.97 (1.07) |

- E0's error is very sensitive to assurance. Units with an ambiguous compartment, usually from the Cerrado and higher, inflate the equation's error.
- With green units only, E0 errs by ×2.7 (ratio 1.5), against ×6.3 in the main database.
- **To "measure the equation fairly", also report E0 in "green only" and "without Bagé".**
- The conclusion "nothing beats N0" does not change in any of the databases.

---

## 3. Median or mean as the null; what to use in the product
- **Consistency between null and metric.** The ln mean minimizes the squared ln error; the median minimizes the absolute error. With RMSE as the metric, the "fair" null is the ln mean.
- **In practice, it made no difference.** The ln mean gives 1.86, the median 1.83, and partial pooling 1.80 [CI 0.86–1.09 vs N0]. Out of sample, the median was even slightly better, because it is robust to extreme groups.
- **Recommendation for the null (v3):** ln mean by biome **with partial pooling** (empirical Bayes, Gelman & Hill 2007). It is consistent with RMSE and does not depend on a biome with a single group. The median stays as a sensitivity. **Do not rewrite v2.**
- **Recommendation for the product (stock in t/ha, then × 0.47 for t C/ha):** use the **arithmetic mean in t/ha** by stratum, or exp(ln mean) with Baskerville or Duan. Both give almost the same result (−13 to −15% in LOGO, against −25% with the median). The median **underestimates** the total stock.
- State on the map: "value = expected mean of standing herbaceous aboveground biomass (available forage, kg DM/ha) by stratum".

---

## 4. Pontius: origin, suitability, decision
- **Origin.** Pre-registration v2 cites two sources:
  - Pontius & Millones (2011), "Death to Kappa", *Int. J. Remote Sensing* 32:4407–4429. It is for categorical maps.
  - Pontius, Thontteh & Chen (2008), *Environmental and Ecological Statistics* 15:111–142, for maps of a **real variable**. The central idea of the paper is to separate **quantity** information from **location** information, at several resolutions. The form MAE = |mean error| + (MAE − |mean error|) appears in Pontius's later work (*Metrics That Make a Difference*, 2022).
  - I could only confirm the abstract of the 2008 paper, not the full text.
- **Does it make sense for us?**
  - The **quantity** part is the |bias|. It applies to any comparison.
  - The **allocation** part was designed for a map where the total is fixed and the error is "putting the value in the wrong pixel". In a point regression with 52 scattered points, it is just "non-systematic error", with no spatial content.
  - The name is misleading: it suggests swapping between pixels, which we do not test.
- **Alternative consistent with RMSE:** the Kobayashi & Salam (2000) decomposition, MSD = bias² + (difference of standard deviations)² + lack of correlation.
  - E1: bias² 0.001, scale 0.01, **lack of correlation 0.89**.
  - E3: 0.003 / 0.14 / 0.44.
  - N0: 0.006 / 0.08 / 0.28.
  - It shows that E1's problem is not "spreading too much" (scale). It is **not following the variation** (correlation).
- **Decision: adapt.** Keep quantity (bias, with sign). Replace "allocation" with Kobayashi–Salam. Pontius comes back when there is a map and a probability sample to assess it.

---

## 5. Optimizing the regression: what the literature does and what I tested
### 5.1 Literature (moderate search)
- **Pampa.**
  - Bremm et al. estimated forage mass of native grassland with Landsat NDVI, with R² ≈ 0.61 in validation (n = 114).
  - Guerini Filho & Kuplich, with field spectroradiometry in Santa Maria, reached an adjusted R² of 0.72 with EVI and **CAI** (cellulose absorption index, sensitive to dry material).
  - There are studies with MODIS in the Ibirapuitã APA.
  - These numbers come from **validation within the same site or region**, which is optimistic for our case.
- **Cerrado:** almost all the work with Landsat or Sentinel-2 is about **woody** biomass. I found no satellite calibration of herbaceous biomass for open or shrubby grassland.
- **Grasslands worldwide:**
  - The scale difference between quadrat (0.25 m²) and pixel is a recognized problem; some use drones (UAV) as a bridge (ESSD 2023, Tibetan Plateau).
  - Differences in method, quadrat size and clipping between sources affect accuracy.
- **Spatial validation:** Roberts et al. (2017), Meyer et al. (2019), Ploton et al. (2020), Meyer & Pebesma (2021, area of applicability), Wadoux et al. (2021) and de Bruin et al. (2022, clustered samples).
  - **Practical consensus:** to choose the model, use block or group CV. To declare map accuracy, use a probability sample. Always report the **area of applicability** (where the predictors are within the training range).

### 5.2 What I tested
All with 150 km LOGO and the same 52 units:

| alternative | ratio vs N0 | groups better | reading |
|---|---|---|---|
| E1β: Eliana with estimated slope + biome (β ≈ 0.17) | 1.02 | 7/12 | shrinks the equation by about 80% and ties |
| ridge on the 3 bands + biome (nested λ) | 1.02 | 5/12 | chosen λ is high, so it falls back to the null |
| NDTI (SWIR1−SWIR2)/(SWIR1+SWIR2) + biome | 1.02 | 6/12 | same |
| Eliana annual mean (12 months) + biome | 1.24 | 3/12 | worse |
| biome level with partial pooling | 0.98 [0.86–1.09] | 6/12 | best null, no demonstrable difference |
| **Pampa only** (LOGO 50 km, 5 groups): E1β | 0.986 [0.97–1.00] | 4/5 | local hint; permutation p = 0.125 |

**Not tested, with justification:**
- **Random forest:** n = 52 in 12 groups and 3–4 predictors. A flexible model would only increase overfitting, and the ridge itself already chooses "no signal". scikit-learn is also not installed, and I did not install packages. Left for when there are more than 50 groups.
- **NDVI, EVI and CAI:** the current extraction only has red, swir1 and swir2. A new GEE extraction is needed (nir; and CAI requires hyperspectral bands, so on Landsat the substitute is NDTI, which I tested).
- **Full time series:** I tested the annual mean and the seasonal anomaly (H1 in v2). Per-pixel phenology (amplitude, peak date) requires extracting several years.

**Spectra permutation** (`14c_permutacao_espectros.csv`, 300 permutations): it asks what ratio a model **without** spectral information obtains.

| model | observed | with shuffled spectra (median [5–95%]) | p |
|---|---|---|---|
| E3 4 coefficients | 1.17 | 1.35 [1.28–1.44] | < 0.003 |
| global a + β·E0 | 1.20 | 1.33 [1.29–1.37] | < 0.003 |
| global ridge | 1.30 | 1.32 [1.29–1.40] | 0.08 |

**Reading.** The spectrum **does** carry information: the real E3 is much better than an E3 with noise. But the information does not cover the cost of estimating the coefficients with 12 groups. That is why no model beats the biome median.

---

## 6. The project ladder: base → global → UFRGS grassyn
Main Brazil, LOGO 150 km (`14c_escada.csv`). Each step is compared with the **null** and with the **previous step**, group by group. The "groups better" column uses an exact sign permutation on ΔMSE per group; CIs are by group bootstrap.

| step | model | typical factor | ratio vs N0 [group CI] | groups better than N0 | ratio vs previous step [CI] | groups better than the previous (p) |
|---|---|---|---|---|---|---|
| null | N0 biome median | 1.83 | 1 | — | — | — |
| **1 BASE** | **E0 faithful Eliana** | **6.28** | 3.43 [3.0–7.5] | 1/12 | — | — |
| 2 global | E0 + single level (1 parameter) | 5.09 | 2.78 | 0/12 | 0.81 [0.40–0.78] | 8/12 (0.02) |
| 2 global | a + β·E0 (2 parameters) | 2.20 | 1.20 [1.01–1.65] | 2/12 | 0.35 [0.16–0.45] | 9/12 (0.006) |
| 2 global | E3, 4 coefficients | 2.15 | 1.17 [0.99–1.63] | 4/12 | 0.34 | 10/12 (0.007) |
| 2 global | ridge, nested λ | 2.38 | 1.30 [1.06–1.65] | 4/12 | 0.38 | 10/12 (0.007) |
| 3 UFRGS grassyn | level by type (partial pooling) | 1.91 | 1.04 [0.90–1.38] | 3/12 | 0.87 vs a+β·E0 [0.75–0.99] | 9/12 (0.06) |
| 3 UFRGS grassyn | N1 median by type | 1.91 | 1.04 [1.00–1.37] | 3/12 | 0.87 | 10/12 (0.16) |
| 3 UFRGS grassyn | a + β·E0 + type (partial pooling) | 2.04 | 1.11 [0.91–1.65] | 1/12 | 0.93 | 7/12 (0.50) |
| 3 UFRGS grassyn | β·E0 within the type (β ≈ +0.13) | 1.92 | 1.05 [1.00–1.27] | 5/12 | 0.87 | 9/12 (0.13) |

Note: the ratios are computed per unit, and the CIs in brackets per group (bootstrap of the group-weighted ratio). That is why a ratio may fall outside its CI, as in 0.81 [0.40–0.78].

**Reading step by step.**
1. **Base (E0).**
   - Errs by ×6.3 in Brazil and ×2.7 with green units only.
   - Outside the Pampa, all units are outside the spectral range of Bagé (`14c_dominio_bage.csv`), so it is extrapolation.
   - The error is one of level: it underestimates the Cerrado by about 18×.
   - Fair validation of the base: (i) exclude Bagé; (ii) report by biome; (iii) report the area of applicability.
2. **Global.**
   - Gains a lot relative to E0 (ratio 0.34–0.38, 10 of 12 groups, p < 0.01). **This is the only demonstrable gain of the ladder.**
   - But it is **worse than or equal to the null** (1.17–1.30).
   - **Note:** the global β is **negative** (median −0.37). Across Brazil, a higher Eliana prediction corresponds to lower observed biomass. The Cerrado has "little forage" reflectance and high biomass.
   - In other words, the global recalibration "works" because it turns the equation into a biome proxy. It is Simpson's paradox.
   - **It is not an improved version of Eliana's equation, and must not be presented as such.**
3. **UFRGS grassyn.**
   - Within the same type, the slope becomes positive again (β ≈ +0.13), but small. It ties with the null (1.04–1.05).
   - It beats the global step (0.87), but not significantly.
   - **In the main test, only "Savannas in the Cerrado" (4 groups) and "Pampa grasslands" (2 groups) have 2 or more groups.** The other types coincide with the biome.
   - **With these data, step 3 is not distinguishable from "biome"**, so the value of UFRGS grassyn can be neither affirmed nor denied.

**Does the number of groups allow the gain to be affirmed?**
- From step 1 to 2: yes, the improvement is large and consistent.
- From step 2 to 3, and for any step against the null: no. For 10% gains, power is below 35% (section 1.1).
- To test UFRGS grassyn, at least about 5 groups per type are needed in the types that differ from the biome.

---

## 7. Protocol for fair validation, with or without optimization
Details are in `PRE_REGISTRO_v3_PROPOSTA.md`. In short:
1. **Locked test set (holdout).** The next groups that arrive from requests to authors are **locked** until all models are frozen. They are evaluated only once.
2. **Nested LOGO for everything that involves a choice.** The outer fold is a 150 km group or a source, and measures the error. The inner fold is LOGO within training and chooses hyperparameters (λ, number of coefficients, pooling).
   - Faithful E0 has nothing to choose. It is evaluated only in the outer fold, without Bagé.
   - This way, the faithful equation and any optimized version are compared on the **same** outer folds.
3. **The ladder is compared with two references:** the null (biome with partial pooling) and the previous step. Per-group test with sign permutation and CI by group bootstrap.
4. **Metrics.**
   - Main: **group-weighted** typical factor and skill score.
   - Alongside: the per-unit factor, signed bias, Kobayashi–Salam, and t/ha metrics with Baskerville or Duan.
5. **Pre-declared database and sensitivities:** green only; without Fidelis; without Bagé (for E0); leave-one-source-out; coordinate with high or medium confidence.
6. **Area of applicability:** flag on the map the pixels whose spectrum and stratum are outside the training range (Meyer & Pebesma 2021).
7. **Reading power:** declare beforehand that the test only detects gains of at least 15–20%.

---

## 8. Final table

| item | keep | change | test later |
|---|---|---|---|
| LOGO with 150 km groups | ✔ (conservative, confirmed by the variogram) | | |
| leave-one-source-out | | add as a mandatory sensitivity | |
| pixel-month unit | ✔ | | |
| median of replicates | | ln(arithmetic mean of replicates) in v3 | |
| typical factor exp(RMSE ln) | ✔ | | |
| unit weighting | | main metric **per group**; per unit alongside | |
| skill score, NSE, MAE, signed bias | | add | |
| Pontius quantity | ✔ (= bias) | | |
| Pontius allocation | | replace with Kobayashi–Salam | returns with a map + probability sample |
| null = biome median | ✔ in v2 | ln mean with partial pooling in v3 | |
| stock product | | **arithmetic mean** (or Baskerville/Duan), not the median; then × 0.47 | |
| error floor | | per-unit floor (about 1.24) + compartment scenario | georeferencing (variability within the coordinate radius, in GEE) |
| Bagé leakage in E0 | | report E0 without Bagé | |
| sign of the Pampa bias in the report | | **correct: underestimates** | |
| E0 in "green only" | | report alongside | |
| global step (E3 etc.) | | present as a "biome proxy" (β < 0), not as an improved Eliana | |
| UFRGS grassyn | | | needs ≥ 5 groups per type |
| NDVI/EVI, phenology | | | new GEE extraction |
| random forest | | | only with > 50 groups |
| locked test set + nested LOGO | | adopt in v3 | |
| area of applicability | | adopt on the map | |

---

## References
- Baskerville, G.L. (1972). Use of logarithmic regression in the estimation of plant biomass. *Can. J. Forest Res.* 2:49–53.
- Bremm, C. et al. Landsat/NDVI and forage mass in native grassland of southern Brazil. Seen on PMC: https://pmc.ncbi.nlm.nih.gov/articles/4541953/ (full bibliographic data to be checked).
- Cawley, G.C. & Talbot, N.L.C. (2010). On over-fitting in model selection and subsequent selection bias in performance evaluation. *JMLR* 11:2079–2107.
- de Bruin, S., Brus, D.J., Heuvelink, G.B.M., van Ebbenhorst Tengbergen, T. & Wadoux, A.M.J-C. (2022). Dealing with clustered samples for assessing map accuracy by cross-validation. *Ecological Informatics* 69:101665.
- Duan, N. (1983). Smearing estimate: a nonparametric retransformation method. *JASA* 78:605–610.
- Gauch, H.G., Hwang, J.T.G. & Fick, G.W. (2003). Model evaluation by comparison of model-based predictions and measured values. *Agronomy Journal* 95:1442–1446.
- Gelman, A. & Hill, J. (2007). *Data Analysis Using Regression and Multilevel/Hierarchical Models*. Cambridge.
- Guerini Filho, M. & Kuplich, T.M. Avaliação de dados hiperespectrais como preditores para biomassa de campos nativos. *Rev. Bras. Cartografia*. https://seer.ufu.br/index.php/revistabrasileiracartografia/article/view/44114
- Kobayashi, K. & Salam, M.U. (2000). Comparing simulated and measured values using mean squared deviation and its components. *Agronomy Journal* 92:345–352.
- Meyer, H., Reudenbach, C., Wöllauer, S. & Nauss, T. (2019). Importance of spatial predictor variable selection in machine learning applications. *Ecological Modelling* 411:108815.
- Meyer, H. & Pebesma, E. (2021). Predicting into unknown space? Estimating the area of applicability of spatial prediction models. *Methods Ecol. Evol.* 12:1620–1633. https://arxiv.org/abs/2005.07939
- Murphy, A.H. (1988). Skill scores based on the mean square error and their relationships to the correlation coefficient. *Monthly Weather Review* 116:2417–2424.
- Ploton, P. et al. (2020). Spatial validation reveals poor predictive performance of large-scale ecological mapping models. *Nature Communications* 11:4540.
- Pontius, R.G. Jr., Thontteh, O. & Chen, H. (2008). Components of information for multiple resolution comparison between maps that share a real variable. *Environ. Ecol. Stat.* 15:111–142. https://commons.clarku.edu/faculty_geography/770
- Pontius, R.G. Jr. & Millones, M. (2011). Death to Kappa. *Int. J. Remote Sensing* 32:4407–4429.
- Pontius, R.G. Jr. (2022). *Metrics That Make a Difference*. Springer.
- Roberts, D.R. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* 40:913–929.
- Sprugel, D.G. (1983). Correcting for bias in log-transformed allometric equations. *Ecology* 64:209–210.
- Varma, S. & Simon, R. (2006). Bias in error estimation when using cross-validation for model selection. *BMC Bioinformatics* 7:91.
- Wadoux, A.M.J-C., Heuvelink, G.B.M., de Bruin, S. & Brus, D.J. (2021). Spatial cross-validation is not the right way to evaluate map accuracy. *Ecological Modelling* 457:109692. https://research.wur.nl/en/publications/spatial-cross-validation-is-not-the-right-way-to-evaluate-map-acc/
- ESSD (2023), 15:821: grassland biomass on the Tibetan Plateau with drones as a quadrat–pixel bridge. https://essd.copernicus.org/articles/15/821/2023/

---

## For the presentation (1–2 slides)

**Slide A. The validation is right; the equation does not pass, and we already know why.**

Message: the test is fair and conservative. Eliana's equation has a spectral signal, but too weak, with the points we have, to beat the mean of each biome.

- In the independent places we have (12), a gain only shows up if it is at least 15–20%.
- In the Pampa, outside Bagé, the equation **underestimates** (about ×1.8). Bagé is where it was fitted and does not count as a test.
- Outside the Pampa, the equation works outside Bagé's colour range. In the Cerrado, it underestimates about 18×.
- Recalibrating for all of Brazil improves the equation a lot, but only because it starts to "guess the biome" (the slope turns negative). Within each grassland type, the effect is small.
- What is missing is not method: it is **precise coordinates** (plots with GPS) and **more independent places**, especially in UFRGS grassyn types outside the Pampa and Cerrado.

| step | typical error | vs biome mean |
|---|---|---|
| biome mean (reference) | ×1.8 | — |
| 1. faithful Eliana | ×6.3 (×2.7 with green data only) | much worse |
| 2. Brazil coefficients | ×2.2 | worse or equal |
| 3. by UFRGS grassyn type | ×1.9 | equal (not testable beyond the biome) |

**Slide B (optional). What changes in the method (v3).**
- Mean error per **place**, not per measurement: two Pampa places weighed more than half.
- Carbon map with the **mean** (not the median) biomass. The median underestimates the stock by about 25%; then × 0.47 is applied for carbon.
- New data stay **locked** until the end, as a single final test, to fairly assess both the original equation and any adjusted version.
