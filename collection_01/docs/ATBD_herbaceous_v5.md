# ATBD: aboveground carbon of native herbaceous vegetation (MapBiomas Carbon, Collection 1, herbaceous v5)

Version of 11/12/2026. Covers the two herbaceous products used in integration v1 (`ATBD_INTEGRACAO.md`):

- **Jong (Bagé) v5:** the original equation by Eliana Fonseca, fitted in Bagé (RS), applied as in her script.
  Used for the herbaceous vegetation of the **Atlantic Forest and Pampa** (code 21 in `fonte_YYYY`).
- **Jong (Carbon Data) v5:** the same equation recalibrated on the Carbon Data field database, with intercept and
  slope per stratum. Used for the herbaceous vegetation of the **Amazon, Cerrado and Caatinga** (code 20).

In the Upper Paraguay Basin (BAP: Pantanal and plateau), herbaceous vegetation comes from the delivery of the Pantanal
team, not from these products.

Code: `../mapping/herbaceous/recalibrated_jong/field_points_and_validation/` (validation and ladder) and
`../mapping/herbaceous/recalibrated_jong/v5/` (maps, `v5_*.py`). The original model is in
`../mapping/herbaceous/original_jong/`. Earlier validation reports: `herbaceous_validation/`.

---

## 1. Product

| Item | Value |
|---|---|
| Variable | carbon in live herbaceous aboveground biomass |
| Unit | t C/ha |
| Period | 2013 to 2025, one band per year (`b2013`–`b2025`), with the start year of the growing season |
| Grid | MapBiomas Collection 11 grid (about 30 m), float32 |
| Mask | Col. 11 classes 7 (flooded savanna), 11 (wetland), 12 (grassland), 29 (rocky outcrop), 50 (herbaceous sandbank vegetation), 77 (herbaceous-shrubby) and 84 (salt marsh) |
| Assets | `projects/mapbiomas-brazil/assets/CARBON/MAPPING/HERBACEAS/BRASIL_v5/`: tiles `jong_bage/`, `jong_cd/` and those redone with the scene filter `jong_bage_f/`, `jong_cd_f/`; mosaics `jong_cd_brasil` and `jong_bage_ma_pampa` |

- Classes 4 (savanna) and 15 (pasture) are not in the mask: savanna is forest in the integration and pasture comes
  from uGPP. They are used only in comparisons.
- The integration reads the tiles directly, with the redone one (`_f`) where it exists.

## 2. Field data

### 2.1 Canonical database v4

The models are fitted and validated on a single database, the **canonical database v4** (`28a_base_canonica.py`),
derived from a compilation of herbaceous aboveground biomass measurements from published studies and colleagues. The
point-level database has field coordinates and **is not distributed**. Only aggregates are given here.

| Step | Measurements | Units |
|---|---|---|
| Candidate points of the compilation | 832 points | — |
| After the hard exclusions (see below) | 633 | 287 |
| **Used for calibration and validation** (`entra` = true) | **482** | **198** |

- **Unit** = measurements from the same site, year and month, aggregated into one pixel-month. The unit value is the
  mean.
- The 198 units come from **42 studies**, at **101 sites**, and form **27 spatial groups of 150 km** (used in the
  validation). 18 of the 27 groups have a single study.
- Collection period: 1988 to 2024.
- **Hard exclusions:** invalid according to the reviewers; fuel load; coordinate of a headquarters or station;
  fertilization or cutting treatment; value derived from regression or accumulation; no year, month or value; before
  1985.
- **Why 89 units are dropped:** 55 for a mixed pixel or a class not accepted in Col. 11, 34 for having no clean image
  in the month (not even within ±1 month).
- **Unit spectrum:** HLS in the exact month (from 2013, 61 units); otherwise harmonized Landsat (Roy 2016) in the exact
  month (94); otherwise Landsat ±1 month (43).
- **Pixel purity:** 3×3 Col. 11 window with at least 8 of 9 pixels in accepted classes: 11, 12, 50, 7, 77, 29;
  savanna (4) only with canopy ≥ 2 m below 30%; pasture (15) in the Pantanal, or outside it if the source describes
  grassland; other rules for 3, 21 and 33 when the source describes grassland.
