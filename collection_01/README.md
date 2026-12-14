# MapBiomas Carbon — Collection 1 (beta)

Annual maps (2013–2025) of carbon in aboveground biomass (t C/ha, 30 m) for Brazil, on the grid of MapBiomas Collection 11, and the integration of all themes into a single map.

## Structure

Four parts: `mapping/` holds the mapping methods for each theme and the integration; `tools/` holds tools that use the maps, such as the biomass explorer; `docs/` holds the documentation; `data/` holds aggregated tables.

| Folder | Contents |
|---|---|
| `docs/` | asset plan, herbaceous v5 plan, herbaceous validation and the Pantanal (BAP) methodological summary |
| `docs/herbaceous_validation/` | pre-registrations, reports and review of the validation method for herbaceous vegetation |
| `docs/pantanal_bap/` | methodological summary by the Pantanal team (BAP) |
| `mapping/forest/atlantic_forest/` | Atlantic Forest and Pampa, forest stratum (joint work with the Atlantic Forest working group, GT): National Forest Inventory (IFN) samples with covariates in the year of collection, choice of method, biomass maps at 30 m and 100 m, coastal patch and standardization in t C/ha per year (`step_01` to `step_04`) |
| `mapping/forest/caatinga/` | float32 copy of the forest map by the Caatinga GT |
| `mapping/forest/pantanal_bap/` | BAP, forest stratum (Pantanal team), including the delivery of both strata |
| `mapping/herbaceous/recalibrated_jong/v5/` | native grasslands v5: Jong (Bagé) and Jong (Carbon Data), by season in each biome, with HLS |
| `mapping/herbaceous/recalibrated_jong/field_points_and_validation/` | field point database, recalibration, grouped cross-validation and Pontius metrics |
| `mapping/herbaceous/recalibrated_jong/gee_point_extraction/` | extraction of time series in GEE at the field points |
| `mapping/herbaceous/recalibrated_jong/previous_versions_v3_v4/` | exports and statistics of versions v3 and v4 (history) |
| `mapping/herbaceous/recalibrated_jong/jong_bage_landsat_superseded/` | first version of Jong (Bagé) with Landsat (superseded by v5) |
| `mapping/herbaceous/original_jong/` | original Jong (Bagé) model by Eliana Fonseca (UFRGS), unchanged copy; origin in `ORIGIN.md` |
| `mapping/herbaceous/pantanal_bap/` | BAP, herbaceous stratum (Pantanal team) |
| `mapping/agriculture/` | agriculture v2: aboveground biomass only, carbon factor 0.47 (sugarcane, silviculture, temporary and perennial crops); `v2/`, `v1_float32_copy/` and `figures/`, see the folder README |
| `mapping/pasture/` | **pasture (15) and mosaic of uses (21), current code**: LAPIG v5 in class 15 and the uGPP of Global Pasture Watch, converted, in class 21. From V3 on, it applies outside the Pantanal biome |
| `mapping/pasture_mosaic_ugpp/` | first version (V1, history), with another conversion factor; superseded by `mapping/pasture/` |
| `mapping/integration/v3/` | **current code (V3)**: in the Pantanal biome, the maps of the Pantanal team are used also in pasture, mosaic of uses, water and areas without vegetation; agriculture stays with Embrapa. It starts from the V2 maps and writes the eleven final maps. On 2026-12-14 the official addresses still held V2 |
| `mapping/integration/v2/` | V2, the previous version and the base of V3: the full sequence, from the inputs to ten final maps, with the check against the published maps |
| `mapping/integration/` | V1 (history): base version, `_ft01` (temporal gap filling within the same class group), `_ft02` (spatial filter), chained export, preliminary tables (`integ_12`–`15`), platform versions (`integ_16`) and the figures for slides and the ATBD (`integ_04`–`06`, `09b`, `09c`, `10`, `11`), all in the same folder because they import each other |
| `tools/biomass_explorer/` | tool: biomass explorer (statistics and pages); `site/` holds the pages, served by GitHub Pages at <https://mapbiomas.github.io/brazil-carbon/> (Portuguese, with Spanish and English) |
| `data/` | aggregated tables for use outside the site: integration v1 (raw, `_ft01`, `_ft02`, by state and municipality), input data, 4th National Communication (4CN) and validation metrics; column dictionary and source codes in `data/README.md` |

## Conventions

- GEE project `mapbiomas-brazil`. Tasks named `WS_IPAM_{project}_{file}`.
- Exports only in float32 or scaled integer, never float64.
- Bulk exports through mbsa (MapBiomas Super Accounts), always in a named batch, priority 100.
- Maps with the IBGE biome boundaries (2026).

## Data not included

The scripts read data that is not in the repository: the field points in `01_dados/restrito/` (coordinates and measurements with restricted use) and the Embrapa municipal spreadsheets in `mapping/agriculture/v2/entradas/`. Outputs (`03_saidas/`) and logs are also left out.

Script, function and variable names, and most code comments, are in Portuguese.
