# Pre-registration — phases 2 and 3 (registered on 08/12/2026, BEFORE seeing E3/E4 results)

## Unit and validation (same as phase 1)
- Pixel-month: median per site × year × month; only measurements with a scene in the exact month (window = 0).
- Validation leaving out one 150 km group (single linkage).
- Metrics: typical factor = exp(RMSE ln); ln bias; Spearman within the biome.

## Criterion (does not change after seeing the numbers)
A candidate only replaces the null if, in the group validation, it has:
1. typical factor **lower** than the corresponding null (N0 for E1/E3; N1 for E2/E4), overall and in each biome with ≥ 3 groups;
2. Spearman > 0 within each biome with ≥ 3 groups.
Biomes with < 3 groups of 150 km have no valid test: the result is reported as "not testable", not as approved.
If no candidate passes, the honest layer is N1 (mean biome × grassland type).

## Candidates
| id | form | free parameters |
|---|---|---|
| E0 | original Eliana, no cap | none |
| E1 | fixed spectral + intercept by biome (+ Duan) | 1 per biome |
| E2 | fixed spectral + intercept by biome × gsyn | 1 per cell (with fallback to the biome) |
| **E3** | ln B = a + b·red + c·swir1 + d·swir2, the **4 coefficients** fitted with all of Brazil (+ Duan) | 4 |
| **E4** | common E3 spectral coefficients + intercept by grouped gsyn type | 3 + 1 per type |
| E5 (only if E4 passes) | spectral coefficients by grouped gsyn type | 4 per type |
| N0 / N1 | nulls | — |

## Rules against overfitting
- Group the gsyn types before seeing the result: a type only gets its own parameter if it has ≥ 3 groups of 150 km and ≥ 10 pixel-months. The rest go to "other grasslands" of the biome.
- E5 is only evaluated if E4 passes the criterion.
- Sensitivities (reported, but not decisive): purity including savanna (class 4); ±1 month window; exact month only according to the `metodo` text.

## Scope of the "faithful" layer
- Biomass (Fonseca): per scene, then monthly mean, no cap, masked to the MapBiomas grassland classes (in the original Pampa: 12 and 50, col. 10.1).
- Monteith's ANPP (monthly εCA calibrated in the Pampa) is a separate component. It does not enter the biomass recalibration without an explicit decision.

## Addendum (08/12/2026, registered BEFORE looking): E0 against LIVE biomass
Hypothesis: Eliana's equation was calibrated with available forage (green, grazed). It may measure the live fraction, not the standing total (live + dead).
- Test: E0-HLS (Roy) and E0-Landsat against `viva` (t/ha) from dados.js, in the same pixel-month unit (median per site × year × month), only units with `viva` filled in.
- Null: biome median of `viva`, with the same 150 km group validation.
- The criterion is the same: typical factor < null and Spearman > 0. This is a diagnostic only. It does not change the product without a user decision.

## Test ladder (registered on 08/12/2026, BEFORE running steps 2 and 3)
Goal: map Brazil's native herbaceous vegetation. Each step is only tried if the previous one is insufficient by the criterion. The report follows this order.
- **Step 1 (done, insufficient):** E0 (faithful Eliana), E1 (intercept by biome), E3 (4 Brazil coefficients).
- **Step 2, grassland types (grasssyn, Vélez):**
  - N1: median biome × type, which is the null of the step.
  - E2: fixed Eliana spectral + intercept by biome × type.
  - H1, hybrid: level = median biome × type (training); seasonality = bio_eliana(month) / mean of the months of the year at the pixel. Prediction = level × seasonal ratio.
  - Criterion: typical factor < N0 (biome median) and Spearman > 0 in the Cerrado (the only biome with ≥ 3 groups). H1 and E2 are also compared with N1.
  - Site type = mode of the grasssyn of the site's measurements.
- **Step 3 (only if 2 is insufficient):** fire as a covariate, using only a variable that exists as a **map** for Brazil (MapBiomas Fire: years since the last burn at the pixel). Field time-since-fire is not used. The form will be registered before running.
- **Step 4:** another idea, if one comes up; also registered beforehand.
- Reflectance used in the tests: original Landsat (covers 1985+, includes Bagé). The bridge already showed HLS+Roy ≈ Landsat (ratio 0.97), so the final map uses HLS+Roy, as decided.

### Step 3, registered form (08/12/2026, before extracting and seeing results)
- Map covariate: `anos_sem_fogo` = collection year − last year with a burn at the pixel STRICTLY BEFORE the collection year. Source: MapBiomas Fire col. 5.1, `mapbiomas_fire_collection51_annual_burned_v1` (bands burned_area_1985…2025), 30 m pixel.
  - If the pixel never burned since 1985: anos_sem_fogo = year − 1984, with `censurado = 1` (flagged).
  - Enters as x = ln(1 + anos_sem_fogo).
- F1: biome median (level) + β·(x − x̄_biome). β is common to all biomes and fitted in training (regression of the residual ln_field − biome median against x).
- F2: faithful Eliana + intercept by biome + β·x, with β and the intercepts fitted in training (least squares) and Duan.
- Same unit, filters and validation leaving out one 150 km group. Criterion: typical factor < N0 and Spearman > 0 in the Cerrado.
- Sensitivity: exclude censored units.
