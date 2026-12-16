# MapBiomas Carbon — Collection 1 (beta)

Annual maps (2013–2025) of aboveground biomass carbon (t C/ha, 30 m) for Brazil, on the grid of MapBiomas Collection 11, and the integration of all themes into a single map.

## Structure

Four parts: `mapping/` holds the mapping methods for each theme and the integration; `tools/` holds tools that use the maps, such as the biomass explorer; `docs/` holds the documentation; `data/` holds aggregated tables.

| Folder | Contents |
|---|---|
| `docs/` | Bacia do Alto Paraguai (BAP) methodological summary |
| `docs/pantanal_bap/` | methodological summary by the Pantanal team (BAP) |
| `mapping/forest/atlantic_forest/` | Mata Atlântica and Pampa, forest stratum (joint work with the Mata Atlântica working group, GT): National Forest Inventory (IFN) samples with covariates in the year of collection, choice of method, biomass maps at 30 m and 100 m, coastal patch and standardization in t C/ha per year (`step_01` to `step_04`) |
| `mapping/forest/caatinga/` | float32 copy of the forest map by the Caatinga GT |
| `mapping/forest/pantanal_bap/` | BAP, forest stratum (Pantanal team), including the delivery of both strata |
| `mapping/herbaceous/` | native herbaceous vegetation: overview, model names and credits in the folder README |
| `mapping/herbaceous/recalibrated_jong/v5/` | native grasslands v5: Jong (Bagé) and Jong (Carbon Data), by season in each biome, with HLS |
| `mapping/herbaceous/recalibrated_jong/field_points_and_validation/` | preparation of the field data, recalibration and grouped cross-validation |
| `mapping/herbaceous/recalibrated_jong/gee_point_extraction/` | extraction of time series in GEE at the field points |
| `mapping/herbaceous/recalibrated_jong/previous_versions_v3_v4/` | exports and statistics of versions v3 and v4 (history) |
| `mapping/herbaceous/recalibrated_jong/jong_bage_landsat_superseded/` | first version of Jong (Bagé) with Landsat (superseded by v5) |
| `mapping/herbaceous/original_jong/` | original Jong model by Eliana Fonseca (UFRGS), unchanged copy; origin in `ORIGIN.md` |
| `mapping/herbaceous/pantanal_bap/` | BAP, herbaceous stratum (Pantanal team) |
| `mapping/agriculture/` | agriculture (current Embrapa delivery): aboveground biomass only, carbon factor 0.47 (sugarcane, forest plantation, temporary and perennial crops); `v2/`, `v1_float32_copy/` and `figures/`, see the folder README |
| `mapping/pasture/` | pasture (15) and mosaic of uses (21), current code: LAPIG v5 in class 15 and the uGPP of Global Pasture Watch, converted, in class 21. In the current release it applies outside the Pantanal biome |
| `mapping/pasture_mosaic_ugpp/` | first release (history), with another conversion factor; superseded by `mapping/pasture/` |
| `mapping/integration/v3/` | current code: in the Pantanal biome, the maps of the Pantanal team are used also in pasture, mosaic of uses, water and areas without vegetation; agriculture stays with Embrapa. It starts from the maps of the previous release and writes the eleven final maps. The official asset IDs have held the current release since 14 December 2026 |
| `mapping/integration/v2/` | previous release, the base of the current one: the full sequence, from the inputs to ten final maps, with the check against the published maps |
| `mapping/integration/` | first release (history): base version, `_ft01` (temporal gap filling within the same class group), `_ft02` (spatial filter), chained export, preliminary tables (`integ_12`–`15`), platform versions (`integ_16`) and the figures for slides and the ATBD (`integ_04`–`06`, `09b`, `09c`, `10`, `11`), all in the same folder because they import each other |
| `tools/biomass_explorer/` | tool: biomass explorer (statistics and pages); `site/` holds the pages, served by GitHub Pages at <https://mapbiomas.github.io/brazil-carbon/> (Portuguese, with Spanish and English) |
| `data/` | aggregated tables for use outside the site: first-release integration (raw, `_ft01`, `_ft02`, by state and municipality), input data, 4th National Communication (4CN) and validation metrics; column dictionary and source codes in `data/README.md` |

## Conventions

- GEE project `mapbiomas-brazil`. Tasks named `WS_IPAM_{project}_{file}`.
- Exports only in float32 or scaled integer, never float64.
- Bulk exports through mbsa (MapBiomas Super Accounts), always in a named batch, priority 100.
- Maps with the IBGE biome boundaries (2026).

## Data not included

The scripts read data that is not in the repository: the field points in `01_dados/restrito/` (coordinates and measurements with restricted use) and the Embrapa municipal spreadsheets in `mapping/agriculture/v2/entradas/`. Outputs (`03_saidas/`) and logs are also left out.

Script, function and variable names, and most code comments, are in Portuguese.
