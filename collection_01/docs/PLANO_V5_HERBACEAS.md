# Plan: herbaceous v5 (draft of 10/12/2026, integration session)

## Why a v5

Two things changed after v4.

**1. Eliana confirmed that her product uses the MEAN, not the maximum** (10/12, to the user).
- The script `carbon_map/Campestre/herbaceas_geral.js` does `col.select('biomassa_herbaceas').mean()` over the scenes of the biome's growing season.
- The "REDUCER max" comment and the README are outdated.

**2. The time window does not match.** Our Jong (Bagé) v3 and Jong (Carbon Data) v4 average the 12 months of the calendar year, while Eliana averages only the biome's growing season.

In addition, `BRASIL_v3/eliana_original_brasil` is broken in the Pampa: in the Campanha region, in 2020, the p95 exceeds 93 thousand t C/ha, because the exponential runs without a cap on HLS. Today there is no Jong (Bagé) usable for the integration.

## The two v5 products

| | Jong (Bagé) v5 | Jong (Carbon Data) v5 |
|---|---|---|
| Purpose in the integration | herbaceous vegetation in the Atlantic Forest and Pampa | herbaceous vegetation in the Amazon, Cerrado and Caatinga |
| Equation | exp(5.8195 + 26.1616·red + 21.6240·swir1 − 48.9521·swir2), in kg DM/ha | ln B = a′ + β·ln E0 by stratum, with Duan; E0 = Eliana's equation |
| Imagery | **HLS** L30 + S30 v002 (user decision) | HLS (same) |
| Harmonization | inverted Roy 2016, OLI → ETM+ (same as v3/v4) | same |
| Clouds | Fmask bits 0–3 = 0; `CLOUD_COVERAGE` < **80**, like Eliana (v4 used 40) | same as Bagé, so that E0 is the same |
| Cap | `clamp(0, 3000)` per scene, **as in her code** (the README mentions a commented-out 4000) | to be decided (see the questions) |
| Composite | **mean of the season's scenes** for the biome | to be decided (see the questions) |
| C factor | **0.47** (user decision; Eliana uses 0.5) | 0.47 |
| Mask | 2013–2025 union of 7/11/12/29/50/77/84 from Col. 11 (integration rule) | same |
| Output | 13 bands b2013–b2025, float32, t C/ha, Col. 11 grid | same |

### Growing season (table from `herbaceas_geral.js`)

| Biome | Season | Band year |
|---|---|---|
| Amazon | Oct – Apr | start year (Oct/2013–Apr/2014 → b2013) |
| Cerrado | Oct – Apr | start year |
| Atlantic Forest | Oct – Mar | start year |
| Caatinga | **Feb – Apr** | the year itself (does not cross the turn of the year) |
| Pampa | Sep – Mar | start year |
| Pantanal | Oct – Mar | start year (comparison only; in the integration the BAP data is used) |

- b2025 for seasons that cross the year runs until Apr/2026, which is already available.
- b2013 starts in Oct/2013. HLS L30 exists since Apr/2013 and S30 since 2015.
- Pixel outside the IBGE 2026 biomes: use the season of the nearest biome, or Oct–Apr (to be decided).

## Considerations on Jong (Carbon Data)

The recalibrated model was fitted **pixel by month**: the E0 of the collection month against the biomass measured in that month, in the canonical database v4 (198 units, 27 groups). For the v5 product to be consistent:

1. **The aggregation unit.** Options:
   - (a) apply the model **month by month** within the season and average the months. It is consistent with the calibration and is what v4 already does, only over the whole year;
   - (b) apply the model **once** to the season's mean E0. It is consistent with Eliana, but the model never saw a seasonal mean E0, and there is the Jensen effect, because ln of the mean ≠ mean of the ln.
   - Recommendation: (a). Show (b) only as a comparison in a small window.
2. **E0 must be the same in calibration and in the map.** If v5 changes the cloud filter (40 → 80) or turns on the 3000 clamp in E0, it is necessary to **re-extract E0 at the points and refit the coefficients** (03_recalibrar / 18d / 28). v4 coefficients applied to a v5 E0 give an inconsistent product.
3. **Points outside the season.** The database has collections in every month. Options:
   - calibrate with all points and also validate only with those that fall within the season;
   - or calibrate only with the season's points, which leaves fewer groups.
   - Recommendation: calibrate with all and report both validations.
4. **Validation.** Repeat the v4 150 km LOGO ladder (N0 median, faithful E0, Jong CD) with the v5 E0. Criterion: the ratio against the median must not get worse relative to v4.
5. **The level changes.** The season mean tends to be above the calendar-year mean. In the 10/12 test with Landsat and the maximum, the difference was 1.5 to 2.3 times; with the mean it should be smaller. Compare v5 with v4 by biome, as total C and mean, and show it to the user before taking it to the integration.

