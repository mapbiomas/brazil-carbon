# Parallel exercise: recalibration of Eliana's equation (herbaceous vegetation)

Started on 08/12/2026. Kept apart from carboncal_2-0 until it is taken to the group.

## Question
Can the Fonseca (Eliana) equation become the new MapBiomas Carbon version for herbaceous vegetation? The test uses the equation as it was built (monthly composite, no cap), with the intercept recalibrated by biome and by grassland type.

## Success criterion (pre-registered, not to be changed after seeing the numbers)
In the validation that leaves out one 150 km group, per pixel-month, the new version must:
- have a typical error factor, exp(RMSE ln), **lower than the null** (biome mean);
- have Spearman > 0 within the biome.

If it does not pass, the honest version is the mean by biome × grassland type (N1).

## Folders
| folder | contents |
|---|---|
| 00_reuniao_0912/ | summary and figure for the meeting with Eliana (09/12) |
| 01_dados/restrito/ | assessment by Aline/Manuela, ISM database, points (dados.js), points to upload to GEE |
| 02_codigo/01_funil_e_barra.py | filter funnel and the bar to beat (null, v0_2, v0_1) |
| 02_codigo/02_base_cerrado_ism.py | cleaning of the Cerrado_29_Sept_2026-ISM database, effect of vegetation type |
| 02_codigo/gee/01_extrair_mensal_pontos.js | monthly extraction in GEE as in the original, with 3×3 purity and gsyn label |
| 02_codigo/03_recalibrar.py | fits E0/E1/E2 against N0/N1 with the criterion above (tested with synthetic data) |
| 03_saidas/ | generated tables |
| dados_externos/ | where to keep the gsyn shapefile and Zimbres (not here, see below) |

These folder names refer to the original working folder. In this repository the code is in `../../mapping/herbaceous/recalibrated_jong/`; `01_dados/restrito/` is not included.

## External databases
- **gsyn (Eduardo Vélez)**:
  - "20220601_gsyn_major_grassy_ecosystems" (.shp, .dbf, .shx, .prj), in the Drive folder he sent on 03/12.
  - Polygons of the original distribution of grassy ecosystems, from the IBGE 1:250,000 vegetation map reclassified by specialists of each biome.
  - Use the label **grassyn** for the classes of the paper.
  - Direct download from Drive was blocked in the Claude environment. Upload the shapefile as a GEE asset and put the ID in `GSYN` in script 01.
- **Zimbres et al. 2021 (Ottmar)**:
  - Asset `projects/ee-ipam/assets/MAPBIOMAS/CARBON/FIELDDATA/261204_Zimbres_etal_2021`, 13 points.
  - Stocks are in biomass (not carbon). But it is **woody** biomass: every open grassland is 0 t/ha and the year is "1995" for all.
  - Not used in the herbaceous regression. Used as an open grassland × shrubby grassland label to check gsyn.
- **Cerrado_29_Sept_2026-ISM**:
  - 197 usable measurements, but 193 are already in the 599 database, so it is not an independent validation.
  - 102 "Newberry Updated" rows have the constant value 1.02 kg/m², which looks imputed. 3 IBGE rows have latitude −5.85.
  - Used for the type effect: wet grassland ×1.6 relative to shrubby grassland.

## Steps
1. [ ] Upload `01_dados/restrito/pontos_gee_86.csv` and the gsyn shapefile as GEE assets.
2. [ ] Check in script 01 the ID of the MapBiomas monthly fire product and the exact name of the grassyn column.
3. [ ] Run script 01 and look at Bagé first: the reproduction must rise from Oct→Mar (field 0.6 → 3.0 t/ha).
4. [ ] Export `extracao_mensal_86.csv` to `01_dados/restrito/` and run `02_codigo/03_recalibrar.py`.
5. [ ] Take it to the group: main result plus the two sensitivities (purity with savanna; ±1 month).

## Reminders
- The 3 t/ha cap was introduced in our replica, not in Eliana's code (erratum in PR #5).

## Data quality warnings for the Fogo FAPESP data (08/12/2026). Check before closing results
- Itirapina 2014 (CER-023 to 030): bio from 6 to 21.8 t/ha, well above live + dead (CER-025: bio 21.8, live 7.0, dead 6.8). The bio column may include another component.
- Itirapina 2016 (CER-031 to 036): live > bio.
- Exact duplicate values: CER-056 = CER-059 (Serra das Araras) and CER-048 = CER-053.
- Many points use a single site-level coordinate (e.g., Tombador) instead of the plot location. Barbosa14 has the note "latlon_trocadas".
- Serra das Araras comes converted from g/m² ("serap_g_m2").