- **Wet stratum:** unit with most of the window in 7 or 11, or class 33 with a source describing wet grassland.

### 2.2 Units per stratum

| Stratum | Units | Measurements | 150 km groups | Studies | Observed mean (t C/ha) |
|---|---|---|---|---|---|
| Amazon | 9 | 27 | 3 | 3 | 1.15 |
| Caatinga | 11 | 17 | 5 | 5 | 0.61 |
| Cerrado | 58 | 250 | 10 | 17 | 2.44 |
| Atlantic Forest | 14 | 24 | **1** | 4 | 5.48 |
| Pampa | 41 | 89 | 4 | 5 | 0.63 |
| Pantanal | 15 | 15 | 2 | 3 | 1.93 |
| Wet (classes 7 and 11) | 50 | 60 | 4 | 6 | 3.05 |
| **Brazil** | **198** | **482** | **27** | **42** | **2.24** |

Observed carbon is the measured dry biomass × 0.47. One study may appear in more than one stratum.

## 3. Imagery and growing season

Common module: `v5/v5_00_e0_comum.py`, imported by both products.

- **Imagery:** HLS L30 + S30 v002 (instead of the Landsat C2 of Eliana's script; user decision).
- **Clouds:** Fmask bits 0–3 = 0 (cirrus, cloud, adjacent, shadow) and a `CLOUD_COVERAGE` filter per scene (80% for
  Jong (Bagé), 40% for Jong (CD)).
- **Harmonization:** inverse Roy 2016, OLI → ETM+, because the equation was fitted in ETM+ space.
- **E0 per scene:** Eliana's equation, in kg of dry biomass per ha:

  E0 = exp(5.8195 + 26.1616·red + 21.6240·swir1 − 48.9521·swir2)

- **Growing season per biome**, as in Eliana's `herbaceas_geral.js`. The value of the year is the mean of the season;
  the band carries the start year:

| Biome | Season | Band year |
|---|---|---|
| Amazon | Oct – Apr | start year (Oct/2013–Apr/2014 → b2013) |
| Cerrado | Oct – Apr | start year |
| Atlantic Forest | Oct – Mar | start year |
| Pampa | Sep – Mar | start year |
| Caatinga | Feb – Apr | the year itself |
| Pantanal | Oct – Mar | start year (comparison only; the integration uses the BAP) |

- b2025 of the seasons that cross the year runs until March or April 2026.
- Pixels outside the IBGE 2026 biomes (coastal strip): use the season of the dominant biome of the tile.

### 3.1 Scene filter

User decision on 10/12/2026, after an HLS L30 scene of 18/10/2025 over Campos Gerais (PR) that Fmask missed and that
pushed E0 above 20,000 kg in 100% of the pixels:

- **the whole HLS scene is discarded when more than 10% of its valid pixels, inside the tile, have raw E0 above
  20,000 kg of dry biomass per ha** (estimated at 500 m);
- 20,000 kg is above all field units (the largest has an E0 of 11,717 kg), so the filter does not touch the
  calibration;
- tiles with any discarded scene were redone (`jong_cd_f`: 75 tiles; `jong_bage_f`: 125 tiles touching the Atlantic
  Forest and Pampa) and replace the originals in the integration.

With the filter, in Campos Gerais in 2025 Jong (CD) has a median of 3.7 t C/ha and a p99 of 7.2 t C/ha, as in
2018–2024.

## 4. Models

### 4.1 Jong (Bagé) v5: step 1, Eliana's equation as published

`v5/v5_01_jong_bage.py`. As faithful as possible to `herbaceas_geral.js`:

| Step | Jong (Bagé) v5 |
|---|---|
| Clouds | `CLOUD_COVERAGE` < 80 |
| Per scene | E0 with clamp(0, 3000) kg of dry biomass per ha |
| Over the season | mean of the scenes (Eliana confirmed that the product uses the mean, not the maximum) |
| Carbon | × **0.5** (Eliana's factor; user decision on 10/12/2026) ÷ 1000 → t C/ha |

The 3000 kg cap per scene limits the product to 1.5 t C/ha. The 0.5 factor gives a 6.4% higher level than 0.47.

### 4.2 Jong (Carbon Data) v5: step 2, the recalibrated equation

`v5/v5_02_jong_cd.py`, coefficients in `28_coeficientes_v4.csv` (canonical database v4, step 3b; output of
`28b_coeficientes_v4.py`).

ln B = a′ + β·ln E0, per stratum, with Duan correction; B in kg of dry biomass per ha.

- **Stratum:** IBGE 2026 biome; pixels of classes 7 and 11 in the year use the **Wet** stratum; outside the biomes,
  the global equation.
- **Fit:** partial pooling towards the global equation (λ = 10, chosen by inner LOGO).
- **Clouds:** `CLOUD_COVERAGE` < 40, the same as in the calibration. That is why the v4 coefficients remain valid.
- **E0 cap:** 20,000 kg per scene (equivalent to 9.4 t C/ha). It only cuts values above everything the calibration
  saw.
- **Caatinga (Feb–Apr):** a pixel without any scene < 40% in the season receives the < 80% composite (the Caatinga β
  is almost zero).
- **Composition: month by month** (user choice): mean E0 of each month of the season → model → mean of the months. This
  matches the calibration, which was done per pixel-month.
- **Carbon:** × 0.47 ÷ 1000 → t C/ha, no cap on the output.

| Stratum | a′ | β (ln E0) | Duan |
|---|---|---|---|
| Amazon | 6.991 | 0.132 | 1.001 |
| Caatinga | 7.444 | −0.010 | 0.818 |
| Cerrado | 7.850 | 0.088 | 1.184 |
| Atlantic Forest | 11.088 | −0.381 | 1.728 |
| Pampa | 8.013 | −0.111 | 0.950 |
| Pantanal | 7.077 | 0.147 | 1.307 |
| Wet | 2.843 | 0.745 | 1.819 |
| Global (outside the biomes) | 7.329 | 0.087 | 1.315 |

The small or negative β values show that, within a stratum, the spectral signal explains little: the gain of
Jong (CD) over Jong (Bagé) is mostly in **level**.

## 5. Validation

### 5.1 Protocol

- **Spatial cross-validation, LOGO of 150 km:** each 150 km group is left out of the fit and predicted by the model
  fitted on the others (27 folds). Jong (Bagé) is not fitted on the database, so its validation is direct.
- **Benchmark (step 0):** the median of the stratum (biome + Wet) without the tested group, without satellite. It is
  not a product.
- **Pre-registered criterion** (before seeing the numbers): the model must have a typical error factor lower than the
  benchmark and Spearman > 0 within the biome.
- **Metrics**, in t C/ha, with p = predicted and o = observed:
  - typical error factor = exp(√mean((ln p − ln o)²)), prediction without Duan;
  - ratio to the median = factor of the model / factor of the benchmark (< 1 = better than the benchmark);
  - **Pontius:** MD = mean(p − o); MAD = mean|p − o|; **quantity** = |MD|; **allocation** = MAD − |MD|, prediction
    with Duan, as in the map;
  - 95% CI by bootstrap over groups.
- Scripts (in `field_points_and_validation/`): `35_erros_v5.py` (v5 ladder), `30_pontius_mad.py` (Pontius),
  `34_escada_estratos_v5.py` and `34b_pontius_estratos_v5.py` (strata); `v5/v5_12_validar_mapas.py` (table per
  biome). Table: `validacao_cv_logo_por_bioma.csv` (output, not in the repository).

### 5.2 Result for Brazil (198 units, 27 groups)

| Step | Model | Typical factor | Ratio to median [95% CI] | MD (t C/ha) | MAD (t C/ha) | Quantity | Allocation |
|---|---|---|---|---|---|---|---|
| 0 | Median of the stratum (benchmark) | 2.89 | 1 | −0.07 | 1.34 | 0.07 | 1.27 |
| 1 | Jong (Bagé) v5 | 7.15 | 2.47 | −1.79 | 1.90 | 1.79 | 0.11 |
| 2 | **Jong (Carbon Data) v5** | 2.96 | **1.02 [0.83–1.24]** | −0.17 | 1.37 | 0.17 | 1.20 |

- **Jong (Bagé)** errs in **level**: almost all of its MAD is quantity (it falls below the field values).
- **Jong (CD)** removes the quantity error (MD from −1.79 to −0.17 t C/ha) and ties with the median of the stratum.
  What remains is allocation error, which no model reduces.

### 5.3 Result per biome

Ratio to the median (typical factor in parentheses) and Pontius MAD in t C/ha (quantity / allocation):

| Biome (units, groups) | Median | Jong (Bagé) v5 | Jong (CD) v5 |
|---|---|---|---|
| Amazon (9, 3) | 1 (1.50) · MAD 0.43 (0.05 / 0.38) | 4.45 (6.70) · MAD 0.81 (0.81 / 0) | 1.01 (1.53) · MAD 0.48 (0.01 / 0.47) |
| Cerrado (58, 10) | 1 (1.60) · MAD 0.82 (0.04 / 0.79) | 7.53 (12.06) · MAD 2.19 (2.19 / 0) | 0.99 (1.58) · MAD 0.79 (0.04 / 0.76) |
| Caatinga (11, 5) | 1 (2.75) · MAD 0.32 (0.04 / 0.28) | 1.03 (2.82) · MAD 0.41 (0.23 / 0.18) | 1.04 (2.85) · MAD 0.33 (0.02 / 0.31) |
| Pampa (41, 4) | 1 (1.75) · MAD 0.24 (0.01 / 0.23) | 1.22 (2.14) · MAD 0.36 (0.09 / 0.28) | 1.07 (1.87) · MAD 0.27 (0.06 / 0.21) |
| Atlantic Forest (14, 1) | 1 (3.64) · MAD 3.93 (3.93 / 0) | 7.73 (28.13) · MAD 5.24 (5.24 / 0) | 1.65 (6.01) · MAD 4.31 (4.31 / 0) |
| Pantanal (14, 2) | 1 (5.12) · MAD 1.73 (1.26 / 0.47) | 1.16 (5.93) · MAD 1.61 (1.61 / 0) | 0.50 (2.56) · MAD 1.73 (1.27 / 0.46) |
| Wet (50, 4) | 1 (4.83) · MAD 2.42 (1.21 / 1.20) | 1.09 (5.26) · MAD 2.53 (2.36 / 0.17) | 1.06 (5.12) · MAD 2.44 (0.90 / 1.54) |

- In the **Pantanal**, the BAP herbaceous layer of the Pantanal team, sampled at the same units, errs less: ratio
  0.32, MAD 0.57 t C/ha (0.36 / 0.21). This confirms the integration rule of using the BAP there.
- In the **Atlantic Forest**, with a single group, the benchmark of the left-out group is the median from outside the
  biome, and the numbers are not comparable with the median of the biome itself.

### 5.4 Why Jong (Bagé) in the Atlantic Forest and Pampa

- **Pampa:** this is where the equation was fitted. Jong (Bagé) is close to the benchmark (ratio 1.22) and to
  Jong (CD) (1.07); the MAD of the three is between 0.24 and 0.36 t C/ha.
- **Atlantic Forest:** Jong (CD) has a negative β (−0.38) fitted on a single group, and no model can be validated
  there.
- The alternative of also using Jong (CD) in these two biomes was prepared and **cancelled** on 11/12/2026 (see
  `ATBD_INTEGRACAO.md`, section 5.3).

### 5.5 Map against field data

`validacao_mapas_por_bioma.csv` (output of `v5_12_validar_mapas.py`): the national maps sampled at the units from 2013
onwards. It checks that the map reproduces the model; it is not a ranking (Jong (CD) and the median were calibrated on
these units). In the Pampa (16 units, 3 groups), the Jong (CD) v5 map gives a MAD of 0.22 t C/ha and the
Jong (Bagé) v5 map, 0.32 t C/ha.
[TO FILL: check on the final maps, with the `_f` tiles and the integration cut]

## 6. Ladder of tests

Each step adds one thing and is judged by the error in a new region (LOGO of 150 km), always on the same database.

| Step | What it is | What it adds | Result (ratio to median) | Where it goes in the map |
|---|---|---|---|---|
| 0 | Median of the stratum | benchmark without satellite | 1 | nowhere (benchmark only) |
| 1 | Jong (Bagé) | the spectral signal (red, swir1, swir2) calibrated in Bagé | 2.47 | Atlantic Forest and Pampa |
| 2 | Jong (Carbon Data) | level and slope per stratum (a′, β, Duan) | 1.02 [0.83–1.24] | Amazon, Cerrado and Caatinga |

**Tests that were not adopted** (same validation; `34_escada_estratos_v5.py`, `18f_escada_fogo.py`):

| Test | Ratio to median [95% CI] | Conclusion |
|---|---|---|
| Stratum: a single equation for Brazil | 1.17 [0.95–1.41] | worse than biome + Wet |
| Stratum: biome only, without Wet | 1.02 [0.95–1.17] | ties with biome + Wet |
| Stratum: grassland type from grassyn (E. Vélez) | 1.16 [0.87–1.32] | worse |
| Stratum: grassyn + Wet | 1.03 [0.84–1.22] | ties, no gain |
| Time since last fire + biome (MapBiomas Fire; smaller database, 139 units, 18 groups) | 1.04 [0.99–1.10] | no gain |
| Jong (CD) + time since fire (same database) | 1.10 [1.00–1.38] | worse |

- The order of the tests was: E0 → grassland type (grassyn) → fire. None beat the median with significance, and the
  biome + Wet stratum was kept.
- In Bagé, where it was fitted, Jong (Bagé) gets the order of magnitude right (0.6 to 3 t of dry biomass per ha).
  Eliana's validation in Ibirapuitã gives the right level in the season, without pixel-by-pixel discrimination.

## 7. Limitations

- **No satellite model beats the biome median with significance.** Jong (CD) ties with it (ratio 1.02, CI
  0.83–1.24) and its gain over Jong (Bagé) is in level, not in variation within the stratum. The map gets the mean
  level of the stratum right better than the value of each pixel.
- **The Atlantic Forest has a single group of field points** (14 units): no model can be validated there, and the
  Jong (CD) β is negative. That is why Jong (Bagé), which does not depend on the database, is kept.
- **Jong (Bagé) falls below the field values outside the Pampa** (in the Cerrado, about 7.5 times the error of the
  median). In the integration, it is used only in the Atlantic Forest and Pampa.
- **Few data** in the Pantanal (2 groups), the Amazon (3 groups) and the Wet stratum (4 groups; 44 of the 50 units
  come from a single study, in the várzea of Pará, but the coefficient applies to every class 7 or 11 pixel in
  Brazil).
- **18 of the 27 groups have a single study:** differences in field protocol and differences between regions are
  confounded.
- **Mixed sensors in the calibration:** HLS from 2013, harmonized Landsat before; part of the units use the ±1 month
  image.
- **Known issue in the database:** the text rule that recognizes "grassland" includes "várzea", and so 2 units of
  fallow pasture in the Caatinga were included. The level does not change with or without them; the fix is left for
  the next version, to keep v4 reproducible.
- **C factor** fixed per product (0.5 in Jong (Bagé), 0.47 in Jong (CD)), for all physiognomies.

## 8. Code

| Script | What it does |
|---|---|
| `field_points_and_validation/28a_base_canonica.py` | canonical database v4 (points and units) |
| `field_points_and_validation/28b_coeficientes_v4.py` | Jong (CD) coefficients |
| `field_points_and_validation/18_escada_hls.py` | exploratory ladder with HLS (steps and benchmark) |
| `field_points_and_validation/30_pontius_mad.py`, `34b_pontius_estratos_v5.py` | Pontius (MD, MAD, quantity, allocation) |
| `field_points_and_validation/34_escada_estratos_v5.py` | alternative strata |
| `field_points_and_validation/35_erros_v5.py` | errors of the v5 ladder |
| `v5/v5_00_e0_comum.py` | HLS, E0, seasons, scene filter |
| `v5/v5_01_jong_bage.py` | Jong (Bagé) v5 |
| `v5/v5_02_jong_cd.py` | Jong (Carbon Data) v5 |
| `v5/v5_12_validar_mapas.py` | validation tables per biome |

Paths relative to `../mapping/herbaceous/recalibrated_jong/`.