## Execution (another session)

1. Settle the open points with the user (see below).
2. Script `02_export_herbaceas_v5.py`, derived from v4. First with `--checar` on small windows inside each biome: Campos Gerais, Mantiqueira, Campanha, Taim, Veadeiros, Jalapão, Chapada Diamantina and the lavrado of Roraima.
3. If E0 changes: re-extract E0 at the canonical database points, refit the coefficients and run the LOGO ladder.
4. Export by map sheet (549) through mbsa: `HERBACEAS/BRASIL_v5/<test>/…`, then the national images `jongbage_brasil` and `jongcd_brasil`.
   - Tasks named `WS_IPAM_herbaceas_v5_<test>_<sheet>`.
   - When the queue is full, use the user's own account.
   - Never double.
5. Statistics tables by biome × year (like the 13 of v4) and a v4 × v5 comparison.
6. Deliver to the integration: Jong (Bagé) v5 for the Atlantic Forest and Pampa and Jong (CD) v5 for the Amazon, Cerrado and Caatinga, frozen in `public_final_assets/entregas/`.

## User decisions (10/12, afternoon)

- **Jong (CD): no cap.** The 3000 clamp only applies to Jong (Bagé), as in Eliana's code.
- **Month selection and editing: same as Eliana's proposal** in both products. The growing season of each biome applies, per the table above, and the band year is the start year.
- **The integration waits for v5.** The rule by biome does not change: Jong (CD) in the Amazon, Cerrado and Caatinga; Jong (Bagé) in the Atlantic Forest and Pampa; BAP with the Pantanal data.
- With Jong (CD) without a clamp and the v4 cloud filter (< 40), the per-scene E0 does not change, so **the v4 coefficients remain valid** and no recalibration is needed. If Jong (CD) moves to clouds < 80, then it must be recalibrated.
- Still open, to be confirmed with the user in the v5 session: within the season, is Jong (CD) month by month with a mean of the months (recommended), or the mean of the scenes as in Eliana?

## Code and ATBD: two workflows, presented as a ladder (user request, 10/12)

**Code: one script per workflow**, each running on its own and with the same E0 module. The idea is that Eliana's part
can be read and checked against `herbaceas_geral.js` without mixing it with the recalibration.
- `02_codigo/gee/v5_00_e0_comum.py`: HLS, Fmask, Roy OLI→ETM+, Eliana's equation per scene and the table of seasons by biome. Imported by both scripts.
- `02_codigo/gee/v5_01_jong_bage.py`: workflow 1, faithful Eliana. Mean of the season's scenes, 3000 clamp, 0.47. Produces `BRASIL_v5/jong_bage`.
- `02_codigo/gee/v5_02_jong_cd.py`: workflow 2, the Carbon Data recalibration. Uses the E0 from the common module plus the coefficients by stratum (28_coeficientes_v4.csv), with Duan and no cap. Produces `BRASIL_v5/jong_cd`.
- Each script writes to the asset properties the workflow name, the ladder step, the sha1 and the coefficients CSV.

In this repository these scripts are in `../mapping/herbaceous/recalibrated_jong/v5/`.

**ATBD: the ladder**, where each step adds one thing and shows the gain over the previous one, in the same 150 km
LOGO validation and the same canonical database v4:

| Step | What it is | What it adds | Where it goes on the map |
|---|---|---|---|
| 0 | Biome median (N0) | reference without satellite | not used (comparison only) |
| 1 | **Jong (Bagé)**: Eliana's equation, faithful | the spectral signal (red, swir1, swir2) calibrated in Bagé | Atlantic Forest and Pampa |
| 2 | **Jong (Carbon Data)**: step 1 recalibrated | the level by stratum with the Carbon Data database (a′, β, Duan) | Amazon, Cerrado and Caatinga |

- For each step: typical error (factor), bias by biome, number of groups and the reason it is used or not in each biome. Examples: in the Atlantic Forest there is 1 group and a negative β, so step 1 is kept; the Pantanal and the BAP use the working group's delivery.
- Eliana's validation in the Ibirapuitã goes into step 1: level is fine within the season, no discrimination at the pixel.
- Text and figure of the ladder: `00_reuniao_0912/ROTEIRO_DECK_ATBD.md`, section on the herbaceous layer.

## For the user to decide (original list)

1. **Cap:** 3000 clamp per scene, as in Eliana's code, or 4000, as in the README?
2. **Jong (CD):** model month by month with a mean over the season (recommended) or once on the season mean?
3. **Recalibrate Jong (CD) with the v5 E0** (clouds 80, clamp)? Needed if E0 changes.
4. **Integration:** does `beta_v1_0` wait for v5, or run before with Jong (CD) v4 in the three regions and leave the Atlantic Forest and Pampa herbaceous without data until v5?
